"""
Scoring Rules - ICP matching and signal scoring
"""
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Set
from enum import Enum

from shared.schemas.entities import (
    OfferType, SignalType, QualificationTier,
    Lead, Company, Person, Signal
)
from shared.utils.logging import get_logger

logger = get_logger(__name__)


# ============== ICP Definitions ==============

@dataclass
class ICPProfile:
    """Ideal Customer Profile definition"""
    offer_type: OfferType
    
    # Industry targeting
    target_industries: Set[str]
    excluded_industries: Set[str]
    
    # Company size
    min_employees: int
    max_employees: int
    preferred_sizes: Set[str]
    
    # Revenue
    min_revenue: Optional[float]
    max_revenue: Optional[float]
    
    # Geography
    target_countries: Set[str]
    excluded_countries: Set[str]
    
    # Tech stack
    required_platforms: Set[str]
    preferred_platforms: Set[str]
    
    # Role targeting
    target_titles: Set[str]
    target_seniorities: Set[str]
    target_departments: Set[str]
    
    # Signal preferences
    high_value_signals: Set[SignalType]
    
    # Scoring weights
    industry_weight: float = 0.2
    size_weight: float = 0.15
    role_weight: float = 0.25
    platform_weight: float = 0.2
    geo_weight: float = 0.1
    signal_weight: float = 0.1


# Pre-defined ICP profiles for each offer
ICP_PROFILES = {
    OfferType.B2B_LUXURY_ECOM: ICPProfile(
        offer_type=OfferType.B2B_LUXURY_ECOM,
        target_industries={
            "fashion", "luxury", "apparel", "jewelry", "watches",
            "beauty", "cosmetics", "retail", "e-commerce"
        },
        excluded_industries={"gambling", "adult", "weapons"},
        min_employees=10,
        max_employees=500,
        preferred_sizes={"11-50", "51-200", "201-500"},
        min_revenue=1_000_000,
        max_revenue=100_000_000,
        target_countries={"united states", "uk", "germany", "france", "italy", "canada"},
        excluded_countries=set(),
        required_platforms=set(),
        preferred_platforms={"shopify", "shopify plus", "magento", "bigcommerce"},
        target_titles={
            "head of ecommerce", "ecommerce manager", "ecommerce director",
            "head of growth", "growth manager", "cmo", "vp marketing",
            "digital marketing manager", "head of digital"
        },
        target_seniorities={"c_level", "vp", "director", "head", "manager"},
        target_departments={"marketing", "ecommerce", "digital", "growth"},
        high_value_signals={
            SignalType.JOB_POSTING, SignalType.PLATFORM_MIGRATION,
            SignalType.FUNDING_ANNOUNCEMENT, SignalType.VENDOR_SEARCH
        },
        industry_weight=0.25,
        role_weight=0.25,
        platform_weight=0.2,
    ),
    
    OfferType.AI_FASHION_ARTISTS: ICPProfile(
        offer_type=OfferType.AI_FASHION_ARTISTS,
        target_industries={
            "fashion", "apparel", "retail", "e-commerce", "advertising",
            "marketing agency", "creative agency"
        },
        excluded_industries=set(),
        min_employees=5,
        max_employees=1000,
        preferred_sizes={"11-50", "51-200"},
        min_revenue=500_000,
        max_revenue=None,
        target_countries={"united states", "uk", "germany", "france", "italy"},
        excluded_countries=set(),
        required_platforms=set(),
        preferred_platforms=set(),
        target_titles={
            "creative director", "art director", "head of creative",
            "marketing manager", "brand manager", "content manager",
            "social media manager"
        },
        target_seniorities={"director", "head", "manager", "senior"},
        target_departments={"creative", "marketing", "content", "brand"},
        high_value_signals={
            SignalType.JOB_POSTING, SignalType.UGC_ENGAGEMENT,
            SignalType.INFLUENCER_COLLAB
        },
    ),
    
    OfferType.UGC_ROBOT: ICPProfile(
        offer_type=OfferType.UGC_ROBOT,
        target_industries={
            "e-commerce", "retail", "fashion", "beauty", "food",
            "consumer goods", "d2c"
        },
        excluded_industries=set(),
        min_employees=5,
        max_employees=500,
        preferred_sizes={"11-50", "51-200"},
        min_revenue=500_000,
        max_revenue=50_000_000,
        target_countries={"united states", "uk", "canada", "australia"},
        excluded_countries=set(),
        required_platforms=set(),
        preferred_platforms={"shopify", "woocommerce"},
        target_titles={
            "marketing manager", "social media manager", "content manager",
            "growth manager", "head of marketing", "brand manager"
        },
        target_seniorities={"manager", "head", "director"},
        target_departments={"marketing", "content", "social", "growth"},
        high_value_signals={
            SignalType.UGC_ENGAGEMENT, SignalType.JOB_POSTING,
            SignalType.COMPETITOR_AD
        },
    ),
    
    OfferType.CUSTOM_AUTOMATION: ICPProfile(
        offer_type=OfferType.CUSTOM_AUTOMATION,
        target_industries={
            "e-commerce", "retail", "saas", "technology", "logistics",
            "manufacturing", "professional services"
        },
        excluded_industries=set(),
        min_employees=20,
        max_employees=500,
        preferred_sizes={"51-200", "201-500"},
        min_revenue=2_000_000,
        max_revenue=100_000_000,
        target_countries={"united states", "uk", "canada", "germany"},
        excluded_countries=set(),
        required_platforms=set(),
        preferred_platforms=set(),
        target_titles={
            "operations manager", "head of operations", "coo",
            "process manager", "systems manager", "it manager"
        },
        target_seniorities={"c_level", "vp", "director", "head", "manager"},
        target_departments={"operations", "it", "systems", "process"},
        high_value_signals={
            SignalType.JOB_POSTING, SignalType.VENDOR_SEARCH
        },
    ),
    
    OfferType.AFFILIATE_CLICKFUNNEL: ICPProfile(
        offer_type=OfferType.AFFILIATE_CLICKFUNNEL,
        target_industries={"all"},  # B2C focused
        excluded_industries={"gambling", "adult"},
        min_employees=1,
        max_employees=10000,
        preferred_sizes={"1-10", "11-50"},
        min_revenue=None,
        max_revenue=None,
        target_countries={"united states", "uk", "canada", "australia"},
        excluded_countries=set(),
        required_platforms=set(),
        preferred_platforms=set(),
        target_titles=set(),  # B2C - no specific titles
        target_seniorities=set(),
        target_departments=set(),
        high_value_signals={
            SignalType.WEBSITE_VISIT, SignalType.CONTENT_DOWNLOAD,
            SignalType.CART_ABANDON
        },
    ),
    
    OfferType.B2C_LUXURY_ECOM: ICPProfile(
        offer_type=OfferType.B2C_LUXURY_ECOM,
        target_industries={"all"},  # B2C consumers
        excluded_industries=set(),
        min_employees=0,
        max_employees=0,  # Not applicable for B2C
        preferred_sizes=set(),
        min_revenue=None,
        max_revenue=None,
        target_countries={"united states", "uk", "germany", "france"},
        excluded_countries=set(),
        required_platforms=set(),
        preferred_platforms=set(),
        target_titles=set(),
        target_seniorities=set(),
        target_departments=set(),
        high_value_signals={
            SignalType.WEBSITE_VISIT, SignalType.PRICING_VIEW,
            SignalType.CART_ABANDON, SignalType.UGC_ENGAGEMENT
        },
    ),
}


