"""
Signal Parsers - Extract structured data from raw signals
"""
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional, Type
import re

from shared.schemas.entities import SignalType, Company, Person, Signal
from shared.utils.logging import get_logger

logger = get_logger(__name__)


class SignalParser(ABC):
    """Base class for signal parsers"""
    
    @property
    @abstractmethod
    def signal_types(self) -> List[SignalType]:
        """Signal types this parser handles"""
        pass
    
    @abstractmethod
    def parse(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parse raw signal data into structured format
        
        Returns dict with:
        - signal: Parsed signal data
        - person: Optional person data
        - company: Optional company data
        """
        pass
    
    def extract_email(self, data: Dict[str, Any]) -> Optional[str]:
        """Extract email from various fields"""
        for field in ["email", "contact_email", "work_email", "user_email"]:
            if email := data.get(field):
                return email.lower().strip()
        
        # Try to extract from text
        text = str(data)
        match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', text)
        if match:
            return match.group(0).lower()
        
        return None
    
    def extract_domain(self, data: Dict[str, Any]) -> Optional[str]:
        """Extract domain from URL or email"""
        # From URL
        for field in ["url", "website", "company_url", "domain"]:
            if url := data.get(field):
                match = re.search(r'(?:https?://)?(?:www\.)?([^/]+)', url)
                if match:
                    return match.group(1).lower()
        
        # From email
        if email := self.extract_email(data):
            domain = email.split("@")[1]
            # Skip common email providers
            if domain not in ["gmail.com", "yahoo.com", "hotmail.com", "outlook.com"]:
                return domain
        
        return None


class JobPostingParser(SignalParser):
    """Parser for job posting signals"""
    
    @property
    def signal_types(self) -> List[SignalType]:
        return [SignalType.JOB_POSTING]
    
    def parse(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Parse job posting data"""
        # Extract company info
        company_name = raw_data.get("company") or raw_data.get("company_name")
        domain = self.extract_domain(raw_data)
        
        company = None
        if company_name:
            company = {
                "name": company_name,
                "domain": domain,
                "website": raw_data.get("company_url"),
                "linkedin_url": raw_data.get("company_linkedin"),
            }
        
        # Analyze job title for intent signals
        title = raw_data.get("title", "").lower()
        description = raw_data.get("description", "").lower()
        
        # Determine urgency and fit
        urgency_keywords = ["immediately", "urgent", "asap", "growing fast", "scaling"]
        urgency = any(kw in description for kw in urgency_keywords)
        
        # Determine relevant offers based on role
        relevant_offers = []
        if any(kw in title for kw in ["ecommerce", "e-commerce", "shopify", "magento"]):
            relevant_offers.append("b2b_luxury_ecom")
        if any(kw in title for kw in ["growth", "performance", "marketing"]):
            relevant_offers.extend(["b2b_luxury_ecom", "ugc_robot"])
        if any(kw in title for kw in ["content", "creative", "ugc"]):
            relevant_offers.extend(["ai_fashion_artists", "ugc_robot"])
        if any(kw in title for kw in ["automation", "operations", "systems"]):
            relevant_offers.append("custom_automation")
        
        return {
            "signal": {
                "title": raw_data.get("title"),
                "description": raw_data.get("description"),
                "location": raw_data.get("location"),
                "posted_date": raw_data.get("posted_date"),
                "apply_url": raw_data.get("apply_url"),
                "seniority": self._extract_seniority(title),
                "department": self._extract_department(title),
                "urgency": urgency,
                "relevant_offers": relevant_offers,
            },
            "company": company,
            "person": None,
        }
    
    def _extract_seniority(self, title: str) -> str:
        """Extract seniority level from job title"""
        title_lower = title.lower()
        if any(kw in title_lower for kw in ["chief", "ceo", "cto", "cmo", "cfo", "c-level"]):
            return "c_level"
        if any(kw in title_lower for kw in ["vp", "vice president"]):
            return "vp"
        if "director" in title_lower:
            return "director"
        if any(kw in title_lower for kw in ["head of", "lead"]):
            return "head"
        if any(kw in title_lower for kw in ["manager", "mgr"]):
            return "manager"
        if "senior" in title_lower:
            return "senior"
        return "individual_contributor"
    
    def _extract_department(self, title: str) -> str:
        """Extract department from job title"""
        title_lower = title.lower()
        if any(kw in title_lower for kw in ["marketing", "growth", "demand gen"]):
            return "marketing"
        if any(kw in title_lower for kw in ["sales", "business development", "account"]):
            return "sales"
        if any(kw in title_lower for kw in ["engineer", "developer", "tech"]):
            return "engineering"
        if any(kw in title_lower for kw in ["product", "pm"]):
            return "product"
        if any(kw in title_lower for kw in ["design", "creative", "ux"]):
            return "design"
        if any(kw in title_lower for kw in ["operations", "ops"]):
            return "operations"
        return "other"


class FundingParser(SignalParser):
    """Parser for funding announcement signals"""
    
    @property
    def signal_types(self) -> List[SignalType]:
        return [SignalType.FUNDING_ANNOUNCEMENT]
    
    def parse(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Parse funding announcement data"""
        # Extract funding amount
        amount_str = raw_data.get("amount", "")
        amount = self._parse_amount(amount_str)
        
        # Determine funding stage
        stage = raw_data.get("stage") or self._infer_stage(amount, raw_data)
        
        company = {
            "name": raw_data.get("company"),
            "domain": self.extract_domain(raw_data),
            "funding_total": amount,
            "funding_stage": stage,
            "industry": raw_data.get("industry"),
        }
        
        return {
            "signal": {
                "headline": raw_data.get("headline"),
                "amount": amount,
                "stage": stage,
                "investors": raw_data.get("investors", []),
                "date": raw_data.get("date"),
                "source_url": raw_data.get("url"),
            },
            "company": company,
            "person": None,
        }
    
    def _parse_amount(self, amount_str: str) -> Optional[float]:
        """Parse funding amount from string"""
        if not amount_str:
            return None
        
        # Remove currency symbols and commas
        clean = re.sub(r'[$,]', '', str(amount_str))
        
        # Handle millions/billions
        match = re.search(r'([\d.]+)\s*(million|billion|M|B)?', clean, re.I)
        if match:
            value = float(match.group(1))
            multiplier = match.group(2)
            
            if multiplier:
                if multiplier.lower() in ["million", "m"]:
                    value *= 1_000_000
                elif multiplier.lower() in ["billion", "b"]:
                    value *= 1_000_000_000
            
            return value
        
        return None
    
    def _infer_stage(self, amount: Optional[float], data: Dict) -> str:
        """Infer funding stage from amount and context"""
        text = str(data).lower()
        
        if "seed" in text:
            return "seed"
        if "series a" in text:
            return "series_a"
        if "series b" in text:
            return "series_b"
        if "series c" in text:
            return "series_c"
        
        # Infer from amount
        if amount:
            if amount < 2_000_000:
                return "seed"
            elif amount < 15_000_000:
                return "series_a"
            elif amount < 50_000_000:
                return "series_b"
            else:
                return "series_c_plus"
        
        return "unknown"


class VendorSearchParser(SignalParser):
    """Parser for 'looking for vendor' signals"""
    
    @property
    def signal_types(self) -> List[SignalType]:
        return [SignalType.VENDOR_SEARCH]
    
    def parse(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Parse vendor search data"""
        text = raw_data.get("snippet", "") + " " + raw_data.get("title", "")
        text_lower = text.lower()
        
        # Determine what they're looking for
        needs = []
        if any(kw in text_lower for kw in ["ecommerce", "e-commerce", "shopify", "online store"]):
            needs.append("ecommerce")
        if any(kw in text_lower for kw in ["marketing", "growth", "ads", "advertising"]):
            needs.append("marketing")
        if any(kw in text_lower for kw in ["content", "ugc", "creator", "video"]):
            needs.append("content")
        if any(kw in text_lower for kw in ["automation", "workflow", "integration"]):
            needs.append("automation")
        if any(kw in text_lower for kw in ["design", "creative", "branding"]):
            needs.append("design")
        
        # Extract urgency
        urgency = any(kw in text_lower for kw in [
            "asap", "urgent", "immediately", "this week", "deadline"
        ])
        
        # Map to relevant offers
        offer_map = {
            "ecommerce": ["b2b_luxury_ecom", "custom_automation"],
            "marketing": ["b2b_luxury_ecom", "ugc_robot"],
            "content": ["ai_fashion_artists", "ugc_robot"],
            "automation": ["custom_automation"],
            "design": ["ai_fashion_artists"],
        }
        
        relevant_offers = []
        for need in needs:
            relevant_offers.extend(offer_map.get(need, []))
        relevant_offers = list(set(relevant_offers))
        
        return {
            "signal": {
                "title": raw_data.get("title"),
                "snippet": raw_data.get("snippet"),
                "source_url": raw_data.get("url"),
                "source_platform": self._detect_platform(raw_data.get("url", "")),
                "needs": needs,
                "urgency": urgency,
                "relevant_offers": relevant_offers,
            },
            "company": None,
            "person": None,
        }
    
    def _detect_platform(self, url: str) -> str:
        """Detect source platform from URL"""
        url_lower = url.lower()
        if "linkedin" in url_lower:
            return "linkedin"
        if "reddit" in url_lower:
            return "reddit"
        if "twitter" in url_lower or "x.com" in url_lower:
            return "twitter"
        if "upwork" in url_lower:
            return "upwork"
        if "clutch" in url_lower:
            return "clutch"
        return "other"


class WebsiteVisitParser(SignalParser):
    """Parser for website visit signals"""
    
    @property
    def signal_types(self) -> List[SignalType]:
        return [
            SignalType.WEBSITE_VISIT,
            SignalType.PRICING_VIEW,
            SignalType.DEMO_REQUEST,
            SignalType.CONTENT_DOWNLOAD,
        ]
    
    def parse(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Parse website visit data"""
        email = self.extract_email(raw_data)
        domain = self.extract_domain(raw_data)
        
        person = None
        if email:
            person = {
                "email": email,
                "first_name": raw_data.get("first_name"),
                "last_name": raw_data.get("last_name"),
            }
        
        company = None
        if domain or raw_data.get("company"):
            company = {
                "name": raw_data.get("company"),
                "domain": domain,
            }
        
        # Determine intent level
        event = raw_data.get("event", "page_view")
        intent_level = {
            "page_view": "low",
            "pricing_view": "high",
            "demo_request": "very_high",
            "content_download": "medium",
        }.get(event, "low")
        
        return {
            "signal": {
                "event": event,
                "page_url": raw_data.get("page_url"),
                "referrer": raw_data.get("referrer"),
                "session_id": raw_data.get("session_id"),
                "utm_source": raw_data.get("utm_source"),
                "utm_campaign": raw_data.get("utm_campaign"),
                "intent_level": intent_level,
            },
            "person": person,
            "company": company,
        }


class SignalParserRegistry:
    """Registry of signal parsers"""
    
    def __init__(self):
        self._parsers: Dict[SignalType, SignalParser] = {}
        self._register_default_parsers()
    
    def _register_default_parsers(self):
        """Register default parsers"""
        parsers = [
            JobPostingParser(),
            FundingParser(),
            VendorSearchParser(),
            WebsiteVisitParser(),
        ]
        
        for parser in parsers:
            for signal_type in parser.signal_types:
                self._parsers[signal_type] = parser
    
    def register(self, parser: SignalParser):
        """Register a custom parser"""
        for signal_type in parser.signal_types:
            self._parsers[signal_type] = parser
    
    def get_parser(self, signal_type: SignalType) -> Optional[SignalParser]:
        """Get parser for signal type"""
        return self._parsers.get(signal_type)
    
    def parse(
        self,
        signal_type: SignalType,
        raw_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Parse raw data using appropriate parser"""
        parser = self.get_parser(signal_type)
        
        if not parser:
            logger.warning(f"No parser for signal type: {signal_type}")
            return {
                "signal": raw_data,
                "person": None,
                "company": None,
            }
        
        return parser.parse(raw_data)
