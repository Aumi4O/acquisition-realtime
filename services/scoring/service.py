"""
Scoring Service - Main service orchestrator
"""
import asyncio
from datetime import datetime
from typing import Any, Dict, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from shared.schemas.events import EventType, AcquisitionEvent
from shared.schemas.entities import OfferType, QualificationTier
from shared.schemas.database import LeadDB, FitScoreDB, SignalDB, PersonDB, CompanyDB
from shared.events.bus import RedisEventBus, Streams, ConsumerGroups
from shared.events.publisher import EventPublisher
from shared.events.consumer import EventConsumer, EventHandler, handles
from shared.utils.config import get_settings
from shared.utils.logging import setup_logging, get_logger

from .engine import ScoringEngine
from .rules import ScoringRules

logger = get_logger(__name__)
settings = get_settings()


@handles(EventType.SIGNAL_ENRICHED, EventType.LEAD_CREATED, EventType.LEAD_UPDATED)
class LeadScoringHandler(EventHandler):
    """
    Handles events that require lead re-scoring
    """
    
    def __init__(
        self,
        scoring_engine: ScoringEngine,
        session_factory: async_sessionmaker,
        publisher: EventPublisher,
    ):
        self.engine = scoring_engine
        self.session_factory = session_factory
        self.publisher = publisher
    
    @property
    def handled_event_types(self):
        return {
            EventType.SIGNAL_ENRICHED,
            EventType.LEAD_CREATED,
            EventType.LEAD_UPDATED,
        }
    
    async def handle(self, event: AcquisitionEvent) -> None:
        """Process event and score lead"""
        payload = event.payload
        lead_id = payload.get("lead_id")
        
        if not lead_id:
            logger.warning(f"No lead_id in event {event.event_id}")
            return
        
        logger.info(f"Scoring lead {lead_id}")
        
        async with self.session_factory() as session:
            # Load lead with related data
            lead = await self._load_lead(session, lead_id)
            
            if not lead:
                logger.warning(f"Lead not found: {lead_id}")
                return
            
            # Score the lead
            score_result = self.engine.calculator.rules.calculate_total_score(lead, None)
            
            # Update lead scores
            await self._update_lead_scores(session, lead_id, score_result)
            
            # Save detailed score breakdown
            await self._save_fit_score(session, lead_id, score_result)
            
            await session.commit()
            
            # Publish scored event
            await self.publisher.lead_scored(
                lead_id=lead_id,
                fit_score=score_result["fit_score"],
                intent_score=score_result["intent_score"],
                engagement_score=score_result["engagement_score"],
                total_score=score_result["total_score"],
                qualification_tier=score_result["qualification_tier"].value,
                score_breakdown={
                    "icp": score_result["icp_breakdown"],
                    "signals": score_result["signal_breakdown"],
                },
                correlation_id=event.correlation_id,
            )
            
            # Check if qualified
            if score_result["qualification_tier"] in [
                QualificationTier.TIER_1_HOT,
                QualificationTier.TIER_2_WARM,
            ]:
                await self.publisher.lead_qualified(
                    lead_id=lead_id,
                    qualification_tier=score_result["qualification_tier"].value,
                    reason=f"Score: {score_result['total_score']:.1f}",
                    correlation_id=event.correlation_id,
                )
            
            logger.info(
                f"Lead {lead_id} scored: {score_result['total_score']:.1f} "
                f"({score_result['qualification_tier'].value})"
            )
    
    async def _load_lead(self, session: AsyncSession, lead_id: str):
        """Load lead with all related data"""
        from shared.schemas.entities import Lead, Person, Company, Signal
        
        # Load lead
        query = select(LeadDB).where(LeadDB.id == lead_id)
        result = await session.execute(query)
        lead_db = result.scalar_one_or_none()
        
        if not lead_db:
            return None
        
        # Load person
        person = None
        if lead_db.person_id:
            query = select(PersonDB).where(PersonDB.id == lead_db.person_id)
            result = await session.execute(query)
            person_db = result.scalar_one_or_none()
            if person_db:
                person = Person(
                    id=str(person_db.id),
                    email=person_db.email,
                    first_name=person_db.first_name,
                    last_name=person_db.last_name,
                    full_name=person_db.full_name,
                    title=person_db.title,
                    seniority=person_db.seniority,
                    department=person_db.department,
                    linkedin_url=person_db.linkedin_url,
                )
        
        # Load company
        company = None
        if lead_db.company_id:
            query = select(CompanyDB).where(CompanyDB.id == lead_db.company_id)
            result = await session.execute(query)
            company_db = result.scalar_one_or_none()
            if company_db:
                company = Company(
                    id=str(company_db.id),
                    name=company_db.name,
                    domain=company_db.domain,
                    industry=company_db.industry,
                    sub_industry=company_db.sub_industry,
                    company_size=company_db.company_size,
                    employee_count=company_db.employee_count,
                    country=company_db.country,
                    platforms=company_db.platforms or [],
                    technologies=company_db.technologies or [],
                )
        
        # Load signals
        query = select(SignalDB).where(SignalDB.lead_id == lead_id)
        result = await session.execute(query)
        signals_db = result.scalars().all()
        
        signals = [
            Signal(
                id=str(s.id),
                signal_type=s.signal_type,
                source=s.source,
                confidence=s.confidence,
                recency_score=s.recency_score,
                raw_data=s.raw_data or {},
                detected_at=s.detected_at,
            )
            for s in signals_db
        ]
        
        return Lead(
            id=str(lead_db.id),
            person=person,
            company=company,
            signals=signals,
            signal_count=len(signals),
        )
    
    async def _update_lead_scores(
        self,
        session: AsyncSession,
        lead_id: str,
        score_result: Dict,
    ) -> None:
        """Update lead with new scores"""
        stmt = (
            update(LeadDB)
            .where(LeadDB.id == lead_id)
            .values(
                fit_score=score_result["fit_score"],
                intent_score=score_result["intent_score"],
                engagement_score=score_result["engagement_score"],
                total_score=score_result["total_score"],
                qualification_tier=score_result["qualification_tier"],
                assigned_offer=score_result["best_offer"],
                updated_at=datetime.utcnow(),
            )
        )
        await session.execute(stmt)
    
    async def _save_fit_score(
        self,
        session: AsyncSession,
        lead_id: str,
        score_result: Dict,
    ) -> None:
        """Save detailed score breakdown"""
        import uuid
        
        icp = score_result["icp_breakdown"]
        signals = score_result["signal_breakdown"]
        
        fit_score = FitScoreDB(
            id=uuid.uuid4(),
            lead_id=lead_id,
            icp_match=icp.get("industry", 0) * 100,
            role_match=icp.get("role", 0) * 100,
            budget_proxy=icp.get("size", 0) * 100,
            urgency_signal=signals.get("intent_score", 0),
            signal_count_score=signals.get("signal_count_score", 0),
            signal_recency_score=signals.get("recency_score", 0),
            source_reliability_score=50,
            tier_1_score=score_result["fit_score"],
            tier_2_score=score_result["intent_score"],
            tier_3_score=0,
            total_score=score_result["total_score"],
            scored_at=datetime.utcnow(),
            scoring_version="1.0",
            score_breakdown={
                "icp": icp,
                "signals": signals,
            },
        )
        
        session.add(fit_score)