class ICPMatcher:
    """Matches leads against ICP profiles"""
    
    def __init__(self, profiles: Dict[OfferType, ICPProfile] = None):
        self.profiles = profiles or ICP_PROFILES
    
    def match(
        self,
        lead: Lead,
        offer_type: OfferType,
    ) -> Dict[str, Any]:
        """
        Calculate ICP match score for lead against offer
        
        Returns:
            Dict with score breakdown and total
        """
        profile = self.profiles.get(offer_type)
        if not profile:
            return {"total": 0, "breakdown": {}}
        
        scores = {}
        
        # Industry match
        if lead.company:
            scores["industry"] = self._score_industry(lead.company, profile)
            scores["size"] = self._score_size(lead.company, profile)
            scores["geo"] = self._score_geo(lead.company, profile)
            scores["platform"] = self._score_platform(lead.company, profile)
        else:
            scores["industry"] = 0
            scores["size"] = 0
            scores["geo"] = 0
            scores["platform"] = 0
        
        # Role match
        if lead.person:
            scores["role"] = self._score_role(lead.person, profile)
        else:
            scores["role"] = 0
        
        # Calculate weighted total
        total = (
            scores["industry"] * profile.industry_weight +
            scores["size"] * profile.size_weight +
            scores["role"] * profile.role_weight +
            scores["platform"] * profile.platform_weight +
            scores["geo"] * profile.geo_weight
        )
        
        return {
            "total": min(total * 100, 100),  # Scale to 0-100
            "breakdown": scores,
            "offer_type": offer_type.value,
        }
    
    def _score_industry(self, company: Company, profile: ICPProfile) -> float:
        """Score industry match"""
        if not company.industry:
            return 0.3  # Unknown gets partial score
        
        industry_lower = company.industry.lower()
        
        # Check exclusions first
        if any(exc in industry_lower for exc in profile.excluded_industries):
            return 0
        
        # Check target industries
        if "all" in profile.target_industries:
            return 0.8
        
        if any(target in industry_lower for target in profile.target_industries):
            return 1.0
        
        # Partial match for related industries
        if company.sub_industry:
            sub_lower = company.sub_industry.lower()
            if any(target in sub_lower for target in profile.target_industries):
                return 0.7
        
        return 0.2
    
    def _score_size(self, company: Company, profile: ICPProfile) -> float:
        """Score company size match"""
        if company.company_size and company.company_size in profile.preferred_sizes:
            return 1.0
        
        if company.employee_count:
            if profile.min_employees <= company.employee_count <= profile.max_employees:
                return 0.8
            # Partial score if close
            if company.employee_count < profile.min_employees * 2:
                return 0.4
            if company.employee_count > profile.max_employees / 2:
                return 0.4
        
        return 0.3  # Unknown
    
    def _score_geo(self, company: Company, profile: ICPProfile) -> float:
        """Score geography match"""
        if not company.country:
            return 0.5  # Unknown
        
        country_lower = company.country.lower()
        
        if country_lower in profile.excluded_countries:
            return 0
        
        if country_lower in profile.target_countries:
            return 1.0
        
        return 0.3
    
    def _score_platform(self, company: Company, profile: ICPProfile) -> float:
        """Score platform/tech stack match"""
        if not company.platforms and not company.technologies:
            return 0.5  # Unknown
        
        all_tech = set(
            t.lower() for t in (company.platforms or []) + (company.technologies or [])
        )
        
        # Check required platforms
        if profile.required_platforms:
            required_lower = {p.lower() for p in profile.required_platforms}
            if not required_lower.intersection(all_tech):
                return 0.2
        
        # Check preferred platforms
        if profile.preferred_platforms:
            preferred_lower = {p.lower() for p in profile.preferred_platforms}
            matches = preferred_lower.intersection(all_tech)
            if matches:
                return 0.8 + (0.2 * len(matches) / len(preferred_lower))
        
        return 0.5
    
    def _score_role(self, person: Person, profile: ICPProfile) -> float:
        """Score role/title match"""
        score = 0.0
        
        # Title match
        if person.title:
            title_lower = person.title.lower()
            if any(target in title_lower for target in profile.target_titles):
                score += 0.4
        
        # Seniority match
        if person.seniority:
            if person.seniority.lower() in profile.target_seniorities:
                score += 0.3
        
        # Department match
        if person.department:
            if person.department.lower() in profile.target_departments:
                score += 0.3
        
        return min(score, 1.0)
    
    def find_best_offer(self, lead: Lead) -> Tuple[OfferType, float]:
        """Find best matching offer for lead"""
        best_offer = None
        best_score = 0
        
        for offer_type in OfferType:
            result = self.match(lead, offer_type)
            if result["total"] > best_score:
                best_score = result["total"]
                best_offer = offer_type
        
        return best_offer, best_score


