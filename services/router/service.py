"""
Router Service - Main service orchestrator
"""
import asyncio
from datetime import datetime
from typing import Any, Dict, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from shared.schemas.events import EventType, AcquisitionEvent
from shared.schemas.entities import OfferType, QualificationTier, ChannelType
from shared.schemas.database import LeadDB
from shared.events.bus import RedisEventBus, Streams, ConsumerGroups
from shared.events.publisher import EventPublisher
from shared.events.consumer import EventConsumer, EventHandler, handles
from shared.utils.config import get_settings
from shared.utils.logging import setup_logging, get_logger

from .engine import RoutingEngine, OfferRouter

logger = get_logger(__name__)
settings = get_settings()


@handles(EventType.LEAD_SCORED, EventType.LEAD_QUALIFIED)
class LeadRoutingHandler(EventHandler):
    """
    Handles lead scoring events and routes leads
    """
    
    def __init__(
        self,
        routing_engine: RoutingEngine,
        session_factory: async_sessionmaker,
        publisher: EventPublisher,
    ):
        self.engine = routing_engine
        self.session_factory = session_factory
        self.publisher = publisher
    
    @property
    def handled_event_types(self):
        return {EventType.LEAD_SCORED, EventType.LEAD_QUALIFIED}
    
    async def handle(self, event: AcquisitionEvent) -> None:
        """Process scored lead and route"""
        payload = event.payload
        lead_id = payload.get("lead_id")
        
        if not lead_id:
            return
        
        # Only route qualified leads
        tier_str = payload.get("qualification_tier")
        if tier_str:
            tier = QualificationTier(tier_str)
            if tier == QualificationTier.TIER_4_UNQUALIFIED:
                logger.debug(f"Skipping unqualified lead {lead_id}")
                return
        
        logger.info(f"Routing lead {lead_id}")
        
        async with self.session_factory() as session:
            # Load lead
            lead = await self._load_lead(session, lead_id)
            
            if not lead:
                logger.warning(f"Lead not found: {lead_id}")
                return
            
            # Get scoring data from event
            score = payload.get("total_score", lead.total_score)
            tier = QualificationTier(payload.get("qualification_tier", "tier_4_unqualified"))
            best_offer = OfferType(payload.get("best_offer", lead.assigned_offer.value if lead.assigned_offer else "b2b_luxury_ecom"))
            
            # Convert DB lead to domain lead
            from shared.schemas.entities import Lead, Person, Company
            domain_lead = Lead(
                id=str(lead.id),
                person=Person(
                    email=lead.person.email if lead.person else None,
                    title=lead.person.title if lead.person else None,
                    linkedin_url=lead.person.linkedin_url if lead.person else None,
                    phone=lead.person.phone if lead.person else None,
                ) if lead.person else None,
                company=Company(
                    name=lead.company.name if lead.company else None,
                    industry=lead.company.industry if lead.company else None,
                    employee_count=lead.company.employee_count if lead.company else None,
                    annual_revenue=lead.company.annual_revenue if lead.company else None,
                ) if lead.company else None,
                signals=[],
                consent_email=lead.consent_email,
                consent_phone=lead.consent_phone,
            )
            
            # Route the lead
            decision = self.engine.route(domain_lead, best_offer, score, tier)
            
            # Update lead with routing
            await self._update_lead_routing(session, lead_id, decision)
            await session.commit()
            
            # Publish routing event
            await self.publisher.offer_routed(
                lead_id=lead_id,
                offer_type=decision.offer_type.value,
                funnel=decision.funnel_id,
                channels=[c.value for c in decision.channels],
                message_strategy=decision.message_strategy,
                routing_reason=decision.routing_reason,
                correlation_id=event.correlation_id,
            )
            
            # Check for human review
            if decision.human_review_required:
                await self.publisher.human_review_required(
                    lead_id=lead_id,
                    reason=decision.review_reason or "routing_review",
                    review_type="high_value",
                    priority="high" if tier == QualificationTier.TIER_1_HOT else "normal",
                    correlation_id=event.correlation_id,
                )
            
            logger.info(
                f"Lead {lead_id} routed to {decision.offer_type.value} "
                f"via {decision.funnel_id}"
            )
    
    async def _load_lead(self, session: AsyncSession, lead_id: str):
        """Load lead from database"""
        from shared.schemas.database import LeadDB, PersonDB, CompanyDB
        from sqlalchemy.orm import selectinload
        
        query = (
            select(LeadDB)
            .options(
                selectinload(LeadDB.person),
                selectinload(LeadDB.company),
            )
            .where(LeadDB.id == lead_id)
        )
        result = await session.execute(query)
        return result.scalar_one_or_none()
    
    async def _update_lead_routing(
        self,
        session: AsyncSession,
        lead_id: str,
        decision,
    ) -> None:
        """Update lead with routing decision"""
        stmt = (
            update(LeadDB)
            .where(LeadDB.id == lead_id)
            .values(
                assigned_offer=decision.offer_type,
                assigned_funnel=decision.funnel_id,
                assigned_channels=[c.value for c in decision.channels],
                updated_at=datetime.utcnow(),
            )
        )
        await session.execute(stmt)


