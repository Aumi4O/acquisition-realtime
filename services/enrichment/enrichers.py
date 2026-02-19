"""
Data Enrichment Providers
BrightData-based enrichment (no Apollo/Clearbit needed)
"""
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional
import httpx
import re

from shared.schemas.entities import Company, Person
from shared.utils.logging import get_logger

logger = get_logger(__name__)


class Enricher(ABC):
    """Base class for data enrichers"""
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Enricher name"""
        pass
    
    @abstractmethod
    async def enrich_person(self, email: str) -> Optional[Dict[str, Any]]:
        """Enrich person data by email"""
        pass
    
    @abstractmethod
    async def enrich_company(self, domain: str) -> Optional[Dict[str, Any]]:
        """Enrich company data by domain"""
        pass


class BrightDataEnricher(Enricher):
    """
    BrightData-based enrichment
    
    Uses:
    - Web Scraper API for company websites
    - SERP API for company info from Google
    - LinkedIn Company Dataset (if available)
    """
    
    def __init__(self, api_key: str, zone: str = ""):
        self.api_key = api_key
        self.zone = zone
        self.base_url = "https://api.brightdata.com"
        self.client = httpx.AsyncClient(
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            timeout=60.0,
        )
    
    @property
    def name(self) -> str:
        return "brightdata"
    
    async def close(self):
        await self.client.aclose()
    
    async def enrich_person(self, email: str) -> Optional[Dict[str, Any]]:
        """
        Enrich person by email using BrightData
        
        Strategy:
        1. Extract domain from email
        2. Search LinkedIn via SERP for person
        3. Scrape LinkedIn profile if found
        """
        if not email or "@" not in email:
            return None
        
        domain = email.split("@")[1]
        name_part = email.split("@")[0]
        
        # Skip common email providers
        if domain in ["gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "icloud.com"]:
            return {
                "email": email,
                "enrichment_source": "brightdata",
                "enriched_at": datetime.utcnow().isoformat(),
            }
        
        # Try to find person on LinkedIn via SERP
        try:
            # Clean up name from email (john.doe -> John Doe)
            name_guess = name_part.replace(".", " ").replace("_", " ").replace("-", " ")
            name_guess = " ".join(word.capitalize() for word in name_guess.split())
            
            # Search LinkedIn for this person at this company
            search_query = f'site:linkedin.com/in "{name_guess}" "{domain}"'
            
            serp_result = await self._serp_search(search_query, num_results=3)
            
            linkedin_url = None
            for result in serp_result:
                url = result.get("url", "")
                if "linkedin.com/in/" in url:
                    linkedin_url = url
                    break
            
            # Extract info from SERP snippet
            person_data = {
                "email": email,
                "company_domain": domain,
                "enrichment_source": "brightdata",
                "enriched_at": datetime.utcnow().isoformat(),
            }
            
            if name_guess and len(name_guess) > 2:
                parts = name_guess.split()
                if len(parts) >= 2:
                    person_data["first_name"] = parts[0]
                    person_data["last_name"] = parts[-1]
                    person_data["full_name"] = name_guess
            
            if linkedin_url:
                person_data["linkedin_url"] = linkedin_url
                
                # Try to extract title from SERP snippet
                for result in serp_result:
                    snippet = result.get("snippet", "")
                    if linkedin_url in result.get("url", ""):
                        # LinkedIn snippets often have format: "Name - Title at Company"
                        title = self._extract_title_from_snippet(snippet)
                        if title:
                            person_data["title"] = title
                            person_data["seniority"] = self._infer_seniority(title)
                        break
            
            return person_data
            
        except Exception as e:
            logger.error(f"BrightData person enrichment error: {e}")
            return {
                "email": email,
                "company_domain": domain,
                "enrichment_source": "brightdata",
                "enriched_at": datetime.utcnow().isoformat(),
            }
    
    async def enrich_company(self, domain: str) -> Optional[Dict[str, Any]]:
        """
        Enrich company by domain using BrightData
        
        Strategy:
        1. SERP search for company info
        2. Scrape company website for details
        3. Check for tech stack indicators
        """
        if not domain:
            return None
        
        # Clean domain
        domain = domain.lower().strip()
        if domain.startswith("www."):
            domain = domain[4:]
        
        try:
            company_data = {
                "domain": domain,
                "website": f"https://{domain}",
                "enrichment_source": "brightdata",
                "enriched_at": datetime.utcnow().isoformat(),
            }
            
            # 1. SERP search for company info
            serp_results = await self._serp_search(f'"{domain}" company', num_results=5)
            
            # Extract company name from results
            for result in serp_results:
                title = result.get("title", "")
                url = result.get("url", "")
                
                # If result is from the company's own domain
                if domain in url:
                    # Extract company name from title (usually "Company Name - Tagline")
                    if " - " in title:
                        company_data["name"] = title.split(" - ")[0].strip()
                    elif " | " in title:
                        company_data["name"] = title.split(" | ")[0].strip()
                    else:
                        company_data["name"] = title.strip()
                    break
            
            # 2. Search for LinkedIn company page
            linkedin_results = await self._serp_search(
                f'site:linkedin.com/company "{domain}"', 
                num_results=3
            )
            
            for result in linkedin_results:
                url = result.get("url", "")
                if "linkedin.com/company/" in url:
                    company_data["linkedin_url"] = url
                    
                    # Extract info from snippet
                    snippet = result.get("snippet", "")
                    
                    # Try to extract employee count
                    employee_match = re.search(r'(\d+[,\d]*)\s*(?:employees|followers)', snippet, re.I)
                    if employee_match:
                        count_str = employee_match.group(1).replace(",", "")
                        try:
                            company_data["employee_count"] = int(count_str)
                            company_data["company_size"] = self._map_employee_count(int(count_str))
                        except:
                            pass
                    
                    # Try to extract industry
                    industry = self._extract_industry_from_snippet(snippet)
                    if industry:
                        company_data["industry"] = industry
                    
                    break
            
            # 3. Detect tech stack from website
            tech_stack = await self._detect_tech_stack(domain)
            if tech_stack:
                company_data["platforms"] = tech_stack.get("platforms", [])
                company_data["technologies"] = tech_stack.get("technologies", [])
            
            # 4. Search for funding info
            funding_results = await self._serp_search(
                f'"{domain}" OR "{company_data.get("name", domain)}" funding raised series',
                num_results=3
            )
            
            for result in funding_results:
                snippet = result.get("snippet", "")
                funding = self._extract_funding_from_snippet(snippet)
                if funding:
                    company_data["funding_total"] = funding.get("amount")
                    company_data["funding_stage"] = funding.get("stage")
                    break
            
            return company_data
            
        except Exception as e:
            logger.error(f"BrightData company enrichment error: {e}")
            return {
                "domain": domain,
                "website": f"https://{domain}",
                "enrichment_source": "brightdata",
                "enriched_at": datetime.utcnow().isoformat(),
            }
    
    async def _serp_search(
        self, 
        query: str, 
        num_results: int = 10,
        search_engine: str = "google"
    ) -> List[Dict[str, Any]]:
        """Execute SERP search via BrightData"""
        try:
            # BrightData SERP API endpoint
            response = await self.client.post(
                f"{self.base_url}/serp/v1/search",
                json={
                    "query": query,
                    "search_engine": search_engine,
                    "num_results": num_results,
                    "country": "us",
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                return data.get("organic_results", data.get("results", []))
            else:
                logger.warning(f"SERP search failed: {response.status_code}")
                return []
                
        except Exception as e:
            logger.error(f"SERP search error: {e}")
            return []
    
    async def _detect_tech_stack(self, domain: str) -> Dict[str, List[str]]:
        """Detect technology stack from website"""
        platforms = []
        technologies = []
        
        try:
            # Simple check - scrape homepage and look for indicators
            response = await self.client.get(
                f"https://{domain}",
                follow_redirects=True,
                timeout=10.0,
            )
            
            if response.status_code == 200:
                html = response.text.lower()
                
                # Detect e-commerce platforms
                if "cdn.shopify.com" in html or "myshopify.com" in html:
                    platforms.append("Shopify")
                if "shopify plus" in html:
                    platforms.append("Shopify Plus")
                if "magento" in html or "mage" in html:
                    platforms.append("Magento")
                if "bigcommerce" in html:
                    platforms.append("BigCommerce")
                if "woocommerce" in html or "wp-content" in html:
                    platforms.append("WooCommerce")
                if "salesforce" in html:
                    platforms.append("Salesforce Commerce")
                
                # Detect marketing tools
                if "klaviyo" in html:
                    technologies.append("Klaviyo")
                if "mailchimp" in html:
                    technologies.append("Mailchimp")
                if "hubspot" in html:
                    technologies.append("HubSpot")
                if "intercom" in html:
                    technologies.append("Intercom")
                if "zendesk" in html:
                    technologies.append("Zendesk")
                if "google-analytics" in html or "gtag" in html:
                    technologies.append("Google Analytics")
                if "facebook pixel" in html or "fbq(" in html:
                    technologies.append("Facebook Pixel")
                if "hotjar" in html:
                    technologies.append("Hotjar")
                if "segment" in html:
                    technologies.append("Segment")
                    
        except Exception as e:
            logger.debug(f"Tech stack detection error for {domain}: {e}")
        
        return {
            "platforms": platforms,
            "technologies": technologies,
        }
    
    def _extract_title_from_snippet(self, snippet: str) -> Optional[str]:
        """Extract job title from LinkedIn snippet"""
        # Common patterns: "Name - Title at Company" or "Title at Company"
        patterns = [
            r'-\s*([^-|]+?)\s*(?:at|@)\s*',  # "- Title at Company"
            r'·\s*([^·]+?)\s*(?:at|@)\s*',   # "· Title at Company"
            r'\|\s*([^|]+?)\s*(?:at|@)\s*',  # "| Title at Company"
        ]
        
        for pattern in patterns:
            match = re.search(pattern, snippet, re.I)
            if match:
                title = match.group(1).strip()
                if len(title) > 3 and len(title) < 100:
                    return title
        
        return None
    
    def _infer_seniority(self, title: str) -> str:
        """Infer seniority level from job title"""
        title_lower = title.lower()
        
        if any(kw in title_lower for kw in ["chief", "ceo", "cto", "cmo", "cfo", "coo", "c-level"]):
            return "c_level"
        if any(kw in title_lower for kw in ["vp", "vice president"]):
            return "vp"
        if "director" in title_lower:
            return "director"
        if any(kw in title_lower for kw in ["head of", "head"]):
            return "head"
        if any(kw in title_lower for kw in ["manager", "mgr"]):
            return "manager"
        if "senior" in title_lower or "sr." in title_lower:
            return "senior"
        if "lead" in title_lower:
            return "lead"
        
        return "individual_contributor"
    
    def _map_employee_count(self, count: int) -> str:
        """Map employee count to size category"""
        if count <= 10:
            return "1-10"
        if count <= 50:
            return "11-50"
        if count <= 200:
            return "51-200"
        if count <= 500:
            return "201-500"
        if count <= 1000:
            return "501-1000"
        return "1000+"
    
    def _extract_industry_from_snippet(self, snippet: str) -> Optional[str]:
        """Extract industry from LinkedIn snippet"""
        industries = [
            "fashion", "luxury", "retail", "e-commerce", "ecommerce",
            "beauty", "cosmetics", "jewelry", "apparel", "clothing",
            "technology", "software", "saas", "fintech", "healthcare",
            "food", "beverage", "hospitality", "travel", "real estate",
            "marketing", "advertising", "media", "entertainment",
            "manufacturing", "automotive", "logistics", "consulting"
        ]
        
        snippet_lower = snippet.lower()
        for industry in industries:
            if industry in snippet_lower:
                return industry.title()
        
        return None
    
    def _extract_funding_from_snippet(self, snippet: str) -> Optional[Dict[str, Any]]:
        """Extract funding info from snippet"""
        # Look for funding amounts
        amount_match = re.search(
            r'\$(\d+(?:\.\d+)?)\s*(million|billion|m|b|k)',
            snippet,
            re.I
        )
        
        if amount_match:
            value = float(amount_match.group(1))
            multiplier = amount_match.group(2).lower()
            
            if multiplier in ["million", "m"]:
                value *= 1_000_000
            elif multiplier in ["billion", "b"]:
                value *= 1_000_000_000
            elif multiplier == "k":
                value *= 1_000
            
            # Detect stage
            stage = "unknown"
            snippet_lower = snippet.lower()
            if "seed" in snippet_lower:
                stage = "seed"
            elif "series a" in snippet_lower:
                stage = "series_a"
            elif "series b" in snippet_lower:
                stage = "series_b"
            elif "series c" in snippet_lower:
                stage = "series_c"
            elif "series d" in snippet_lower or "series e" in snippet_lower:
                stage = "series_d_plus"
            
            return {"amount": value, "stage": stage}
        
        return None


class SerpApiEnricher(Enricher):
    """
    Alternative: Use SerpApi.com directly (if you have a SerpApi key)
    More reliable than BrightData SERP for some use cases
    """
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://serpapi.com/search"
        self.client = httpx.AsyncClient(timeout=30.0)
    
    @property
    def name(self) -> str:
        return "serpapi"
    
    async def close(self):
        await self.client.aclose()
    
    async def enrich_person(self, email: str) -> Optional[Dict[str, Any]]:
        """Enrich person using SerpApi"""
        if not email or "@" not in email:
            return None
        
        domain = email.split("@")[1]
        name_part = email.split("@")[0]
        
        if domain in ["gmail.com", "yahoo.com", "hotmail.com", "outlook.com"]:
            return {"email": email, "enrichment_source": "serpapi"}
        
        try:
            name_guess = name_part.replace(".", " ").replace("_", " ").title()
            
            response = await self.client.get(
                self.base_url,
                params={
                    "api_key": self.api_key,
                    "engine": "google",
                    "q": f'site:linkedin.com/in "{name_guess}" "{domain}"',
                    "num": 3,
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                organic = data.get("organic_results", [])
                
                person_data = {
                    "email": email,
                    "company_domain": domain,
                    "enrichment_source": "serpapi",
                    "enriched_at": datetime.utcnow().isoformat(),
                }
                
                for result in organic:
                    link = result.get("link", "")
                    if "linkedin.com/in/" in link:
                        person_data["linkedin_url"] = link
                        
                        # Extract from title/snippet
                        title = result.get("title", "")
                        if " - " in title:
                            parts = title.split(" - ")
                            if len(parts) >= 2:
                                person_data["full_name"] = parts[0].strip()
                                person_data["title"] = parts[1].strip()
                        break
                
                return person_data
            
        except Exception as e:
            logger.error(f"SerpApi person enrichment error: {e}")
        
        return {"email": email, "enrichment_source": "serpapi"}
    
    async def enrich_company(self, domain: str) -> Optional[Dict[str, Any]]:
        """Enrich company using SerpApi"""
        if not domain:
            return None
        
        try:
            response = await self.client.get(
                self.base_url,
                params={
                    "api_key": self.api_key,
                    "engine": "google",
                    "q": f'site:linkedin.com/company "{domain}"',
                    "num": 3,
                }
            )
            
            company_data = {
                "domain": domain,
                "website": f"https://{domain}",
                "enrichment_source": "serpapi",
                "enriched_at": datetime.utcnow().isoformat(),
            }
            
            if response.status_code == 200:
                data = response.json()
                organic = data.get("organic_results", [])
                
                for result in organic:
                    link = result.get("link", "")
                    if "linkedin.com/company/" in link:
                        company_data["linkedin_url"] = link
                        
                        title = result.get("title", "")
                        if " | " in title:
                            company_data["name"] = title.split(" | ")[0].strip()
                        elif " - " in title:
                            company_data["name"] = title.split(" - ")[0].strip()
                        break
            
            return company_data
            
        except Exception as e:
            logger.error(f"SerpApi company enrichment error: {e}")
        
        return {"domain": domain, "enrichment_source": "serpapi"}


class MockEnricher(Enricher):
    """Mock enricher for testing/development"""
    
    @property
    def name(self) -> str:
        return "mock"
    
    async def enrich_person(self, email: str) -> Optional[Dict[str, Any]]:
        """Return mock person data"""
        domain = email.split("@")[1] if "@" in email else None
        name_part = email.split("@")[0] if "@" in email else "unknown"
        
        name_guess = name_part.replace(".", " ").replace("_", " ").title()
        parts = name_guess.split()
        
        return {
            "email": email,
            "first_name": parts[0] if parts else "John",
            "last_name": parts[-1] if len(parts) > 1 else "Doe",
            "full_name": name_guess or "John Doe",
            "title": "Head of Growth",
            "seniority": "director",
            "department": "marketing",
            "linkedin_url": f"https://linkedin.com/in/{name_part.replace('.', '-')}",
            "company_domain": domain,
            "enrichment_source": "mock",
            "enriched_at": datetime.utcnow().isoformat(),
        }
    
    async def enrich_company(self, domain: str) -> Optional[Dict[str, Any]]:
        """Return mock company data"""
        name = domain.split(".")[0].replace("-", " ").title() if domain else "Unknown"
        
        return {
            "name": name,
            "domain": domain,
            "website": f"https://{domain}",
            "industry": "Retail",
            "sub_industry": "E-commerce",
            "employee_count": 150,
            "company_size": "51-200",
            "annual_revenue": 10000000,
            "country": "United States",
            "city": "New York",
            "platforms": ["Shopify"],
            "technologies": ["Klaviyo", "Google Analytics"],
            "linkedin_url": f"https://linkedin.com/company/{domain.split('.')[0]}",
            "enrichment_source": "mock",
            "enriched_at": datetime.utcnow().isoformat(),
        }


class EnricherRegistry:
    """Registry and orchestrator for enrichment providers"""
    
    def __init__(self):
        self._enrichers: List[Enricher] = []
    
    def register(self, enricher: Enricher):
        """Register an enricher"""
        self._enrichers.append(enricher)
        logger.info(f"Registered enricher: {enricher.name}")
    
    async def enrich_person(self, email: str) -> Dict[str, Any]:
        """
        Enrich person using all available enrichers
        Merges results, preferring non-null values
        """
        result = {}
        
        for enricher in self._enrichers:
            try:
                data = await enricher.enrich_person(email)
                if data:
                    # Merge, preferring new non-null values
                    for key, value in data.items():
                        if value is not None and (key not in result or result[key] is None):
                            result[key] = value
                    
                    # Track sources
                    if "enrichment_sources" not in result:
                        result["enrichment_sources"] = []
                    result["enrichment_sources"].append(enricher.name)
                    
            except Exception as e:
                logger.error(f"Enricher {enricher.name} failed for person {email}: {e}")
        
        return result
    
    async def enrich_company(self, domain: str) -> Dict[str, Any]:
        """
        Enrich company using all available enrichers
        Merges results, preferring non-null values
        """
        result = {}
        
        for enricher in self._enrichers:
            try:
                data = await enricher.enrich_company(domain)
                if data:
                    for key, value in data.items():
                        if value is not None and (key not in result or result[key] is None):
                            result[key] = value
                    
                    if "enrichment_sources" not in result:
                        result["enrichment_sources"] = []
                    result["enrichment_sources"].append(enricher.name)
                    
            except Exception as e:
                logger.error(f"Enricher {enricher.name} failed for company {domain}: {e}")
        
        return result
    
    async def close(self):
        """Close all enricher connections"""
        for enricher in self._enrichers:
            if hasattr(enricher, "close"):
                await enricher.close()
