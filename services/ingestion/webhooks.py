"""
Webhook Router - Handles incoming webhooks from various sources
"""
import hashlib
import hmac
from datetime import datetime
from typing import Any, Callable, Dict, Optional
from fastapi import APIRouter, Request, HTTPException, Header
from pydantic import BaseModel

from shared.schemas.events import SignalSource, Provenance
from shared.schemas.entities import SignalType
from shared.events.publisher import EventPublisher
from shared.utils.logging import get_logger

logger = get_logger(__name__)


class WebhookResult(BaseModel):
    """Standard webhook response"""
    status: str
    message: str
    signals_created: int = 0
    correlation_id: Optional[str] = None


class WebhookRouter:
    """
    Central webhook router for all incoming signals
    
    Handles:
    - BrightData scraper results
    - ClickFunnels events
    - Shopify webhooks
    - Custom integrations
    """
    
    def __init__(self, event_publisher: EventPublisher):
        self.publisher = event_publisher
        self.router = APIRouter(prefix="/webhooks", tags=["webhooks"])
        self._setup_routes()
    
    def _setup_routes(self):
        """Setup webhook endpoints"""
        
        @self.router.post("/brightdata", response_model=WebhookResult)
        async def brightdata_webhook(
            request: Request,
            x_brightdata_signature: Optional[str] = Header(None),
        ):
            """Handle BrightData webhook"""
            body = await request.body()
            payload = await request.json()
            
            # Verify signature if provided
            # (Implementation in BrightDataWebhookHandler)
            
            return await self._handle_brightdata(payload)
        
        @self.router.post("/clickfunnels", response_model=WebhookResult)
        async def clickfunnels_webhook(
            request: Request,
            x_clickfunnels_signature: Optional[str] = Header(None),
        ):
            """Handle ClickFunnels webhook"""
            payload = await request.json()
            return await self._handle_clickfunnels(payload)
        
        @self.router.post("/shopify", response_model=WebhookResult)
        async def shopify_webhook(
            request: Request,
            x_shopify_hmac_sha256: Optional[str] = Header(None),
            x_shopify_topic: Optional[str] = Header(None),
        ):
            """Handle Shopify webhook"""
            payload = await request.json()
            return await self._handle_shopify(payload, x_shopify_topic)
        
        @self.router.post("/custom/{source}", response_model=WebhookResult)
        async def custom_webhook(
            source: str,
            request: Request,
        ):
            """Handle custom webhook from any source"""
            payload = await request.json()
            return await self._handle_custom(source, payload)
        
        @self.router.post("/first-party/website", response_model=WebhookResult)
        async def website_event(request: Request):
            """Handle first-party website events"""
            payload = await request.json()
            return await self._handle_website_event(payload)
    
    # ============== Handler Methods ==============
    
    async def _handle_brightdata(self, payload: Dict[str, Any]) -> WebhookResult:
        """Process BrightData webhook"""
        job_id = payload.get("job_id", "unknown")
        status = payload.get("status")
        
        if status != "completed":
            return WebhookResult(
                status="ignored",
                message=f"Job {job_id} not completed: {status}",
            )
        
        results = payload.get("results", [])
        metadata = payload.get("metadata", {})
        signal_type_str = metadata.get("signal_type", "market_trend")
        
        try:
            signal_type = SignalType(signal_type_str)
        except ValueError:
            signal_type = SignalType.MARKET_TREND
        
        signals_created = 0
        for i, result in enumerate(results):
            if not result:
                continue
            
            await self.publisher.signal_created(
                signal_id=f"bd-{job_id}-{i}",
                signal_type=signal_type.value,
                source=SignalSource.BRIGHTDATA_SCRAPER.value,
                raw_data=result,
                confidence=0.7,
                provenance=Provenance(
                    original_source=f"brightdata:{job_id}",
                    collection_method="web_scraper",
                    collection_timestamp=datetime.utcnow(),
                    legal_basis="legitimate_interest",
                    processing_purposes=["lead_generation"],
                ),
            )
            signals_created += 1
        
        logger.info(f"BrightData webhook processed: {signals_created} signals from job {job_id}")
        
        return WebhookResult(
            status="success",
            message=f"Processed {signals_created} signals",
            signals_created=signals_created,
        )
    
    async def _handle_clickfunnels(self, payload: Dict[str, Any]) -> WebhookResult:
        """Process ClickFunnels webhook"""
        event_type = payload.get("event")
        contact = payload.get("contact", {})
        funnel = payload.get("funnel", {})
        
        # Map CF events to signal types
        signal_type_map = {
            "contact.created": SignalType.FUNNEL_STEP,
            "contact.updated": SignalType.FUNNEL_STEP,
            "purchase.created": SignalType.CHECKOUT_START,
            "purchase.completed": SignalType.CHECKOUT_START,
            "optin.created": SignalType.CONTENT_DOWNLOAD,
        }
        
        signal_type = signal_type_map.get(event_type, SignalType.FUNNEL_STEP)
        
        # Extract contact info
        email = contact.get("email")
        if not email:
            return WebhookResult(
                status="ignored",
                message="No email in contact",
            )
        
        await self.publisher.signal_created(
            signal_id=f"cf-{payload.get('id', 'unknown')}",
            signal_type=signal_type.value,
            source=SignalSource.CLICKFUNNELS.value,
            raw_data={
                "event_type": event_type,
                "email": email,
                "first_name": contact.get("first_name"),
                "last_name": contact.get("last_name"),
                "phone": contact.get("phone"),
                "funnel_id": funnel.get("id"),
                "funnel_name": funnel.get("name"),
                "step": payload.get("step"),
                "tags": contact.get("tags", []),
            },
            confidence=0.9,  # High confidence for first-party data
            provenance=Provenance(
                original_source="clickfunnels",
                collection_method="webhook",
                collection_timestamp=datetime.utcnow(),
                legal_basis="consent",
                processing_purposes=["lead_generation", "marketing"],
            ),
        )
        
        logger.info(f"ClickFunnels webhook processed: {event_type} for {email}")
        
        return WebhookResult(
            status="success",
            message=f"Processed {event_type} event",
            signals_created=1,
        )
    
    async def _handle_shopify(
        self, 
        payload: Dict[str, Any],
        topic: Optional[str],
    ) -> WebhookResult:
        """Process Shopify webhook"""
        # Map Shopify topics to signal types
        signal_type_map = {
            "carts/create": SignalType.CART_ABANDON,
            "carts/update": SignalType.CART_ABANDON,
            "checkouts/create": SignalType.CHECKOUT_START,
            "checkouts/update": SignalType.CHECKOUT_START,
            "orders/create": SignalType.CHECKOUT_START,
            "customers/create": SignalType.WEBSITE_VISIT,
        }
        
        signal_type = signal_type_map.get(topic, SignalType.WEBSITE_VISIT)
        
        # Extract relevant data
        customer = payload.get("customer", {})
        email = customer.get("email") or payload.get("email")
        
        if not email:
            return WebhookResult(
                status="ignored",
                message="No email in payload",
            )
        
        await self.publisher.signal_created(
            signal_id=f"shopify-{payload.get('id', 'unknown')}",
            signal_type=signal_type.value,
            source=SignalSource.SHOPIFY_WEBHOOK.value,
            raw_data={
                "topic": topic,
                "email": email,
                "customer_id": customer.get("id"),
                "total_price": payload.get("total_price"),
                "currency": payload.get("currency"),
                "line_items": payload.get("line_items", []),
                "abandoned_checkout_url": payload.get("abandoned_checkout_url"),
            },
            confidence=0.95,
            provenance=Provenance(
                original_source="shopify",
                collection_method="webhook",
                collection_timestamp=datetime.utcnow(),
                legal_basis="contract",
                processing_purposes=["order_fulfillment", "marketing"],
            ),
        )
        
        logger.info(f"Shopify webhook processed: {topic} for {email}")
        
        return WebhookResult(
            status="success",
            message=f"Processed {topic} event",
            signals_created=1,
        )
    
    async def _handle_custom(
        self,
        source: str,
        payload: Dict[str, Any],
    ) -> WebhookResult:
        """Process custom webhook from any source"""
        signal_type_str = payload.get("signal_type", "market_trend")
        
        try:
            signal_type = SignalType(signal_type_str)
        except ValueError:
            signal_type = SignalType.MARKET_TREND
        
        await self.publisher.signal_created(
            signal_id=f"custom-{source}-{datetime.utcnow().timestamp()}",
            signal_type=signal_type.value,
            source=f"custom:{source}",
            raw_data=payload.get("data", payload),
            confidence=payload.get("confidence", 0.5),
            provenance=Provenance(
                original_source=f"custom:{source}",
                collection_method="webhook",
                collection_timestamp=datetime.utcnow(),
                legal_basis=payload.get("legal_basis", "legitimate_interest"),
                processing_purposes=["lead_generation"],
            ),
        )
        
        return WebhookResult(
            status="success",
            message=f"Processed custom webhook from {source}",
            signals_created=1,
        )
    
    async def _handle_website_event(self, payload: Dict[str, Any]) -> WebhookResult:
        """Process first-party website events"""
        event_type = payload.get("event")
        
        # Map website events to signal types
        signal_type_map = {
            "page_view": SignalType.WEBSITE_VISIT,
            "pricing_view": SignalType.PRICING_VIEW,
            "demo_request": SignalType.DEMO_REQUEST,
            "content_download": SignalType.CONTENT_DOWNLOAD,
            "video_watch": SignalType.UGC_ENGAGEMENT,
        }
        
        signal_type = signal_type_map.get(event_type, SignalType.WEBSITE_VISIT)
        
        # Calculate confidence based on engagement depth
        confidence = 0.5
        if event_type == "pricing_view":
            confidence = 0.8
        elif event_type == "demo_request":
            confidence = 0.95
        elif event_type == "content_download":
            confidence = 0.7
        
        await self.publisher.signal_created(
            signal_id=f"web-{payload.get('session_id', 'unknown')}-{event_type}",
            signal_type=signal_type.value,
            source=SignalSource.WEBSITE_VISIT.value,
            raw_data={
                "event": event_type,
                "page_url": payload.get("page_url"),
                "referrer": payload.get("referrer"),
                "session_id": payload.get("session_id"),
                "visitor_id": payload.get("visitor_id"),
                "email": payload.get("email"),
                "company": payload.get("company"),
                "utm_source": payload.get("utm_source"),
                "utm_campaign": payload.get("utm_campaign"),
            },
            confidence=confidence,
            provenance=Provenance(
                original_source="website",
                collection_method="tracking",
                collection_timestamp=datetime.utcnow(),
                legal_basis="consent",
                processing_purposes=["analytics", "personalization"],
            ),
        )
        
        return WebhookResult(
            status="success",
            message=f"Processed website event: {event_type}",
            signals_created=1,
        )
