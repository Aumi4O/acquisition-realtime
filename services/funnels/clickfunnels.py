"""
ClickFunnels Integration
API client and webhook handling
"""
import hashlib
import hmac
from datetime import datetime
from typing import Any, Dict, List, Optional
import httpx

from shared.schemas.events import SignalSource, Provenance
from shared.schemas.entities import SignalType
from shared.events.publisher import EventPublisher
from shared.utils.logging import get_logger

logger = get_logger(__name__)


class ClickFunnelsClient:
    """
    ClickFunnels API client
    
    Supports:
    - Contact management
    - Funnel entry
    - Tag management
    - Purchase tracking
    """
    
    def __init__(self, api_key: str, workspace_id: str = None):
        self.api_key = api_key
        self.workspace_id = workspace_id
        self.base_url = "https://api.clickfunnels.com/api/v2"
        self.client = httpx.AsyncClient(
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            timeout=30.0,
        )
    
    async def close(self):
        await self.client.aclose()
    
    # ============== Contacts ==============
    
    async def create_contact(
        self,
        email: str,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
        phone: Optional[str] = None,
        tags: List[str] = None,
        custom_fields: Dict[str, Any] = None,
    ) -> Dict[str, Any]:
        """
        Create or update a contact in ClickFunnels
        """
        payload = {
            "contact": {
                "email": email,
                "first_name": first_name,
                "last_name": last_name,
                "phone": phone,
            }
        }
        
        if tags:
            payload["contact"]["tags"] = tags
        
        if custom_fields:
            payload["contact"]["custom_fields"] = custom_fields
        
        response = await self.client.post(
            f"{self.base_url}/workspaces/{self.workspace_id}/contacts",
            json=payload,
        )
        
        if response.status_code in [200, 201]:
            return response.json()
        else:
            logger.error(f"Failed to create contact: {response.text}")
            return {"error": response.text}
    
    async def get_contact(self, contact_id: str) -> Optional[Dict[str, Any]]:
        """Get contact by ID"""
        response = await self.client.get(
            f"{self.base_url}/workspaces/{self.workspace_id}/contacts/{contact_id}"
        )
        
        if response.status_code == 200:
            return response.json()
        return None
    
    async def find_contact_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Find contact by email"""
        response = await self.client.get(
            f"{self.base_url}/workspaces/{self.workspace_id}/contacts",
            params={"email": email}
        )
        
        if response.status_code == 200:
            data = response.json()
            contacts = data.get("contacts", [])
            return contacts[0] if contacts else None
        return None
    
    async def add_tags(
        self,
        contact_id: str,
        tags: List[str],
    ) -> bool:
        """Add tags to contact"""
        response = await self.client.post(
            f"{self.base_url}/workspaces/{self.workspace_id}/contacts/{contact_id}/tags",
            json={"tags": tags}
        )
        return response.status_code in [200, 201]
    
    async def remove_tags(
        self,
        contact_id: str,
        tags: List[str],
    ) -> bool:
        """Remove tags from contact"""
        response = await self.client.delete(
            f"{self.base_url}/workspaces/{self.workspace_id}/contacts/{contact_id}/tags",
            json={"tags": tags}
        )
        return response.status_code in [200, 204]
    
    # ============== Funnels ==============
    
    async def list_funnels(self) -> List[Dict[str, Any]]:
        """List all funnels"""
        response = await self.client.get(
            f"{self.base_url}/workspaces/{self.workspace_id}/funnels"
        )
        
        if response.status_code == 200:
            return response.json().get("funnels", [])
        return []
    
    async def get_funnel(self, funnel_id: str) -> Optional[Dict[str, Any]]:
        """Get funnel details"""
        response = await self.client.get(
            f"{self.base_url}/workspaces/{self.workspace_id}/funnels/{funnel_id}"
        )
        
        if response.status_code == 200:
            return response.json()
        return None
    
    async def add_to_funnel(
        self,
        contact_id: str,
        funnel_id: str,
        step_id: Optional[str] = None,
    ) -> bool:
        """Add contact to funnel"""
        payload = {
            "contact_id": contact_id,
            "funnel_id": funnel_id,
        }
        
        if step_id:
            payload["step_id"] = step_id
        
        response = await self.client.post(
            f"{self.base_url}/workspaces/{self.workspace_id}/funnel_contacts",
            json=payload
        )
        
        return response.status_code in [200, 201]
    
    # ============== Orders ==============
    
    async def get_orders(
        self,
        contact_id: Optional[str] = None,
        funnel_id: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """Get orders"""
        params = {"limit": limit}
        if contact_id:
            params["contact_id"] = contact_id
        if funnel_id:
            params["funnel_id"] = funnel_id
        
        response = await self.client.get(
            f"{self.base_url}/workspaces/{self.workspace_id}/orders",
            params=params
        )
        
        if response.status_code == 200:
            return response.json().get("orders", [])
        return []


class ClickFunnelsWebhookHandler:
    """
    Handles incoming ClickFunnels webhooks
    """
    
    def __init__(
        self,
        webhook_secret: str,
        publisher: EventPublisher,
    ):
        self.webhook_secret = webhook_secret
        self.publisher = publisher
    
    def verify_signature(
        self,
        payload: bytes,
        signature: str,
    ) -> bool:
        """Verify webhook signature"""
        if not self.webhook_secret:
            return True  # Skip verification if no secret
        
        expected = hmac.new(
            self.webhook_secret.encode(),
            payload,
            hashlib.sha256,
        ).hexdigest()
        
        return hmac.compare_digest(expected, signature)
    
    async def handle_webhook(
        self,
        event_type: str,
        payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Process ClickFunnels webhook
        
        Event types:
        - contact.created
        - contact.updated
        - purchase.created
        - purchase.completed
        - optin.created
        - funnel_step.completed
        """
        logger.info(f"Processing ClickFunnels webhook: {event_type}")
        
        # Extract contact info
        contact = payload.get("contact", {})
        email = contact.get("email")
        
        if not email:
            return {"status": "ignored", "reason": "No email"}
        
        # Map event to signal type
        signal_type_map = {
            "contact.created": SignalType.FUNNEL_STEP,
            "contact.updated": SignalType.FUNNEL_STEP,
            "purchase.created": SignalType.CHECKOUT_START,
            "purchase.completed": SignalType.CHECKOUT_START,
            "optin.created": SignalType.CONTENT_DOWNLOAD,
            "funnel_step.completed": SignalType.FUNNEL_STEP,
        }
        
        signal_type = signal_type_map.get(event_type, SignalType.FUNNEL_STEP)
        
        # Create provenance
        provenance = Provenance(
            original_source="clickfunnels",
            collection_method="webhook",
            collection_timestamp=datetime.utcnow(),
            legal_basis="consent",
            processing_purposes=["lead_generation", "marketing"],
        )
        
        # Publish signal
        await self.publisher.signal_created(
            signal_id=f"cf-{payload.get('id', datetime.utcnow().timestamp())}",
            signal_type=signal_type.value,
            source=SignalSource.CLICKFUNNELS.value,
            raw_data={
                "event_type": event_type,
                "email": email,
                "first_name": contact.get("first_name"),
                "last_name": contact.get("last_name"),
                "phone": contact.get("phone"),
                "funnel_id": payload.get("funnel", {}).get("id"),
                "funnel_name": payload.get("funnel", {}).get("name"),
                "step_id": payload.get("step", {}).get("id"),
                "step_name": payload.get("step", {}).get("name"),
                "tags": contact.get("tags", []),
                "purchase_amount": payload.get("order", {}).get("total"),
                "products": payload.get("order", {}).get("products", []),
            },
            confidence=0.95,
            provenance=provenance,
        )
        
        # Handle specific events
        if event_type == "purchase.completed":
            await self._handle_purchase(payload)
        elif event_type == "optin.created":
            await self._handle_optin(payload)
        
        return {
            "status": "processed",
            "event_type": event_type,
            "email": email,
        }
    
    async def _handle_purchase(self, payload: Dict[str, Any]) -> None:
        """Handle purchase completion"""
        contact = payload.get("contact", {})
        order = payload.get("order", {})
        
        # Could trigger:
        # - Thank you sequence
        # - Upsell funnel
        # - Customer onboarding
        
        logger.info(
            f"Purchase completed: {contact.get('email')} - "
            f"${order.get('total', 0)}"
        )
    
    async def _handle_optin(self, payload: Dict[str, Any]) -> None:
        """Handle opt-in"""
        contact = payload.get("contact", {})
        funnel = payload.get("funnel", {})
        
        # Could trigger:
        # - Welcome sequence
        # - Lead scoring update
        # - Nurture campaign
        
        logger.info(
            f"Opt-in: {contact.get('email')} to funnel {funnel.get('name')}"
        )
