"""
Enrichment Service - Main service orchestrator
"""
import asyncio
from datetime import datetime
from typing import Any, Dict, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from shared.schemas.events import EventType, AcquisitionEvent
from shared.schemas.entities import SignalType
from shared.schemas.database import Base, PersonDB, CompanyDB, LeadDB, SignalDB
from shared.events.bus import RedisEventBus, Streams, ConsumerGroups
from shared.events.publisher import EventPublisher
from shared.events.consumer import EventConsumer, EventHandler, handles
from shared.utils.config import get_settings
from shared.utils.logging import setup_logging, get_logger

from .enrichers import EnricherRegistry, ApolloEnricher, ClearbitEnricher, MockEnricher
from .dedup import DeduplicationEngine, EntityResolver

logger = get_logger(__name__)
settings = get_settings()


@handles(EventType.SIGNAL_CREATED)
class SignalEnrichmentHandler(EventHandler):
    """
    Handles signal.created events
    Enriches data and creates/updates entities
    """
    
    def __init__(
        self,
        enricher_registry: EnricherRegistry,
        session_factory: async_sessionmaker,
        publisher: EventPublisher,
    ):
        self.enrichers = enricher_registry
        self.session_factory = session_factory
        self.publisher = publisher
    
    @property
    def handled_event_types(self):
        return {EventType.SIGNAL_CREATED}
    
    async def handle(self, event: AcquisitionEvent) -> None:
        """Process signal and enrich data"""
        payload = event.payload
        signal_id = payload.get("signal_id")
        signal_type = payload.get("signal_type")
        raw_data = payload.get("raw_data", {})
        
        logger.info(f"Processing signal {signal_id} of type {signal_type}")
        
        async with self.session_factory() as session:
            dedup_engine = DeduplicationEngine(session)
            
            # Check for existing entities
            lead_id, person_id, company_id = await dedup_engine.process_signal(raw_data)
            
            # Extract identifiers
            email = raw_data.get("email")
            domain = raw_data.get("domain") or raw_data.get("company_domain")
            
            # Enrich company if we have domain
            company_data = {}
            if domain and not company_id:
                company_data = await self.enrichers.enrich_company(domain)
            
            # Enrich person if we have email
            person_data = {}
            if email and not person_id:
                person_data = await self.enrichers.enrich_person(email)
            
            # Create or update company
            if company_data or (domain and not company_id):
                company_id = await self._upsert_company(
                    session, company_id, domain, company_data, raw_data
                )
            
            # Create or update person
            if person_data or (email and not person_id):
                person_id = await self._upsert_person(
                    session, person_id, email, person_data, raw_data, company_id
                )
            
            # Create or update lead
            lead_id = await self._upsert_lead(
                session, lead_id, person_id, company_id, event
            )
            
            # Create signal record
            await self._create_signal(
                session, signal_id, signal_type, raw_data, 
                lead_id, person_id, company_id, event
            )
            
            await session.commit()
            
            # Publish enriched event
            await self.publisher.signal_enriched(
                signal_id=signal_id,
                enrichment_data={
                    "lead_id": lead_id,
                    "person_id": person_id,
                    "company_id": company_id,
                    "company_enriched": bool(company_data),
                    "person_enriched": bool(person_data),
                },
                correlation_id=event.correlation_id,
            )
            
            logger.info(
                f"Signal {signal_id} enriched: lead={lead_id}, "
                f"person={person_id}, company={company_id}"
            )
    
    async def _upsert_company(
        self,
        session: AsyncSession,
        company_id: Optional[str],
        domain: str,
        enrichment_data: Dict,
        raw_data: Dict,
    ) -> str:
        """Create or update company"""
        from sqlalchemy import select
        import uuid
        
        if company_id:
            # Update existing
            query = select(CompanyDB).where(CompanyDB.id == company_id)
            result = await session.execute(query)
            company = result.scalar_one_or_none()
            
            if company:
                # Update with enrichment data
                for key, value in enrichment_data.items():
                    if value is not None and hasattr(company, key):
                        current = getattr(company, key)
                        if current is None:
                            setattr(company, key, value)
                
                company.updated_at = datetime.utcnow()
                return str(company.id)
        
        # Create new company
        company = CompanyDB(
            id=uuid.uuid4(),
            name=enrichment_data.get("name") or raw_data.get("company") or domain,
            domain=domain,
            website=enrichment_data.get("website"),
            industry=enrichment_data.get("industry"),
            sub_industry=enrichment_data.get("sub_industry"),
            company_size=enrichment_data.get("company_size"),
            employee_count=enrichment_data.get("employee_count"),
            country=enrichment_data.get("country"),
            city=enrichment_data.get("city"),
            annual_revenue=enrichment_data.get("annual_revenue"),
            funding_total=enrichment_data.get("funding_total"),
            funding_stage=enrichment_data.get("funding_stage"),
            linkedin_url=enrichment_data.get("linkedin_url"),
            twitter_handle=enrichment_data.get("twitter_handle"),
            technologies=enrichment_data.get("technologies", []),
            enrichment_sources=enrichment_data.get("enrichment_sources", []),
        )
        
        session.add(company)
        await session.flush()
        
        return str(company.id)
    
    async def _upsert_person(
        self,
        session: AsyncSession,
        person_id: Optional[str],
        email: str,
        enrichment_data: Dict,
        raw_data: Dict,
        company_id: Optional[str],
    ) -> str:
        """Create or update person"""
        from sqlalchemy import select
        import uuid
        
        if person_id:
            # Update existing
            query = select(PersonDB).where(PersonDB.id == person_id)
            result = await session.execute(query)
            person = result.scalar_one_or_none()
            
            if person:
                for key, value in enrichment_data.items():
                    if value is not None and hasattr(person, key):
                        current = getattr(person, key)
                        if current is None:
                            setattr(person, key, value)
                
                person.updated_at = datetime.utcnow()
                return str(person.id)
        
        # Create new person
        person = PersonDB(
            id=uuid.uuid4(),
            email=email.lower() if email else None,
            first_name=enrichment_data.get("first_name") or raw_data.get("first_name"),
            last_name=enrichment_data.get("last_name") or raw_data.get("last_name"),
            full_name=enrichment_data.get("full_name") or raw_data.get("name"),
            title=enrichment_data.get("title"),
            seniority=enrichment_data.get("seniority"),
            department=enrichment_data.get("department"),
            linkedin_url=enrichment_data.get("linkedin_url"),
            twitter_handle=enrichment_data.get("twitter_handle"),
            phone=enrichment_data.get("phone"),
            company_id=company_id,
            enrichment_sources=enrichment_data.get("enrichment_sources", []),
        )
        
        session.add(person)
        await session.flush()
        
        return str(person.id)
    
    async def _upsert_lead(
        self,
        session: AsyncSession,
        lead_id: Optional[str],
        person_id: Optional[str],
        company_id: Optional[str],
        event: AcquisitionEvent,
    ) -> str:
        """Create or update lead"""
        from sqlalchemy import select
        import uuid
        
        if lead_id:
            # Update existing lead
            query = select(LeadDB).where(LeadDB.id == lead_id)
            result = await session.execute(query)
            lead = result.scalar_one_or_none()
            
            if lead:
                lead.signal_count += 1
                lead.latest_signal_at = datetime.utcnow()
                lead.last_touch_source = event.source
                lead.last_touch_at = datetime.utcnow()
                lead.updated_at = datetime.utcnow()
                return str(lead.id)
        
        # Create new lead
        lead = LeadDB(
            id=uuid.uuid4(),
            person_id=person_id,
            company_id=company_id,
            status="new",
            signal_count=1,
            latest_signal_at=datetime.utcnow(),
            first_touch_source=event.source,
            first_touch_at=datetime.utcnow(),
            last_touch_source=event.source,
            last_touch_at=datetime.utcnow(),
        )
        
        session.add(lead)
        await session.flush()
        
        return str(lead.id)
    
    async def _create_signal(
        self,
        session: AsyncSession,
        signal_id: str,
        signal_type: str,
        raw_data: Dict,
        lead_id: Optional[str],
        person_id: Optional[str],
        company_id: Optional[str],
        event: AcquisitionEvent,
    ) -> None:
        """Create signal record"""
        import uuid
        
        signal = SignalDB(
            id=uuid.uuid4(),
            signal_type=signal_type,
            source=event.payload.get("source", "unknown"),
            confidence=event.payload.get("confidence", 0.5),
            raw_data=raw_data,
            lead_id=lead_id,
            person_id=person_id,
            company_id=company_id,
            detected_at=event.timestamp,
            processed=True,
        )
        
        session.add(signal)


