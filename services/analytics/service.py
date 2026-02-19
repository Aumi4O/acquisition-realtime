"""
Analytics Service - Main service orchestrator
"""
import asyncio
from datetime import datetime
from typing import Any, Dict, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from shared.schemas.events import EventType, AcquisitionEvent
from shared.schemas.entities import OfferType
from shared.schemas.database import ExperimentDB
from shared.events.bus import RedisEventBus, Streams, ConsumerGroups
from shared.events.publisher import EventPublisher
from shared.events.consumer import EventConsumer, EventHandler, handles
from shared.utils.config import get_settings
from shared.utils.logging import setup_logging, get_logger

from .metrics import MetricsCollector, KPICalculator, MetricPeriod
from .experiments import ExperimentEngine, ExperimentVariant

logger = get_logger(__name__)
settings = get_settings()


@handles(
    EventType.SIGNAL_CREATED,
    EventType.LEAD_SCORED,
    EventType.OUTREACH_SENT,
    EventType.OUTREACH_REPLIED,
    EventType.MEETING_BOOKED,
    EventType.DEAL_WON,
)
class AnalyticsEventHandler(EventHandler):
    """
    Handles events for analytics tracking
    """
    
    def __init__(self, session_factory: async_sessionmaker):
        self.session_factory = session_factory
    
    @property
    def handled_event_types(self):
        return {
            EventType.SIGNAL_CREATED,
            EventType.LEAD_SCORED,
            EventType.OUTREACH_SENT,
            EventType.OUTREACH_REPLIED,
            EventType.MEETING_BOOKED,
            EventType.DEAL_WON,
        }
    
    async def handle(self, event: AcquisitionEvent) -> None:
        """Track event for analytics"""
        # Events are already logged in event_logs table
        # This handler could do additional processing like:
        # - Real-time metric updates
        # - Alert triggering
        # - Dashboard cache invalidation
        
        logger.debug(f"Analytics tracking: {event.event_type.value}")


