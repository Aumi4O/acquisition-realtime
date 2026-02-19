"""
BrightData Integration
Web Scraper API, Browser API, SERP API integration
"""
import hashlib
import hmac
import json
from datetime import datetime
from typing import Any, Dict, List, Optional
import httpx
from pydantic import BaseModel

from shared.schemas.events import SignalSource, Provenance, AcquisitionEvent, EventType
from shared.schemas.entities import SignalType
from shared.events.publisher import EventPublisher
from shared.utils.logging import get_logger

logger = get_logger(__name__)


class BrightDataConfig(BaseModel):
    """BrightData API configuration"""
    api_key: str
    zone: str
    webhook_secret: str
    base_url: str = "https://api.brightdata.com"


class ScraperJob(BaseModel):
    """BrightData scraper job configuration"""
    job_id: str
    scraper_type: str  # web_scraper, browser, serp
    target_url: Optional[str] = None
    search_query: Optional[str] = None
    parameters: Dict[str, Any] = {}
    webhook_url: str
    signal_type: SignalType
    offer_context: Optional[str] = None


class BrightDataClient:
    """
    Client for BrightData APIs
    
    Supports:
    - Web Scraper API: Structured data extraction
    - Browser API: JavaScript rendering
    - SERP API: Search engine results
    """
    
    def __init__(self, config: BrightDataConfig):
        self.config = config
        self.client = httpx.AsyncClient(
            base_url=config.base_url,
            headers={
                "Authorization": f"Bearer {config.api_key}",
                "Content-Type": "application/json",
            },
            timeout=30.0,
        )
    
    async def close(self):
        await self.client.aclose()
    
    # ============== Web Scraper API ==============
    
    async def scrape_website(
        self,
        url: str,
        webhook_url: str,
        extraction_rules: Dict[str, Any],
        signal_type: SignalType,
    ) -> str:
        """
        Start a web scraping job
        
        Args:
            url: Target URL to scrape
            webhook_url: URL to receive results
            extraction_rules: Data extraction configuration
            signal_type: Type of signal we're looking for
            
        Returns:
            Job ID
        """
        payload = {
            "url": url,
            "webhook": webhook_url,
            "extraction": extraction_rules,
            "render_js": True,
            "metadata": {
                "signal_type": signal_type.value,
                "requested_at": datetime.utcnow().isoformat(),
            }
        }
        
        response = await self.client.post(
            f"/web-scraper/v1/jobs",
            json=payload,
        )
        response.raise_for_status()
        
        result = response.json()
        job_id = result["job_id"]
        
        logger.info(f"Started scraper job {job_id} for {url}")
        return job_id
    
    # ============== SERP API ==============
    
    async def search_serp(
        self,
        query: str,
        webhook_url: str,
        search_engine: str = "google",
        country: str = "us",
        num_results: int = 10,
        signal_type: SignalType = SignalType.VENDOR_SEARCH,
    ) -> str:
        """
        Search engine results scraping
        
        Use cases:
        - Find "looking for vendor" posts
        - Monitor competitor mentions
        - Track industry trends
        """
        payload = {
            "query": query,
            "search_engine": search_engine,
            "country": country,
            "num_results": num_results,
            "webhook": webhook_url,
            "metadata": {
                "signal_type": signal_type.value,
                "query": query,
            }
        }
        
        response = await self.client.post(
            f"/serp/v1/search",
            json=payload,
        )
        response.raise_for_status()
        
        result = response.json()
        return result["job_id"]
    
    # ============== Browser API ==============
    
    async def browser_scrape(
        self,
        url: str,
        webhook_url: str,
        actions: List[Dict[str, Any]],
        signal_type: SignalType,
    ) -> str:
        """
        Browser-based scraping with JavaScript execution
        
        Use cases:
        - LinkedIn profiles (careful with ToS)
        - Dynamic job boards
        - SPAs
        """
        payload = {
            "url": url,
            "webhook": webhook_url,
            "actions": actions,
            "wait_for": "networkidle",
            "metadata": {
                "signal_type": signal_type.value,
            }
        }
        
        response = await self.client.post(
            f"/browser/v1/jobs",
            json=payload,
        )
        response.raise_for_status()
        
        result = response.json()
        return result["job_id"]
    
    # ============== Pre-built Scrapers ==============
    
    async def scrape_job_postings(
        self,
        company_domain: str,
        webhook_url: str,
        job_boards: List[str] = None,
    ) -> str:
        """Scrape job postings for a company"""
        job_boards = job_boards or ["linkedin", "indeed", "glassdoor"]
        
        # This would use BrightData's pre-built job scraper
        payload = {
            "company_domain": company_domain,
            "sources": job_boards,
            "webhook": webhook_url,
            "metadata": {
                "signal_type": SignalType.JOB_POSTING.value,
            }
        }
        
        response = await self.client.post(
            f"/datasets/v1/jobs/trigger",
            json=payload,
        )
        response.raise_for_status()
        
        return response.json()["job_id"]
    
    async def scrape_company_info(
        self,
        domain: str,
        webhook_url: str,
    ) -> str:
        """Scrape company information"""
        payload = {
            "domain": domain,
            "webhook": webhook_url,
            "include": ["company_info", "tech_stack", "social_profiles"],
        }
        
        response = await self.client.post(
            f"/datasets/v1/company/trigger",
            json=payload,
        )
        response.raise_for_status()
        
        return response.json()["job_id"]
    
    async def monitor_new_shopify_stores(
        self,
        webhook_url: str,
        filters: Dict[str, Any] = None,
    ) -> str:
        """Monitor for new Shopify store launches"""
        payload = {
            "dataset": "shopify_stores",
            "webhook": webhook_url,
            "filters": filters or {},
            "schedule": "realtime",  # or "hourly", "daily"
        }
        
        response = await self.client.post(
            f"/datasets/v1/monitor",
            json=payload,
        )
        response.raise_for_status()
        
        return response.json()["monitor_id"]


