"""
Funnels Service - Main service orchestrator
"""
import asyncio
from datetime import datetime
from typing import Any, Dict, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Header
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from shared.schemas.events import EventType, AcquisitionEvent
from shared.schemas.entities import OfferType, QualificationTier
from shared.events.bus import RedisEventBus, Streams, ConsumerGroups
from shared.events.publisher import EventPublisher
from shared.events.consumer import EventConsumer, EventHandler, handles
from shared.utils.config import get_settings
from shared.utils.logging import setup_logging, get_logger

from .clickfunnels import ClickFunnelsClient, ClickFunnelsWebhookHandler
from .manager import FunnelManager

logger = get_logger(__name__)
settings = get_settings()


@handles(EventType.OFFER_ROUTED)
class FunnelEntryHandler(EventHandler):
    """
    Handles routed leads and enters them into funnels
    """
    
    def __init__(
        self,
        funnel_manager: FunnelManager,
        publisher: EventPublisher,
    ):
        self.funnel_manager = funnel_manager
        self.publisher = publisher
    
    @property
    def handled_event_types(self):
        return {EventType.OFFER_ROUTED}
    
    async def handle(self, event: AcquisitionEvent) -> None:
        """Process routed lead and enter into funnel"""
        payload = event.payload
        lead_id = payload.get("lead_id")
        funnel_id = payload.get("funnel")
        offer_type = payload.get("offer_type")
        
        if not lead_id or not funnel_id:
            return
        
        logger.info(f"Entering lead {lead_id} into funnel {funnel_id}")
        
        # Prepare lead data (would normally load from DB)
        lead_data = {
            "lead_id": lead_id,
            "email": payload.get("email"),
            "first_name": payload.get("first_name"),
            "last_name": payload.get("last_name"),
            "company_name": payload.get("company_name"),
            "source": "acquisition_agent",
        }
        
        # Enter funnel
        result = await self.funnel_manager.enter_funnel(
            lead_data=lead_data,
            funnel_id=funnel_id,
            additional_tags=[f"lead_{lead_id[:8]}"],
        )
        
        if result.success:
            # Publish funnel entered event
            await self.publisher.funnel_entered(
                lead_id=lead_id,
                funnel_id=funnel_id,
                entry_point="acquisition_agent",
                correlation_id=event.correlation_id,
            )
            
            logger.info(f"Lead {lead_id} entered funnel {funnel_id}")
        else:
            logger.warning(
                f"Failed to enter lead {lead_id} into funnel: {result.error}"
            )