class AnalyticsService:
    """
    Main analytics service
    
    Responsibilities:
    - Collect and aggregate metrics
    - Calculate KPIs
    - Manage experiments
    - Provide dashboard data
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
        self.publisher = EventPublisher(self.event_bus, "analytics-service")
        
        # Consumer
        self.consumer = EventConsumer(
            event_bus=self.event_bus,
            service_name="analytics-service",
            consumer_group=ConsumerGroups.ANALYTICS,
        )
        
        # Register handlers
        self.consumer.register_handler(
            AnalyticsEventHandler(self.session_factory)
        )
        
        # FastAPI app
        self.app = self._create_app()
    
    def _create_app(self) -> FastAPI:
        """Create FastAPI application"""
        
        @asynccontextmanager
        async def lifespan(app: FastAPI):
            logger.info("Starting Analytics Service")
            await self.event_bus.connect()
            
            asyncio.create_task(
                self.consumer.start([
                    Streams.SIGNALS,
                    Streams.LEADS,
                    Streams.OUTREACH,
                    Streams.OUTCOMES,
                ])
            )
            
            yield
            
            logger.info("Shutting down Analytics Service")
            await self.consumer.stop()
            await self.event_bus.disconnect()
            await self.engine_db.dispose()
        
        app = FastAPI(
            title="Acquisition Agent - Analytics Service",
            description="Metrics, dashboards, and experiments",
            version="1.0.0",
            lifespan=lifespan,
        )
        
        @app.get("/health")
        async def health_check():
            return {
                "status": "healthy",
                "service": "analytics",
                "timestamp": datetime.utcnow().isoformat(),
            }
        
        # ============== Dashboard Endpoints ==============
        
        @app.get("/dashboard")
        async def get_dashboard(period: str = "last_7_days"):
            """Get main dashboard data"""
            try:
                metric_period = MetricPeriod(period)
            except ValueError:
                metric_period = MetricPeriod.LAST_7_DAYS
            
            async with self.session_factory() as session:
                collector = MetricsCollector(session)
                calculator = KPICalculator(collector)
                
                return await calculator.get_pipeline_kpis(metric_period)
        
        @app.get("/dashboard/signals")
        async def get_signals_dashboard(period: str = "last_7_days"):
            """Get signals dashboard"""
            try:
                metric_period = MetricPeriod(period)
            except ValueError:
                metric_period = MetricPeriod.LAST_7_DAYS
            
            async with self.session_factory() as session:
                collector = MetricsCollector(session)
                
                signals = await collector.get_signals_count(
                    metric_period, by_type=True, by_source=True
                )
                
                return {
                    "period": period,
                    "total": signals.value,
                    "by_type": signals.breakdown.get("by_type", {}) if signals.breakdown else {},
                    "by_source": signals.breakdown.get("by_source", {}) if signals.breakdown else {},
                }
        
        @app.get("/dashboard/leads")
        async def get_leads_dashboard(period: str = "last_7_days"):
            """Get leads dashboard"""
            try:
                metric_period = MetricPeriod(period)
            except ValueError:
                metric_period = MetricPeriod.LAST_7_DAYS
            
            async with self.session_factory() as session:
                collector = MetricsCollector(session)
                
                leads = await collector.get_leads_count(
                    metric_period, by_status=True, by_tier=True, by_offer=True
                )
                qualified = await collector.get_qualified_leads_count(metric_period)
                
                return {
                    "period": period,
                    "total": leads.value,
                    "qualified": qualified.value,
                    "qualification_rate": (
                        qualified.value / leads.value * 100
                        if leads.value > 0 else 0
                    ),
                    "by_status": leads.breakdown.get("by_status", {}) if leads.breakdown else {},
                    "by_tier": leads.breakdown.get("by_tier", {}) if leads.breakdown else {},
                    "by_offer": leads.breakdown.get("by_offer", {}) if leads.breakdown else {},
                }
        
        @app.get("/dashboard/outreach")
        async def get_outreach_dashboard(period: str = "last_7_days"):
            """Get outreach dashboard"""
            try:
                metric_period = MetricPeriod(period)
            except ValueError:
                metric_period = MetricPeriod.LAST_7_DAYS
            
            async with self.session_factory() as session:
                collector = MetricsCollector(session)
                metrics = await collector.get_outreach_metrics(metric_period)
                
                return {
                    "period": period,
                    "sent": metrics["sent"].value,
                    "delivered": metrics["delivered"].value,
                    "opened": metrics["opened"].value,
                    "clicked": metrics["clicked"].value,
                    "replied": metrics["replied"].value,
                    "rates": {
                        "delivery": round(metrics["delivery_rate"].value, 1),
                        "open": round(metrics["open_rate"].value, 1),
                        "click": round(metrics["click_rate"].value, 1),
                        "reply": round(metrics["reply_rate"].value, 1),
                    },
                }
        
        @app.get("/dashboard/outcomes")
        async def get_outcomes_dashboard(period: str = "last_7_days"):
            """Get outcomes dashboard"""
            try:
                metric_period = MetricPeriod(period)
            except ValueError:
                metric_period = MetricPeriod.LAST_7_DAYS
            
            async with self.session_factory() as session:
                collector = MetricsCollector(session)
                metrics = await collector.get_outcome_metrics(metric_period)
                
                return {
                    "period": period,
                    "meetings_booked": metrics["meetings_booked"].value,
                    "deals_won": metrics["deals_won"].value,
                    "revenue": metrics["revenue"].value,
                    "avg_deal_size": (
                        metrics["revenue"].value / metrics["deals_won"].value
                        if metrics["deals_won"].value > 0 else 0
                    ),
                }
        
        @app.get("/dashboard/offer/{offer_type}")
        async def get_offer_dashboard(offer_type: str, period: str = "last_7_days"):
            """Get dashboard for specific offer"""
            try:
                offer = OfferType(offer_type)
                metric_period = MetricPeriod(period)
            except ValueError:
                return {"error": "Invalid offer type or period"}
            
            async with self.session_factory() as session:
                collector = MetricsCollector(session)
                calculator = KPICalculator(collector)
                
                return await calculator.get_offer_kpis(offer, metric_period)
        
        # ============== Experiment Endpoints ==============
        
        @app.get("/experiments")
        async def list_experiments(status: Optional[str] = None):
            """List experiments"""
            async with self.session_factory() as session:
                query = select(ExperimentDB)
                if status:
                    query = query.where(ExperimentDB.status == status)
                query = query.order_by(ExperimentDB.created_at.desc())
                
                result = await session.execute(query)
                experiments = result.scalars().all()
                
                return {
                    "experiments": [
                        {
                            "id": str(e.id),
                            "name": e.name,
                            "type": e.experiment_type,
                            "status": e.status,
                            "variants": len(e.variants or []),
                            "winner": e.winner,
                            "confidence": e.confidence,
                            "created_at": e.created_at.isoformat() if e.created_at else None,
                        }
                        for e in experiments
                    ]
                }
        
        @app.post("/experiments")
        async def create_experiment(request: Dict[str, Any]):
            """Create a new experiment"""
            async with self.session_factory() as session:
                engine = ExperimentEngine(session)
                
                variants = [
                    ExperimentVariant(
                        id=v.get("id", f"variant_{i}"),
                        name=v.get("name", f"Variant {i}"),
                        weight=v.get("weight", 1.0),
                        config=v.get("config"),
                    )
                    for i, v in enumerate(request.get("variants", []))
                ]
                
                experiment_id = await engine.create_experiment(
                    name=request.get("name", "Unnamed Experiment"),
                    experiment_type=request.get("type", "subject_line"),
                    variants=variants,
                    target_offer=request.get("target_offer"),
                    target_segment=request.get("target_segment"),
                )
                
                return {"experiment_id": experiment_id}
        
        @app.post("/experiments/{experiment_id}/start")
        async def start_experiment(experiment_id: str):
            """Start an experiment"""
            async with self.session_factory() as session:
                engine = ExperimentEngine(session)
                success = await engine.start_experiment(experiment_id)
                return {"success": success}
        
        @app.post("/experiments/{experiment_id}/stop")
        async def stop_experiment(experiment_id: str):
            """Stop an experiment"""
            async with self.session_factory() as session:
                engine = ExperimentEngine(session)
                success = await engine.stop_experiment(experiment_id)
                return {"success": success}
        
        @app.get("/experiments/{experiment_id}/results")
        async def get_experiment_results(experiment_id: str):
            """Get experiment results"""
            async with self.session_factory() as session:
                engine = ExperimentEngine(session)
                results = await engine.get_results(experiment_id)
                
                return {
                    "experiment_id": results.experiment_id,
                    "variants": results.variants,
                    "winner": results.winner,
                    "confidence": round(results.confidence * 100, 1),
                    "sample_size": results.sample_size,
                    "is_significant": results.is_significant,
                }
        
        return app
    
    async def run(self):
        """Run the service"""
        import uvicorn
        
        setup_logging(level=settings.log_level)
        
        config = uvicorn.Config(
            self.app,
            host=settings.api_host,
            port=settings.api_port + 6,
            log_level=settings.log_level.lower(),
        )
        server = uvicorn.Server(config)
        await server.serve()


def create_app() -> FastAPI:
    """Create FastAPI app for deployment"""
    service = AnalyticsService()
    return service.app


if __name__ == "__main__":
    service = AnalyticsService()
    asyncio.run(service.run())