class BrightDataWebhookHandler:
    """
    Handles incoming webhooks from BrightData
    Validates, parses, and publishes events
    """
    
    def __init__(
        self,
        webhook_secret: str,
        event_publisher: EventPublisher,
    ):
        self.webhook_secret = webhook_secret
        self.publisher = event_publisher
    
    def verify_signature(
        self,
        payload: bytes,
        signature: str,
    ) -> bool:
        """Verify webhook signature"""
        expected = hmac.new(
            self.webhook_secret.encode(),
            payload,
            hashlib.sha256,
        ).hexdigest()
        
        return hmac.compare_digest(expected, signature)
    
    async def handle_webhook(
        self,
        payload: Dict[str, Any],
        headers: Dict[str, str],
    ) -> Dict[str, Any]:
        """
        Process incoming BrightData webhook
        
        Returns:
            Processing result with signal IDs
        """
        # Extract metadata
        job_id = payload.get("job_id")
        status = payload.get("status")
        metadata = payload.get("metadata", {})
        signal_type_str = metadata.get("signal_type")
        
        if status != "completed":
            logger.warning(f"Job {job_id} status: {status}")
            return {"status": "ignored", "reason": f"Job status: {status}"}
        
        # Parse signal type
        try:
            signal_type = SignalType(signal_type_str) if signal_type_str else SignalType.MARKET_TREND
        except ValueError:
            signal_type = SignalType.MARKET_TREND
        
        # Extract results
        results = payload.get("results", [])
        if not results:
            results = [payload.get("data", {})]
        
        # Create provenance
        provenance = Provenance(
            original_source=f"brightdata:{job_id}",
            collection_method="web_scraper",
            collection_timestamp=datetime.utcnow(),
            legal_basis="legitimate_interest",
            processing_purposes=["lead_generation", "market_research"],
        )
        
        # Publish signals
        signal_ids = []
        for result in results:
            if not result:
                continue
            
            signal_id = await self.publisher.signal_created(
                signal_id=f"bd-{job_id}-{len(signal_ids)}",
                signal_type=signal_type.value,
                source=SignalSource.BRIGHTDATA_SCRAPER.value,
                raw_data=result,
                confidence=self._calculate_confidence(result, signal_type),
                provenance=provenance,
            )
            signal_ids.append(signal_id)
        
        logger.info(f"Processed BrightData webhook: {len(signal_ids)} signals from job {job_id}")
        
        return {
            "status": "processed",
            "job_id": job_id,
            "signals_created": len(signal_ids),
            "signal_ids": signal_ids,
        }
    
    def _calculate_confidence(
        self,
        data: Dict[str, Any],
        signal_type: SignalType,
    ) -> float:
        """Calculate confidence score based on data completeness"""
        # Base confidence
        confidence = 0.5
        
        # Boost for key fields present
        key_fields = {
            SignalType.JOB_POSTING: ["title", "company", "description"],
            SignalType.FUNDING_ANNOUNCEMENT: ["company", "amount", "date"],
            SignalType.PRODUCT_LAUNCH: ["product", "company", "launch_date"],
            SignalType.VENDOR_SEARCH: ["query", "intent", "contact"],
        }
        
        fields = key_fields.get(signal_type, [])
        present = sum(1 for f in fields if data.get(f))
        
        if fields:
            confidence += 0.3 * (present / len(fields))
        
        # Boost for recency
        if data.get("date") or data.get("published_at"):
            confidence += 0.1
        
        # Boost for contact info
        if data.get("email") or data.get("linkedin"):
            confidence += 0.1
        
        return min(confidence, 1.0)


