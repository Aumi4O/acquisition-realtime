"""
Core Entity Models for Acquisition Agent
Unified data model across all offers and channels
"""
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, EmailStr
import uuid


# ============== ENUMS ==============

class OfferType(str, Enum):
    B2B_LUXURY_ECOM = "b2b_luxury_ecom"
    B2C_LUXURY_ECOM = "b2c_luxury_ecom"
    AI_FASHION_ARTISTS = "ai_fashion_artists"
    AFFILIATE_CLICKFUNNEL = "affiliate_clickfunnel"
    UGC_ROBOT = "ugc_robot"
    CUSTOM_AUTOMATION = "custom_automation"


class LeadStatus(str, Enum):
    NEW = "new"
    ENRICHING = "enriching"
    SCORING = "scoring"
    QUALIFIED = "qualified"
    DISQUALIFIED = "disqualified"
    NURTURING = "nurturing"
    ENGAGED = "engaged"
    MEETING_BOOKED = "meeting_booked"
    OPPORTUNITY = "opportunity"
    CUSTOMER = "customer"
    CHURNED = "churned"


class SignalType(str, Enum):
    # Intent signals
    JOB_POSTING = "job_posting"
    FUNDING_ANNOUNCEMENT = "funding_announcement"
    PRODUCT_LAUNCH = "product_launch"
    PLATFORM_MIGRATION = "platform_migration"
    WEBSITE_REDESIGN = "website_redesign"
    VENDOR_SEARCH = "vendor_search"
    
    # Engagement signals
    WEBSITE_VISIT = "website_visit"
    PRICING_VIEW = "pricing_view"
    CONTENT_DOWNLOAD = "content_download"
    DEMO_REQUEST = "demo_request"
    CART_ABANDON = "cart_abandon"
    CHECKOUT_START = "checkout_start"
    
    # Social signals
    LINKEDIN_POST = "linkedin_post"
    TWITTER_MENTION = "twitter_mention"
    UGC_ENGAGEMENT = "ugc_engagement"
    INFLUENCER_COLLAB = "influencer_collab"
    
    # Competitive signals
    COMPETITOR_AD = "competitor_ad"
    MARKET_TREND = "market_trend"
    
    # First-party signals
    EMAIL_OPEN = "email_open"
    EMAIL_CLICK = "email_click"
    EMAIL_REPLY = "email_reply"
    FUNNEL_STEP = "funnel_step"
    CALL_COMPLETED = "call_completed"


class ChannelType(str, Enum):
    EMAIL_COLD = "email_cold"
    EMAIL_WARM = "email_warm"
    EMAIL_NURTURE = "email_nurture"
    LINKEDIN_DM = "linkedin_dm"
    LINKEDIN_CONNECTION = "linkedin_connection"
    CLICKFUNNEL = "clickfunnel"
    RETARGETING_AD = "retargeting_ad"
    PHONE_CALL = "phone_call"
    SMS = "sms"
    WEBINAR = "webinar"


class QualificationTier(str, Enum):
    TIER_1_HOT = "tier_1_hot"      # High intent, immediate action
    TIER_2_WARM = "tier_2_warm"    # Good fit, needs nurturing
    TIER_3_COLD = "tier_3_cold"    # Potential fit, low intent
    TIER_4_UNQUALIFIED = "tier_4_unqualified"  # Not a fit


# ============== CORE ENTITIES ==============

class Company(BaseModel):
    """Company/Organization entity"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    
    # Basic info
    name: str
    domain: Optional[str] = None
    website: Optional[str] = None
    
    # Classification
    industry: Optional[str] = None
    sub_industry: Optional[str] = None
    company_size: Optional[str] = None  # 1-10, 11-50, 51-200, etc.
    employee_count: Optional[int] = None
    
    # Location
    country: Optional[str] = None
    city: Optional[str] = None
    region: Optional[str] = None
    
    # Business metrics
    annual_revenue: Optional[float] = None
    funding_total: Optional[float] = None
    funding_stage: Optional[str] = None
    
    # Tech stack
    platforms: List[str] = []  # Shopify, Magento, etc.
    technologies: List[str] = []
    
    # Social
    linkedin_url: Optional[str] = None
    twitter_handle: Optional[str] = None
    instagram_handle: Optional[str] = None
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    enrichment_sources: List[str] = []


class Person(BaseModel):
    """Individual contact entity"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    
    # Basic info
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    
    # Professional
    title: Optional[str] = None
    seniority: Optional[str] = None  # C-level, VP, Director, Manager, etc.
    department: Optional[str] = None
    
    # Company link
    company_id: Optional[str] = None
    company_name: Optional[str] = None
    
    # Social
    linkedin_url: Optional[str] = None
    twitter_handle: Optional[str] = None
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    enrichment_sources: List[str] = []