class FunnelsService:
    """
    Main funnels service
    
    Responsibilities:
    - Handle ClickFunnels webhooks
    - Enter leads into funnels
    - Track funnel progress
    """
    
    def __init__(self):
        # Database
        self.engine_db = create_async_engine(
            settings.database_url.replace("postgresql://", "postgresql+asyncpg://"),
            pool_size=settings.database_pool_size,
        )
        self.session_factory = async_sessionmaker(self.engine_db, expire_on_commit=False)
        
        # Event bus
        self.event_bus = RedisEventBus(redis_url=settings.redis_url)
        self.publisher = EventPublisher(self.event_bus, "funnels-service")
        
        # ClickFunnels client
        self.cf_client: Optional[ClickFunnelsClient] = None
        if settings.clickfunnels_api_key:
            self.cf_client = ClickFunnelsClient(
                api_key=settings.clickfunnels_api_key,
            )
        
        # Funnel manager
        self.funnel_manager = FunnelManager(self.cf_client)
        
        # Webhook handler
        self.webhook_handler = ClickFunnelsWebhookHandler(
            webhook_secret=settings.clickfunnels_webhook_secret,
            publisher=self.publisher,
        )
        
        # Consumer
        self.consumer = EventConsumer(
            event_bus=self.event_bus,
            service_name="funnels-service",
            consumer_group=ConsumerGroups.FUNNELS,
        )
        
        # Register handlers
        self.consumer.register_handler(
            FunnelEntryHandler(
                self.funnel_manager,
                self.publisher,
            )
        )
        
        # FastAPI app
        self.app = self._create_app()
    
    def _create_app(self) -> FastAPI:
        """Create FastAPI application"""
        
        @asynccontextmanager
        async def lifespan(app: FastAPI):
            logger.info("Starting Funnels Service")
            await self.event_bus.connect()
            
            asyncio.create_task(
                self.consumer.start([Streams.ROUTING])
            )
            
            yield
            
            logger.info("Shutting down Funnels Service")
            await self.consumer.stop()
            await self.event_bus.disconnect()
            if self.cf_client:
                await self.cf_client.close()
            await self.engine_db.dispose()
        
        app = FastAPI(
            title="Acquisition Agent - Funnels Service",
            description="ClickFunnels integration and funnel management",
            version="1.0.0",
            lifespan=lifespan,
        )
        
        @app.get("/health")
        async def health_check():
            return {
                "status": "healthy",
                "service": "funnels",
                "timestamp": datetime.utcnow().isoformat(),
                "clickfunnels_configured": self.cf_client is not None,
            }
        
        @app.post("/webhooks/clickfunnels")
        async def clickfunnels_webhook(
            request: Request,
            x_clickfunnels_signature: Optional[str] = Header(None),
        ):
            """Handle ClickFunnels webhook"""
            body = await request.body()
            payload = await request.json()
            
            # Verify signature
            if x_clickfunnels_signature:
                if not self.webhook_handler.verify_signature(body, x_clickfunnels_signature):
                    return {"error": "Invalid signature"}
            
            event_type = payload.get("event", "unknown")
            
            return await self.webhook_handler.handle_webhook(event_type, payload)
        
        @app.get("/funnels")
        async def list_funnels():
            """List configured funnels"""
            return {
                "funnels": [
                    {
                        "id": config.funnel_id,
                        "name": config.name,
                        "offer_type": config.offer_type.value,
                        "entry_tags": config.entry_tags,
                    }
                    for config in self.funnel_manager.funnel_configs.values()
                ]
            }
        
        @app.get("/funnels/{funnel_id}")
        async def get_funnel(funnel_id: str):
            """Get funnel details"""
            config = self.funnel_manager.get_funnel_config(funnel_id)
            if not config:
                return {"error": "Funnel not found"}
            
            stats = await self.funnel_manager.get_funnel_stats(funnel_id)
            
            return {
                "id": config.funnel_id,
                "name": config.name,
                "offer_type": config.offer_type.value,
                "entry_tags": config.entry_tags,
                "target_tiers": [t.value for t in config.target_tiers],
                "stats": stats.get("stats", {}),
            }
        
        @app.post("/funnels/{funnel_id}/enter")
        async def enter_funnel(funnel_id: str, request: Request):
            """Manually enter a lead into a funnel"""
            data = await request.json()
            
            result = await self.funnel_manager.enter_funnel(
                lead_data=data,
                funnel_id=funnel_id,
            )
            
            return {
                "success": result.success,
                "funnel_id": result.funnel_id,
                "contact_id": result.contact_id,
                "error": result.error,
            }
        
        @app.get("/funnels/for-offer/{offer_type}")
        async def get_funnel_for_offer(offer_type: str, tier: str = "tier_1_hot"):
            """Get appropriate funnel for offer and tier"""
            try:
                offer = OfferType(offer_type)
                qual_tier = QualificationTier(tier)
            except ValueError:
                return {"error": "Invalid offer type or tier"}
            
            funnel_id = self.funnel_manager.get_funnel_for_offer(offer, qual_tier)
            
            if funnel_id:
                config = self.funnel_manager.get_funnel_config(funnel_id)
                return {
                    "funnel_id": funnel_id,
                    "name": config.name if config else None,
                }
            
            return {"funnel_id": None, "message": "No matching funnel"}
        
        return app
    
    async def run(self):
        """Run the service"""
        import uvicorn
        
        setup_logging(level=settings.log_level)
        
        config = uvicorn.Config(
            self.app,
            host=settings.api_host,
            port=settings.api_port + 5,
            log_level=settings.log_level.lower(),
        )
        server = uvicorn.Server(config)
        await server.serve()


def create_app() -> FastAPI:
    """Create FastAPI app for deployment"""
    service = FunnelsService()
    return service.app


if __name__ == "__main__":
    service = FunnelsService()
    asyncio.run(service.run())