# ============== Pre-configured Scraper Jobs ==============

class SignalScraperConfigs:
    """Pre-configured scraper configurations for different signal types"""
    
    @staticmethod
    def job_posting_scraper(
        keywords: List[str],
        locations: List[str] = None,
    ) -> Dict[str, Any]:
        """Config for scraping job postings"""
        return {
            "type": "job_postings",
            "keywords": keywords,
            "locations": locations or ["United States", "Europe"],
            "job_types": ["full-time"],
            "posted_within_days": 7,
            "extraction": {
                "title": "css:.job-title",
                "company": "css:.company-name",
                "location": "css:.location",
                "description": "css:.description",
                "posted_date": "css:.date",
                "apply_url": "css:a.apply-button@href",
            }
        }
    
    @staticmethod
    def shopify_store_scraper() -> Dict[str, Any]:
        """Config for finding new Shopify stores"""
        return {
            "type": "shopify_detection",
            "indicators": [
                "cdn.shopify.com",
                "myshopify.com",
                "Shopify.theme",
            ],
            "extraction": {
                "store_name": "css:title",
                "domain": "url",
                "theme": "regex:Shopify\\.theme\\s*=\\s*{[^}]+name:\\s*['\"]([^'\"]+)",
                "products_count": "css:.collection-count",
            }
        }
    
    @staticmethod
    def funding_news_scraper(
        industries: List[str],
    ) -> Dict[str, Any]:
        """Config for scraping funding announcements"""
        return {
            "type": "news_scraper",
            "sources": [
                "techcrunch.com",
                "crunchbase.com/news",
                "venturebeat.com",
            ],
            "keywords": [
                "raises", "funding", "series a", "series b",
                "seed round", "investment",
            ] + industries,
            "extraction": {
                "headline": "css:h1",
                "company": "ner:ORG",
                "amount": "regex:\\$([\\d.]+)\\s*(million|billion|M|B)",
                "investors": "ner:ORG",
                "date": "css:time@datetime",
            }
        }
    
    @staticmethod
    def vendor_search_scraper() -> Dict[str, Any]:
        """Config for finding 'looking for vendor' posts"""
        return {
            "type": "serp_monitor",
            "queries": [
                '"looking for" ecommerce agency',
                '"need help with" shopify',
                '"recommendations for" marketing automation',
                '"searching for" UGC creators',
                'site:reddit.com "recommend" ecommerce platform',
                'site:linkedin.com "hiring" growth marketing',
            ],
            "extraction": {
                "title": "css:.result-title",
                "snippet": "css:.result-snippet",
                "url": "css:a@href",
                "source": "domain",
            }
        }