class Signal(BaseModel):
    """A buying signal or intent indicator"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    
    # Classification
    signal_type: SignalType
    source: str  # Where we found this signal
    
    # Strength
    confidence: float = Field(ge=0, le=1)  # 0-1 confidence score
    recency_score: float = Field(ge=0, le=1, default=1.0)  # Decays over time
    
    # Content
    raw_data: Dict[str, Any] = {}
    summary: Optional[str] = None
    url: Optional[str] = None
    
    # Links
    lead_id: Optional[str] = None
    company_id: Optional[str] = None
    person_id: Optional[str] = None
    
    # Timing
    detected_at: datetime = Field(default_factory=datetime.utcnow)
    signal_date: Optional[datetime] = None  # When the signal actually occurred
    
    # Metadata
    processed: bool = False
    valid: bool = True


class Lead(BaseModel):
    """Unified lead entity combining person + company + signals"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    
    # Core entities
    person: Optional[Person] = None
    company: Optional[Company] = None
    
    # Status
    status: LeadStatus = LeadStatus.NEW
    
    # Signals
    signals: List[Signal] = []
    signal_count: int = 0
    latest_signal_at: Optional[datetime] = None
    
    # Scoring
    fit_score: float = 0.0  # ICP match (0-100)
    intent_score: float = 0.0  # Buying intent (0-100)
    engagement_score: float = 0.0  # Interaction level (0-100)
    total_score: float = 0.0  # Combined score
    qualification_tier: QualificationTier = QualificationTier.TIER_4_UNQUALIFIED
    
    # Routing
    assigned_offer: Optional[OfferType] = None
    assigned_funnel: Optional[str] = None
    assigned_channels: List[ChannelType] = []
    
    # Outreach tracking
    outreach_count: int = 0
    last_outreach_at: Optional[datetime] = None
    last_response_at: Optional[datetime] = None
    
    # Consent
    consent_email: bool = False
    consent_phone: bool = False
    consent_recorded_at: Optional[datetime] = None
    
    # Attribution
    first_touch_source: Optional[str] = None
    first_touch_at: Optional[datetime] = None
    last_touch_source: Optional[str] = None
    last_touch_at: Optional[datetime] = None
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    tags: List[str] = []
    notes: List[str] = []
    
    # Deduplication
    canonical_id: Optional[str] = None  # If merged, points to canonical lead
    merged_from: List[str] = []  # IDs of leads merged into this one


class FitScore(BaseModel):
    """Detailed scoring breakdown"""
    lead_id: str
    
    # Tier 1: Hard rules
    icp_match: float = 0.0
    role_match: float = 0.0
    budget_proxy: float = 0.0
    urgency_signal: float = 0.0
    
    # Tier 2: Signal strength
    signal_count_score: float = 0.0
    signal_recency_score: float = 0.0
    source_reliability_score: float = 0.0
    
    # Tier 3: LLM-assisted (future)
    pain_clarity_score: float = 0.0
    offer_fit_score: float = 0.0
    
    # Totals
    tier_1_score: float = 0.0
    tier_2_score: float = 0.0
    tier_3_score: float = 0.0
    total_score: float = 0.0
    
    # Metadata
    scored_at: datetime = Field(default_factory=datetime.utcnow)
    scoring_version: str = "1.0"
    explanation: Optional[str] = None


class Offer(BaseModel):
    """Offer configuration"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    offer_type: OfferType
    name: str
    description: str
    
    # Targeting
    target_industries: List[str] = []
    target_company_sizes: List[str] = []
    target_roles: List[str] = []
    target_platforms: List[str] = []
    target_geos: List[str] = []
    
    # Signals that indicate fit
    relevant_signals: List[SignalType] = []
    
    # Channels
    primary_channels: List[ChannelType] = []
    fallback_channels: List[ChannelType] = []
    
    # Funnels
    primary_funnel: Optional[str] = None
    
    # Pricing
    min_deal_size: Optional[float] = None
    avg_deal_size: Optional[float] = None
    
    # Status
    active: bool = True
    priority: int = 1  # Lower = higher priority


class Action(BaseModel):
    """Outreach or engagement action"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    lead_id: str
    
    # What
    action_type: str  # email_sent, call_made, funnel_entered, etc.
    channel: ChannelType
    
    # Content
    subject: Optional[str] = None
    body: Optional[str] = None
    template_id: Optional[str] = None
    
    # Timing
    scheduled_at: Optional[datetime] = None
    executed_at: Optional[datetime] = None
    
    # Results
    delivered: bool = False
    opened: bool = False
    clicked: bool = False
    replied: bool = False
    bounced: bool = False
    complained: bool = False
    
    # Experiment
    experiment_id: Optional[str] = None
    variant: Optional[str] = None
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Outcome(BaseModel):
    """Business outcome from lead"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    lead_id: str
    
    # What happened
    outcome_type: str  # meeting_booked, demo_completed, deal_won, etc.
    
    # Value
    revenue: Optional[float] = None
    deal_size: Optional[float] = None
    
    # Attribution
    attributed_offer: Optional[OfferType] = None
    attributed_channel: Optional[ChannelType] = None
    attributed_funnel: Optional[str] = None
    
    # Timing
    occurred_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Metadata
    notes: Optional[str] = None


class Experiment(BaseModel):
    """A/B test or experiment"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    description: Optional[str] = None
    
    # What we're testing
    experiment_type: str  # subject_line, landing_page, offer_angle, etc.
    
    # Variants
    variants: List[Dict[str, Any]] = []
    control_variant: Optional[str] = None
    
    # Targeting
    target_offer: Optional[OfferType] = None
    target_segment: Optional[str] = None
    
    # Status
    status: str = "draft"  # draft, running, paused, completed
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    
    # Results
    winner: Optional[str] = None
    confidence: Optional[float] = None
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