class ScoringService:
    """
    Main scoring service
    
    Responsibilities:
    - Listen for lead events
    - Calculate and update scores
    - Publish qualification events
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
        self.publisher = EventPublisher(self.event_bus, "scoring-service")
        
        # Scoring engine
        self.scoring_engine = ScoringEngine()
        
        # Consumer
        self.consumer = EventConsumer(
            event_bus=self.event_bus,
            service_name="scoring-service",
            consumer_group=ConsumerGroups.SCORING,
        )
        
        # Register handlers
        self.consumer.register_handler(
            LeadScoringHandler(
                self.scoring_engine,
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
            # Startup
            logger.info("Starting Scoring Service")
            await self.event_bus.connect()
            
            # Start consumer
            asyncio.create_task(
                self.consumer.start([Streams.SIGNALS, Streams.LEADS])
            )
            
            yield
            
            # Shutdown
            logger.info("Shutting down Scoring Service")
            await self.consumer.stop()
            await self.event_bus.disconnect()
            await self.engine_db.dispose()
        
        app = FastAPI(
            title="Acquisition Agent - Scoring Service",
            description="Lead qualification engine",
            version="1.0.0",
            lifespan=lifespan,
        )
        
        @app.get("/health")
        async def health_check():
            return {
                "status": "healthy",
                "service": "scoring",
                "timestamp": datetime.utcnow().isoformat(),
            }
        
        @app.post("/score/{lead_id}")
        async def score_lead(lead_id: str, offer_type: Optional[str] = None):
            """Manually trigger lead scoring"""
            # Create a synthetic event
            event = AcquisitionEvent(
                event_type=EventType.LEAD_UPDATED,
                source="api",
                payload={"lead_id": lead_id},
            )
            
            handler = LeadScoringHandler(
                self.scoring_engine,
                self.session_factory,
                self.publisher,
            )
            
            await handler.handle(event)
            
            return {"status": "scored", "lead_id": lead_id}
        
        @app.get("/scores/{lead_id}")
        async def get_scores(lead_id: str):
            """Get scoring history for lead"""
            async with self.session_factory() as session:
                query = (
                    select(FitScoreDB)
                    .where(FitScoreDB.lead_id == lead_id)
                    .order_by(FitScoreDB.scored_at.desc())
                    .limit(10)
                )
                result = await session.execute(query)
                scores = result.scalars().all()
                
                return {
                    "lead_id": lead_id,
                    "scores": [
                        {
                            "total_score": s.total_score,
                            "fit_score": s.tier_1_score,
                            "intent_score": s.tier_2_score,
                            "scored_at": s.scored_at.isoformat(),
                        }
                        for s in scores
                    ]
                }
        
        @app.get("/thresholds")
        async def get_thresholds():
            """Get scoring thresholds"""
            return {
                "tier_1_hot": settings.tier_1_threshold,
                "tier_2_warm": settings.tier_2_threshold,
                "tier_3_cold": settings.tier_3_threshold,
            }
        
        return app
    
    async def run(self):
        """Run the service"""
        import uvicorn
        
        setup_logging(level=settings.log_level)
        
        config = uvicorn.Config(
            self.app,
            host=settings.api_host,
            port=settings.api_port + 2,
            log_level=settings.log_level.lower(),
        )
        server = uvicorn.Server(config)
        await server.serve()


def create_app() -> FastAPI:
    """Create FastAPI app for deployment"""
    service = ScoringService()
    return service.app


if __name__ == "__main__":
    service = ScoringService()
    asyncio.run(service.run())