class RouterService:
    """
    Main router service
    
    Responsibilities:
    - Listen for scored leads
    - Route to offers and channels
    - Publish routing events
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
        self.publisher = EventPublisher(self.event_bus, "router-service")
        
        # Routing engine
        self.routing_engine = RoutingEngine()
        
        # Consumer
        self.consumer = EventConsumer(
            event_bus=self.event_bus,
            service_name="router-service",
            consumer_group=ConsumerGroups.ROUTING,
        )
        
        # Register handlers
        self.consumer.register_handler(
            LeadRoutingHandler(
                self.routing_engine,
                self.session_factory,
                self.publisher,
            )
        )
        
        # FastAPI app
        self.app = self._create_app()
    
    def _create_app(self) -> FastAPI:
        """Create FastAPI application"""
        
        @asynccontextmanager
        async def lifespan(app: FastAPI):
            logger.info("Starting Router Service")
            await self.event_bus.connect()
            
            asyncio.create_task(
                self.consumer.start([Streams.SCORING, Streams.LEADS])
            )
            
            yield
            
            logger.info("Shutting down Router Service")
            await self.consumer.stop()
            await self.event_bus.disconnect()
            await self.engine_db.dispose()
        
        app = FastAPI(
            title="Acquisition Agent - Router Service",
            description="Offer and channel routing",
            version="1.0.0",
            lifespan=lifespan,
        )
        
        @app.get("/health")
        async def health_check():
            return {
                "status": "healthy",
                "service": "router",
                "timestamp": datetime.utcnow().isoformat(),
            }
        
        @app.get("/rules/{offer_type}")
        async def get_routing_rules(offer_type: str):
            """Get routing rules for an offer"""
            try:
                offer = OfferType(offer_type)
                return self.routing_engine.offer_router.get_routing_rules(offer)
            except ValueError:
                return {"error": f"Unknown offer type: {offer_type}"}
        
        @app.get("/rules")
        async def get_all_rules():
            """Get all routing rules"""
            return {
                offer.value: self.routing_engine.offer_router.get_routing_rules(offer)
                for offer in OfferType
            }
        
        @app.get("/stats")
        async def get_stats():
            """Get routing statistics"""
            return self.routing_engine.get_stats()
        
        @app.post("/route/{lead_id}")
        async def route_lead(lead_id: str):
            """Manually trigger lead routing"""
            event = AcquisitionEvent(
                event_type=EventType.LEAD_SCORED,
                source="api",
                payload={"lead_id": lead_id},
            )
            
            handler = LeadRoutingHandler(
                self.routing_engine,
                self.session_factory,
                self.publisher,
            )
            
            await handler.handle(event)
            
            return {"status": "routed", "lead_id": lead_id}
        
        return app
    
    async def run(self):
        """Run the service"""
        import uvicorn
        
        setup_logging(level=settings.log_level)
        
        config = uvicorn.Config(
            self.app,
            host=settings.api_host,
            port=settings.api_port + 3,
            log_level=settings.log_level.lower(),
        )
        server = uvicorn.Server(config)
        await server.serve()


def create_app() -> FastAPI:
    """Create FastAPI app for deployment"""
    service = RouterService()
    return service.app


if __name__ == "__main__":
    service = RouterService()
    asyncio.run(service.run())
