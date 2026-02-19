"""
Ingestion Service - Main service orchestrator
"""
import asyncio
from datetime import datetime
from typing import Any, Dict, List, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from shared.schemas.events import EventType, SignalSource
from shared.schemas.entities import SignalType
from shared.events.bus import RedisEventBus, Streams
from shared.events.publisher import EventPublisher
from shared.events.consumer import EventConsumer, EventHandler, handles
from shared.utils.config import get_settings
from shared.utils.logging import setup_logging, get_logger

from .webhooks import WebhookRouter
from .brightdata import BrightDataClient, BrightDataConfig
from .parsers import SignalParserRegistry

logger = get_logger(__name__)
settings = get_settings()


class IngestionService:
    """
    Main ingestion service
    
    Responsibilities:
    - Receive webhooks from external sources
    - Parse and validate signals
    - Publish events to event bus
    - Schedule scraper jobs
    """
    
    def __init__(self):
        self.event_bus = RedisEventBus(redis_url=settings.redis_url)
        self.publisher = EventPublisher(self.event_bus, "ingestion-service")
        self.parser_registry = SignalParserRegistry()
        
        # Initialize BrightData client if configured
        self.brightdata_client: Optional[BrightDataClient] = None
        if settings.brightdata_api_key:
            self.brightdata_client = BrightDataClient(
                BrightDataConfig(
                    api_key=settings.brightdata_api_key,
                    zone=settings.brightdata_zone,
                    webhook_secret=settings.brightdata_webhook_secret,
                )
            )
        
        # Webhook router
        self.webhook_router = WebhookRouter(self.publisher)
        
        # FastAPI app
        self.app = self._create_app()
    
    def _create_app(self) -> FastAPI:
        """Create FastAPI application"""
        
        @asynccontextmanager
        async def lifespan(app: FastAPI):
            # Startup
            logger.info("Starting Ingestion Service")
            await self.event_bus.connect()
            yield
            # Shutdown
            logger.info("Shutting down Ingestion Service")
            await self.event_bus.disconnect()
            if self.brightdata_client:
                await self.brightdata_client.close()
        
        app = FastAPI(
            title="Acquisition Agent - Ingestion Service",
            description="Signal discovery and ingestion layer",
            version="1.0.0",
            lifespan=lifespan,
        )
        
        # Include webhook routes
        app.include_router(self.webhook_router.router)
        
        # Health check
        @app.get("/health")
        async def health_check():
            return {
                "status": "healthy",
                "service": "ingestion",
                "timestamp": datetime.utcnow().isoformat(),
            }
        
        # Scraper management endpoints
        @app.post("/scrapers/job-postings")
        async def start_job_posting_scraper(request: Request):
            """Start job posting scraper"""
            data = await request.json()
            
            if not self.brightdata_client:
                return {"error": "BrightData not configured"}
            
            job_id = await self.brightdata_client.scrape_job_postings(
                company_domain=data.get("domain"),
                webhook_url=f"{settings.api_host}:{settings.api_port}/webhooks/brightdata",
                job_boards=data.get("job_boards"),
            )
            
            return {"job_id": job_id, "status": "started"}
        
        @app.post("/scrapers/company-info")
        async def start_company_scraper(request: Request):
            """Start company info scraper"""
            data = await request.json()
            
            if not self.brightdata_client:
                return {"error": "BrightData not configured"}
            
            job_id = await self.brightdata_client.scrape_company_info(
                domain=data.get("domain"),
                webhook_url=f"{settings.api_host}:{settings.api_port}/webhooks/brightdata",
            )
            
            return {"job_id": job_id, "status": "started"}
        
        @app.post("/scrapers/serp")
        async def start_serp_scraper(request: Request):
            """Start SERP scraper"""
            data = await request.json()
            
            if not self.brightdata_client:
                return {"error": "BrightData not configured"}
            
            job_id = await self.brightdata_client.search_serp(
                query=data.get("query"),
                webhook_url=f"{settings.api_host}:{settings.api_port}/webhooks/brightdata",
                search_engine=data.get("search_engine", "google"),
                num_results=data.get("num_results", 10),
            )
            
            return {"job_id": job_id, "status": "started"}
        
        @app.post("/scrapers/monitor/shopify")
        async def start_shopify_monitor(request: Request):
            """Start Shopify store monitor"""
            data = await request.json()
            
            if not self.brightdata_client:
                return {"error": "BrightData not configured"}
            
            monitor_id = await self.brightdata_client.monitor_new_shopify_stores(
                webhook_url=f"{settings.api_host}:{settings.api_port}/webhooks/brightdata",
                filters=data.get("filters"),
            )
            
            return {"monitor_id": monitor_id, "status": "started"}
        
        # Manual signal ingestion
        @app.post("/signals/manual")
        async def ingest_manual_signal(request: Request):
            """Manually ingest a signal"""
            data = await request.json()
            
            signal_type = SignalType(data.get("signal_type", "market_trend"))
            
            await self.publisher.signal_created(
                signal_id=f"manual-{datetime.utcnow().timestamp()}",
                signal_type=signal_type.value,
                source=SignalSource.MANUAL_ENTRY.value,
                raw_data=data.get("data", {}),
                confidence=data.get("confidence", 0.8),
            )
            
            return {"status": "ingested"}
        
        return app
    
    async def run(self):
        """Run the service"""
        import uvicorn
        
        setup_logging(level=settings.log_level)
        
        config = uvicorn.Config(
            self.app,
            host=settings.api_host,
            port=settings.api_port,
            log_level=settings.log_level.lower(),
        )
        server = uvicorn.Server(config)
        await server.serve()