class SignalScorer:
    """Scores signals for intent and engagement"""
    
    # Signal type weights
    SIGNAL_WEIGHTS = {
        # High intent signals
        SignalType.DEMO_REQUEST: 1.0,
        SignalType.VENDOR_SEARCH: 0.95,
        SignalType.PRICING_VIEW: 0.9,
        SignalType.CHECKOUT_START: 0.85,
        
        # Medium intent signals
        SignalType.CONTENT_DOWNLOAD: 0.7,
        SignalType.JOB_POSTING: 0.65,
        SignalType.FUNDING_ANNOUNCEMENT: 0.6,
        SignalType.PLATFORM_MIGRATION: 0.6,
        
        # Lower intent signals
        SignalType.WEBSITE_VISIT: 0.4,
        SignalType.EMAIL_OPEN: 0.35,
        SignalType.EMAIL_CLICK: 0.5,
        SignalType.LINKEDIN_POST: 0.3,
        
        # Engagement signals
        SignalType.UGC_ENGAGEMENT: 0.5,
        SignalType.EMAIL_REPLY: 0.8,
        SignalType.CALL_COMPLETED: 0.9,
        
        # Other
        SignalType.MARKET_TREND: 0.2,
        SignalType.COMPETITOR_AD: 0.3,
    }
    
    # Source reliability weights
    SOURCE_WEIGHTS = {
        "website": 1.0,
        "clickfunnels": 0.95,
        "shopify": 0.95,
        "brightdata": 0.7,
        "linkedin": 0.6,
        "manual": 0.8,
    }
    
    def score_signal(self, signal: Signal) -> float:
        """Score individual signal"""
        # Base score from signal type
        base_score = self.SIGNAL_WEIGHTS.get(signal.signal_type, 0.3)
        
        # Adjust by confidence
        score = base_score * signal.confidence
        
        # Adjust by recency
        score *= signal.recency_score
        
        return score
    
    def score_signals(self, signals: List[Signal]) -> Dict[str, float]:
        """
        Score collection of signals
        
        Returns:
            Dict with intent_score, engagement_score, signal_count_score
        """
        if not signals:
            return {
                "intent_score": 0,
                "engagement_score": 0,
                "signal_count_score": 0,
                "recency_score": 0,
            }
        
        # Calculate intent score (max of high-intent signals)
        intent_signals = [
            s for s in signals 
            if s.signal_type in {
                SignalType.DEMO_REQUEST, SignalType.VENDOR_SEARCH,
                SignalType.PRICING_VIEW, SignalType.CHECKOUT_START,
                SignalType.CONTENT_DOWNLOAD
            }
        ]
        intent_score = max(
            (self.score_signal(s) for s in intent_signals),
            default=0
        ) * 100
        
        # Calculate engagement score (weighted average)
        engagement_signals = [
            s for s in signals
            if s.signal_type in {
                SignalType.EMAIL_OPEN, SignalType.EMAIL_CLICK,
                SignalType.EMAIL_REPLY, SignalType.WEBSITE_VISIT,
                SignalType.UGC_ENGAGEMENT
            }
        ]
        if engagement_signals:
            engagement_score = (
                sum(self.score_signal(s) for s in engagement_signals) /
                len(engagement_signals)
            ) * 100
        else:
            engagement_score = 0
        
        # Signal count score (diminishing returns)
        count = len(signals)
        signal_count_score = min(count / 10, 1.0) * 100  # Max at 10 signals
        
        # Recency score
        now = datetime.utcnow()
        recent_signals = [
            s for s in signals
            if s.detected_at and (now - s.detected_at) < timedelta(days=7)
        ]
        recency_score = min(len(recent_signals) / 3, 1.0) * 100  # Max at 3 recent
        
        return {
            "intent_score": intent_score,
            "engagement_score": engagement_score,
            "signal_count_score": signal_count_score,
            "recency_score": recency_score,
        }
    
    def calculate_recency_decay(
        self,
        signal_date: datetime,
        half_life_days: int = 14,
    ) -> float:
        """Calculate recency decay factor"""
        if not signal_date:
            return 0.5
        
        age_days = (datetime.utcnow() - signal_date).days
        
        # Exponential decay
        decay = 0.5 ** (age_days / half_life_days)
        
        return max(decay, 0.1)  # Minimum 10%


