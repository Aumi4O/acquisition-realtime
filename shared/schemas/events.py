"""
CloudEvents-like Event Schema for Acquisition Agent
All events flow through this unified envelope format
"""
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
import uuid


class EventType(str, Enum):
    # Signal events
    SIGNAL_CREATED = "signal.created"
    SIGNAL_VALIDATED = "signal.validated"
    SIGNAL_ENRICHED = "signal.enriched"
    
    # Lead events
    LEAD_CREATED = "lead.created"
    LEAD_UPDATED = "lead.updated"
    LEAD_SCORED = "lead.scored"
    LEAD_QUALIFIED = "lead.qualified"
    LEAD_DISQUALIFIED = "lead.disqualified"
    LEAD_MERGED = "lead.merged"
    
    # Routing events
    OFFER_ROUTED = "offer.routed"
    CHANNEL_SELECTED = "channel.selected"
    FUNNEL_ASSIGNED = "funnel.assigned"
    
    # Outreach events
    OUTREACH_SCHEDULED = "outreach.scheduled"
    OUTREACH_SENT = "outreach.sent"
    OUTREACH_DELIVERED = "outreach.delivered"
    OUTREACH_OPENED = "outreach.opened"
    OUTREACH_CLICKED = "outreach.clicked"
    OUTREACH_REPLIED = "outreach.replied"
    OUTREACH_BOUNCED = "outreach.bounced"
    OUTREACH_COMPLAINED = "outreach.complained"
    
    # Email tracking events (Mailgun webhooks)
    EMAIL_OPENED = "email.opened"
    EMAIL_CLICKED = "email.clicked"
    EMAIL_BOUNCED = "email.bounced"
    EMAIL_COMPLAINED = "email.complained"
    EMAIL_UNSUBSCRIBED = "email.unsubscribed"
    
    # Funnel events
    FUNNEL_ENTERED = "funnel.entered"
    FUNNEL_STEP_COMPLETED = "funnel.step_completed"
    FUNNEL_CONVERTED = "funnel.converted"
    FUNNEL_ABANDONED = "funnel.abandoned"
    
    # Call events
    CALL_SCHEDULED = "call.scheduled"
    CALL_STARTED = "call.started"
    CALL_COMPLETED = "call.completed"
    CALL_HANDOFF = "call.handoff"
    
    # Outcome events
    MEETING_BOOKED = "meeting.booked"
    DEMO_COMPLETED = "demo.completed"
    PROPOSAL_SENT = "proposal.sent"
    DEAL_WON = "deal.won"
    DEAL_LOST = "deal.lost"
    REVENUE_RECORDED = "revenue.recorded"
    
    # System events
    EXPERIMENT_STARTED = "experiment.started"
    EXPERIMENT_COMPLETED = "experiment.completed"
    GUARDRAIL_TRIGGERED = "guardrail.triggered"
    HUMAN_REVIEW_REQUIRED = "human_review.required"
    HUMAN_REVIEW_COMPLETED = "human_review.completed"


class SignalSource(str, Enum):
    # External sources
    BRIGHTDATA_SCRAPER = "brightdata.scraper"
    BRIGHTDATA_SERP = "brightdata.serp"
    BRIGHTDATA_BROWSER = "brightdata.browser"
    LINKEDIN = "linkedin"
    TWITTER_X = "twitter_x"
    REDDIT = "reddit"
    DISCORD = "discord"
    UPWORK = "upwork"
    CLUTCH = "clutch"
    META_AD_LIBRARY = "meta_ad_library"
    TIKTOK = "tiktok"
    INSTAGRAM = "instagram"
    SHOPIFY_WEBHOOK = "shopify.webhook"
    PRESS_RELEASE = "press_release"
    JOB_BOARD = "job_board"
    
    # First-party sources
    WEBSITE_VISIT = "website.visit"
    PRICING_VIEW = "pricing.view"
    CART_ABANDON = "cart.abandon"
    CHECKOUT_START = "checkout.start"
    UGC_ENGAGEMENT = "ugc.engagement"
    CLICKFUNNELS = "clickfunnels"
    EMAIL_ENGAGEMENT = "email.engagement"
    
    # Internal
    MANUAL_ENTRY = "manual.entry"
    CRM_IMPORT = "crm.import"
    ENRICHMENT = "enrichment"


class ConsentStatus(str, Enum):
    UNKNOWN = "unknown"
    OPT_IN = "opt_in"
    OPT_OUT = "opt_out"
    SOFT_OPT_IN = "soft_opt_in"  # Legitimate interest
    PENDING = "pending"


class ConsentFlags(BaseModel):
    """Consent tracking per channel"""
    email: ConsentStatus = ConsentStatus.UNKNOWN
    phone: ConsentStatus = ConsentStatus.UNKNOWN
    sms: ConsentStatus = ConsentStatus.UNKNOWN
    linkedin: ConsentStatus = ConsentStatus.UNKNOWN
    retargeting: ConsentStatus = ConsentStatus.UNKNOWN
    recorded_at: Optional[datetime] = None
    source: Optional[str] = None
    ip_address: Optional[str] = None
    
    def can_contact(self, channel: str) -> bool:
        """Check if we can contact via specific channel"""
        status = getattr(self, channel, ConsentStatus.UNKNOWN)
        return status in [ConsentStatus.OPT_IN, ConsentStatus.SOFT_OPT_IN]


class Provenance(BaseModel):
    """Track data origin for compliance"""
    original_source: str
    collection_method: str
    collection_timestamp: datetime
    legal_basis: str  # consent, legitimate_interest, contract, etc.
    retention_days: int = 365
    processing_purposes: List[str] = []


class AcquisitionEvent(BaseModel):
    """
    CloudEvents-like envelope for all acquisition events
    Every event in the system uses this format
    """
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: EventType
    source: str  # Service that generated the event
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    # Core payload
    payload: Dict[str, Any]
    
    # Tracking
    correlation_id: Optional[str] = None  # Links related events
    causation_id: Optional[str] = None    # Event that caused this one
    
    # Compliance
    provenance: Optional[Provenance] = None
    consent_flags: Optional[ConsentFlags] = None
    
    # Metadata
    schema_version: str = "1.0"
    environment: str = "production"
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class EventBatch(BaseModel):
    """Batch of events for bulk processing"""
    batch_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    events: List[AcquisitionEvent]
    created_at: datetime = Field(default_factory=datetime.utcnow)
    source: str