class EnrichmentService:
    """
    Main enrichment service
    
    Responsibilities:
    - Listen for signal events
    - Enrich with external APIs
    - Deduplicate entities
    - Publish enriched events
    """
    
    def __init__(self):
        # Database
        self.engine = create_async_engine(
            settings.database_url.replace("postgresql://", "postgresql+asyncpg://"),
            pool_size=settings.database_pool_size,
        )
        self.session_factory = async_sessionmaker(self.engine, expire_on_commit=False)
        
        # Event bus
        self.event_bus = RedisEventBus(redis_url=settings.redis_url)
        self.publisher = EventPublisher(self.event_bus, "enrichment-service")
        
        # Enrichers
        self.enricher_registry = EnricherRegistry()
        self._setup_enrichers()
        
        # Consumer
        self.consumer = EventConsumer(
            event_bus=self.event_bus,
            service_name="enrichment-service",
            consumer_group=ConsumerGroups.ENRICHMENT,
        )
        
        # Register handlers
        self.consumer.register_handler(
            SignalEnrichmentHandler(
                self.enricher_registry,
                self.session_factory,
                self.publisher,
            )
        )
        
        # FastAPI app
        self.app = self._create_app()
    
    def _setup_enrichers(self):
        """Setup enrichment providers"""
        # Primary: BrightData enrichment (uses SERP + web scraping)
        if settings.brightdata_api_key:
            from .enrichers import BrightDataEnricher
            self.enricher_registry.register(
                BrightDataEnricher(
                    api_key=settings.brightdata_api_key,
                    zone=settings.brightdata_zone,
                )
            )
            logger.info("Using BrightData for enrichment")
        
        # Alternative: SerpApi if configured
        if settings.serpapi_api_key:
            from .enrichers import SerpApiEnricher
            self.enricher_registry.register(
                SerpApiEnricher(settings.serpapi_api_key)
            )
            logger.info("Using SerpApi for enrichment")
        
        # Fallback: Mock for development when no API keys
        if settings.environment == "development" and not settings.brightdata_api_key:
            self.enricher_registry.register(MockEnricher())
            logger.info("Using Mock enricher (development mode)")
    
    def _create_app(self) -> FastAPI:
        """Create FastAPI application"""
        
        @asynccontextmanager
        async def lifespan(app: FastAPI):
            # Startup
            logger.info("Starting Enrichment Service")
            await self.event_bus.connect()
            
            # Start consumer in background
            asyncio.create_task(
                self.consumer.start([Streams.SIGNALS])
            )
            
            yield
            
            # Shutdown
            logger.info("Shutting down Enrichment Service")
            await self.consumer.stop()
            await self.event_bus.disconnect()
            await self.enricher_registry.close()
            await self.engine.dispose()
        
        app = FastAPI(
            title="Acquisition Agent - Enrichment Service",
            description="Data enrichment and deduplication",
            version="1.0.0",
            lifespan=lifespan,
        )
        
        @app.get("/health")
        async def health_check():
            return {
                "status": "healthy",
                "service": "enrichment",
                "timestamp": datetime.utcnow().isoformat(),
            }
        
        @app.post("/enrich/person")
        async def enrich_person(email: str):
            """Manually enrich a person"""
            data = await self.enricher_registry.enrich_person(email)
            return {"email": email, "data": data}
        
        @app.post("/enrich/company")
        async def enrich_company(domain: str):
            """Manually enrich a company"""
            data = await self.enricher_registry.enrich_company(domain)
            return {"domain": domain, "data": data}
        
        return app
    
    async def run(self):
        """Run the service"""
        import uvicorn
        
        setup_logging(level=settings.log_level)
        
        config = uvicorn.Config(
            self.app,
            host=settings.api_host,
            port=settings.api_port + 1,  # Different port from ingestion
            log_level=settings.log_level.lower(),
        )
        server = uvicorn.Server(config)
        await server.serve()


def create_app() -> FastAPI:
    """Create FastAPI app for deployment"""
    service = EnrichmentService()
    return service.app


if __name__ == "__main__":
    service = EnrichmentService()
    asyncio.run(service.run())