class ScoringRules:
    """Combined scoring rules engine"""
    
    def __init__(self):
        self.icp_matcher = ICPMatcher()
        self.signal_scorer = SignalScorer()
    
    def calculate_total_score(
        self,
        lead: Lead,
        offer_type: Optional[OfferType] = None,
    ) -> Dict[str, Any]:
        """
        Calculate comprehensive lead score
        
        Returns full scoring breakdown
        """
        # If no offer specified, find best match
        if not offer_type:
            offer_type, _ = self.icp_matcher.find_best_offer(lead)
        
        # ICP match (Tier 1)
        icp_result = self.icp_matcher.match(lead, offer_type)
        fit_score = icp_result["total"]
        
        # Signal scoring (Tier 2)
        signal_result = self.signal_scorer.score_signals(lead.signals)
        intent_score = signal_result["intent_score"]
        engagement_score = signal_result["engagement_score"]
        
        # Calculate total score
        # Weighted: 40% fit, 35% intent, 25% engagement
        total_score = (
            fit_score * 0.4 +
            intent_score * 0.35 +
            engagement_score * 0.25
        )
        
        # Determine qualification tier
        tier = self._determine_tier(total_score, intent_score)
        
        return {
            "total_score": total_score,
            "fit_score": fit_score,
            "intent_score": intent_score,
            "engagement_score": engagement_score,
            "qualification_tier": tier,
            "best_offer": offer_type,
            "icp_breakdown": icp_result["breakdown"],
            "signal_breakdown": signal_result,
        }
    
    def _determine_tier(
        self,
        total_score: float,
        intent_score: float,
    ) -> QualificationTier:
        """Determine qualification tier"""
        # High intent overrides total score
        if intent_score >= 80:
            return QualificationTier.TIER_1_HOT
        
        if total_score >= 70:
            return QualificationTier.TIER_1_HOT
        elif total_score >= 50:
            return QualificationTier.TIER_2_WARM
        elif total_score >= 30:
            return QualificationTier.TIER_3_COLD
        else:
            return QualificationTier.TIER_4_UNQUALIFIED


# Import for type hints
from typing import Tuple