# ============== Scheduled Scraper Jobs ==============

class ScraperScheduler:
    """
    Schedules and manages recurring scraper jobs
    """
    
    def __init__(
        self,
        brightdata_client: BrightDataClient,
        webhook_base_url: str,
    ):
        self.client = brightdata_client
        self.webhook_base_url = webhook_base_url
        self._running = False
        self._tasks: List[asyncio.Task] = []
    
    async def start(self):
        """Start scheduler"""
        self._running = True
        
        # Start scheduled jobs
        self._tasks = [
            asyncio.create_task(self._run_job_posting_monitor()),
            asyncio.create_task(self._run_vendor_search_monitor()),
            asyncio.create_task(self._run_funding_news_monitor()),
        ]
        
        logger.info("Scraper scheduler started")
    
    async def stop(self):
        """Stop scheduler"""
        self._running = False
        for task in self._tasks:
            task.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)
    
    async def _run_job_posting_monitor(self):
        """Monitor job postings every hour"""
        keywords = [
            "ecommerce manager",
            "head of growth",
            "performance marketing",
            "shopify developer",
            "ugc creator",
            "marketing automation",
        ]
        
        while self._running:
            try:
                for keyword in keywords:
                    await self.client.search_serp(
                        query=f'"{keyword}" site:linkedin.com/jobs',
                        webhook_url=f"{self.webhook_base_url}/webhooks/brightdata",
                        signal_type=SignalType.JOB_POSTING,
                    )
                    await asyncio.sleep(5)  # Rate limiting
                
                # Wait 1 hour before next run
                await asyncio.sleep(3600)
                
            except Exception as e:
                logger.error(f"Job posting monitor error: {e}")
                await asyncio.sleep(60)
    
    async def _run_vendor_search_monitor(self):
        """Monitor vendor search queries every 30 minutes"""
        queries = [
            '"looking for" ecommerce agency',
            '"need help with" shopify store',
            '"recommendations for" marketing automation',
            'site:reddit.com "recommend" ecommerce',
            '"hiring" ugc creators',
        ]
        
        while self._running:
            try:
                for query in queries:
                    await self.client.search_serp(
                        query=query,
                        webhook_url=f"{self.webhook_base_url}/webhooks/brightdata",
                        signal_type=SignalType.VENDOR_SEARCH,
                    )
                    await asyncio.sleep(5)
                
                # Wait 30 minutes
                await asyncio.sleep(1800)
                
            except Exception as e:
                logger.error(f"Vendor search monitor error: {e}")
                await asyncio.sleep(60)
    
    async def _run_funding_news_monitor(self):
        """Monitor funding news every 2 hours"""
        industries = ["fashion", "luxury", "ecommerce", "d2c", "retail"]
        
        while self._running:
            try:
                for industry in industries:
                    await self.client.search_serp(
                        query=f'{industry} startup funding announcement',
                        webhook_url=f"{self.webhook_base_url}/webhooks/brightdata",
                        signal_type=SignalType.FUNDING_ANNOUNCEMENT,
                        num_results=20,
                    )
                    await asyncio.sleep(5)
                
                # Wait 2 hours
                await asyncio.sleep(7200)
                
            except Exception as e:
                logger.error(f"Funding news monitor error: {e}")
                await asyncio.sleep(60)


def create_app() -> FastAPI:
    """Create FastAPI app for deployment"""
    service = IngestionService()
    return service.app


if __name__ == "__main__":
    service = IngestionService()
    asyncio.run(service.run())
