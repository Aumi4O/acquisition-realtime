"""
PostgreSQL Database Schema for Acquisition Agent
SQLAlchemy models matching the Pydantic entities
"""
from datetime import datetime
from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, Text, JSON,
    ForeignKey, Enum as SQLEnum, Index, UniqueConstraint, Table
)
from sqlalchemy.dialects.postgresql import UUID, ARRAY, JSONB
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
import uuid

from .entities import (
    OfferType, LeadStatus, SignalType, ChannelType, QualificationTier
)

Base = declarative_base()


# ============== ASSOCIATION TABLES ==============

lead_tags = Table(
    'lead_tags',
    Base.metadata,
    Column('lead_id', UUID(as_uuid=True), ForeignKey('leads.id'), primary_key=True),
    Column('tag_id', UUID(as_uuid=True), ForeignKey('tags.id'), primary_key=True)
)


# ============== CORE TABLES ==============

class CompanyDB(Base):
    """Company/Organization table"""
    __tablename__ = 'companies'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Basic info
    name = Column(String(255), nullable=False)
    domain = Column(String(255), unique=True, index=True)
    website = Column(String(500))
    
    # Classification
    industry = Column(String(100), index=True)
    sub_industry = Column(String(100))
    company_size = Column(String(50), index=True)
    employee_count = Column(Integer)
    
    # Location
    country = Column(String(100), index=True)
    city = Column(String(100))
    region = Column(String(100))
    
    # Business metrics
    annual_revenue = Column(Float)
    funding_total = Column(Float)
    funding_stage = Column(String(50))
    
    # Tech stack
    platforms = Column(ARRAY(String), default=[])
    technologies = Column(ARRAY(String), default=[])
    
    # Social
    linkedin_url = Column(String(500))
    twitter_handle = Column(String(100))
    instagram_handle = Column(String(100))
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    enrichment_sources = Column(ARRAY(String), default=[])
    raw_data = Column(JSONB, default={})
    
    # Relationships
    people = relationship("PersonDB", back_populates="company")
    leads = relationship("LeadDB", back_populates="company")
    signals = relationship("SignalDB", back_populates="company")
    
    __table_args__ = (
        Index('ix_companies_name_domain', 'name', 'domain'),
    )


class PersonDB(Base):
    """Individual contact table"""
    __tablename__ = 'people'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Basic info
    first_name = Column(String(100))
    last_name = Column(String(100))
    full_name = Column(String(255))
    email = Column(String(255), index=True)
    email_verified = Column(Boolean, default=False)
    phone = Column(String(50))
    
    # Professional
    title = Column(String(255), index=True)
    seniority = Column(String(50), index=True)
    department = Column(String(100))
    
    # Company link
    company_id = Column(UUID(as_uuid=True), ForeignKey('companies.id'), index=True)
    
    # Social
    linkedin_url = Column(String(500), unique=True)
    twitter_handle = Column(String(100))
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    enrichment_sources = Column(ARRAY(String), default=[])
    raw_data = Column(JSONB, default={})
    
    # Relationships
    company = relationship("CompanyDB", back_populates="people")
    leads = relationship("LeadDB", back_populates="person")
    signals = relationship("SignalDB", back_populates="person")
    
    __table_args__ = (
        Index('ix_people_email_company', 'email', 'company_id'),
        UniqueConstraint('email', 'company_id', name='uq_person_email_company'),
    )


class SignalDB(Base):
    """Buying signals table"""
    __tablename__ = 'signals'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Classification
    signal_type = Column(SQLEnum(SignalType), nullable=False, index=True)
    source = Column(String(100), nullable=False, index=True)
    
    # Strength
    confidence = Column(Float, default=0.5)
    recency_score = Column(Float, default=1.0)
    
    # Content
    raw_data = Column(JSONB, default={})
    summary = Column(Text)
    url = Column(String(1000))
    
    # Links
    lead_id = Column(UUID(as_uuid=True), ForeignKey('leads.id'), index=True)
    company_id = Column(UUID(as_uuid=True), ForeignKey('companies.id'), index=True)
    person_id = Column(UUID(as_uuid=True), ForeignKey('people.id'), index=True)
    
    # Timing
    detected_at = Column(DateTime, default=datetime.utcnow, index=True)
    signal_date = Column(DateTime)
    
    # Metadata
    processed = Column(Boolean, default=False, index=True)
    valid = Column(Boolean, default=True)
    
    # Relationships
    lead = relationship("LeadDB", back_populates="signals")
    company = relationship("CompanyDB", back_populates="signals")
    person = relationship("PersonDB", back_populates="signals")
    
    __table_args__ = (
        Index('ix_signals_type_source_date', 'signal_type', 'source', 'detected_at'),
        Index('ix_signals_unprocessed', 'processed', 'detected_at', postgresql_where=~Column('processed')),
    )


class LeadDB(Base):
    """Unified lead table"""
    __tablename__ = 'leads'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Core entity links
    person_id = Column(UUID(as_uuid=True), ForeignKey('people.id'), index=True)
    company_id = Column(UUID(as_uuid=True), ForeignKey('companies.id'), index=True)
    
    # Status
    status = Column(SQLEnum(LeadStatus), default=LeadStatus.NEW, index=True)
    
    # Signal summary
    signal_count = Column(Integer, default=0)
    latest_signal_at = Column(DateTime)
    
    # Scoring
    fit_score = Column(Float, default=0.0, index=True)
    intent_score = Column(Float, default=0.0, index=True)
    engagement_score = Column(Float, default=0.0)
    total_score = Column(Float, default=0.0, index=True)
    qualification_tier = Column(SQLEnum(QualificationTier), default=QualificationTier.TIER_4_UNQUALIFIED, index=True)
    
    # Routing
    assigned_offer = Column(SQLEnum(OfferType), index=True)
    assigned_funnel = Column(String(100))
    assigned_channels = Column(ARRAY(String), default=[])
    
    # Outreach tracking
    outreach_count = Column(Integer, default=0)
    last_outreach_at = Column(DateTime)
    last_response_at = Column(DateTime)
    
    # Consent
    consent_email = Column(Boolean, default=False)
    consent_phone = Column(Boolean, default=False)
    consent_recorded_at = Column(DateTime)
    consent_data = Column(JSONB, default={})
    
    # Attribution
    first_touch_source = Column(String(100))
    first_touch_at = Column(DateTime)
    last_touch_source = Column(String(100))
    last_touch_at = Column(DateTime)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    notes = Column(ARRAY(Text), default=[])
    
    # Deduplication
    canonical_id = Column(UUID(as_uuid=True), ForeignKey('leads.id'))
    merged_from = Column(ARRAY(UUID(as_uuid=True)), default=[])
    
    # Relationships
    person = relationship("PersonDB", back_populates="leads")
    company = relationship("CompanyDB", back_populates="leads")
    signals = relationship("SignalDB", back_populates="lead")
    actions = relationship("ActionDB", back_populates="lead")
    outcomes = relationship("OutcomeDB", back_populates="lead")
    scores = relationship("FitScoreDB", back_populates="lead")
    tags = relationship("TagDB", secondary=lead_tags, back_populates="leads")
    
    __table_args__ = (
        Index('ix_leads_score_status', 'total_score', 'status'),
        Index('ix_leads_offer_tier', 'assigned_offer', 'qualification_tier'),
    )


class FitScoreDB(Base):
    """Detailed scoring breakdown table"""
    __tablename__ = 'fit_scores'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lead_id = Column(UUID(as_uuid=True), ForeignKey('leads.id'), nullable=False, index=True)
    
    # Tier 1: Hard rules
    icp_match = Column(Float, default=0.0)
    role_match = Column(Float, default=0.0)
    budget_proxy = Column(Float, default=0.0)
    urgency_signal = Column(Float, default=0.0)
    
    # Tier 2: Signal strength
    signal_count_score = Column(Float, default=0.0)
    signal_recency_score = Column(Float, default=0.0)
    source_reliability_score = Column(Float, default=0.0)
    
    # Tier 3: LLM-assisted
    pain_clarity_score = Column(Float, default=0.0)
    offer_fit_score = Column(Float, default=0.0)
    
    # Totals
    tier_1_score = Column(Float, default=0.0)
    tier_2_score = Column(Float, default=0.0)
    tier_3_score = Column(Float, default=0.0)
    total_score = Column(Float, default=0.0)
    
    # Metadata
    scored_at = Column(DateTime, default=datetime.utcnow)
    scoring_version = Column(String(20), default="1.0")
    explanation = Column(Text)
    score_breakdown = Column(JSONB, default={})
    
    # Relationships
    lead = relationship("LeadDB", back_populates="scores")


class OfferDB(Base):
    """Offer configuration table"""
    __tablename__ = 'offers'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    offer_type = Column(SQLEnum(OfferType), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Targeting
    target_industries = Column(ARRAY(String), default=[])
    target_company_sizes = Column(ARRAY(String), default=[])
    target_roles = Column(ARRAY(String), default=[])
    target_platforms = Column(ARRAY(String), default=[])
    target_geos = Column(ARRAY(String), default=[])
    
    # Signals
    relevant_signals = Column(ARRAY(String), default=[])
    
    # Channels
    primary_channels = Column(ARRAY(String), default=[])
    fallback_channels = Column(ARRAY(String), default=[])
    
    # Funnels
    primary_funnel = Column(String(100))
    funnel_config = Column(JSONB, default={})
    
    # Pricing
    min_deal_size = Column(Float)
    avg_deal_size = Column(Float)
    
    # Status
    active = Column(Boolean, default=True)
    priority = Column(Integer, default=1)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class ActionDB(Base):
    """Outreach actions table"""
    __tablename__ = 'actions'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lead_id = Column(UUID(as_uuid=True), ForeignKey('leads.id'), nullable=False, index=True)
    
    # What
    action_type = Column(String(50), nullable=False, index=True)
    channel = Column(SQLEnum(ChannelType), nullable=False, index=True)
    
    # Content
    subject = Column(String(500))
    body = Column(Text)
    template_id = Column(String(100))
    
    # Mailgun tracking
    message_id = Column(String(255), index=True)  # Mailgun message ID for webhook matching
    
    # Timing
    scheduled_at = Column(DateTime)
    executed_at = Column(DateTime, index=True)
    delivered_at = Column(DateTime)
    
    # Results (updated via Mailgun webhooks)
    delivered = Column(Boolean, default=False)
    opened = Column(Boolean, default=False)
    opened_at = Column(DateTime)
    open_count = Column(Integer, default=0)  # Track multiple opens
    clicked = Column(Boolean, default=False)
    clicked_at = Column(DateTime)
    click_count = Column(Integer, default=0)  # Track multiple clicks
    replied = Column(Boolean, default=False)
    replied_at = Column(DateTime)
    bounced = Column(Boolean, default=False)
    bounce_type = Column(String(20))  # "hard" or "soft"
    complained = Column(Boolean, default=False)
    unsubscribed = Column(Boolean, default=False)
    
    # Experiment
    experiment_id = Column(UUID(as_uuid=True), ForeignKey('experiments.id'))
    variant = Column(String(50))
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    metadata = Column(JSONB, default={})  # Stores click URLs, client info, etc.
    
    # Relationships
    lead = relationship("LeadDB", back_populates="actions")
    experiment = relationship("ExperimentDB", back_populates="actions")
    
    __table_args__ = (
        Index('ix_actions_lead_channel_date', 'lead_id', 'channel', 'executed_at'),
        Index('ix_actions_message_id', 'message_id'),  # For webhook lookups
    )


class OutcomeDB(Base):
    """Business outcomes table"""
    __tablename__ = 'outcomes'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lead_id = Column(UUID(as_uuid=True), ForeignKey('leads.id'), nullable=False, index=True)
    
    # What happened
    outcome_type = Column(String(50), nullable=False, index=True)
    
    # Value
    revenue = Column(Float)
    deal_size = Column(Float)
    
    # Attribution
    attributed_offer = Column(SQLEnum(OfferType))
    attributed_channel = Column(SQLEnum(ChannelType))
    attributed_funnel = Column(String(100))
    attribution_data = Column(JSONB, default={})
    
    # Timing
    occurred_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Metadata
    notes = Column(Text)
    
    # Relationships
    lead = relationship("LeadDB", back_populates="outcomes")


class ExperimentDB(Base):
    """A/B experiments table"""
    __tablename__ = 'experiments'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    
    # What we're testing
    experiment_type = Column(String(50), nullable=False, index=True)
    
    # Variants
    variants = Column(JSONB, default=[])
    control_variant = Column(String(50))
    
    # Targeting
    target_offer = Column(SQLEnum(OfferType))
    target_segment = Column(String(100))
    
    # Status
    status = Column(String(20), default="draft", index=True)
    started_at = Column(DateTime)
    ended_at = Column(DateTime)
    
    # Results
    winner = Column(String(50))
    confidence = Column(Float)
    results = Column(JSONB, default={})
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    actions = relationship("ActionDB", back_populates="experiment")


class TagDB(Base):
    """Tags for lead organization"""
    __tablename__ = 'tags'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), unique=True, nullable=False)
    color = Column(String(20))
    
    # Relationships
    leads = relationship("LeadDB", secondary=lead_tags, back_populates="tags")


class EventLogDB(Base):
    """Event log for tracing/observability"""
    __tablename__ = 'event_logs'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Event envelope
    event_id = Column(String(36), unique=True, nullable=False, index=True)
    event_type = Column(String(100), nullable=False, index=True)
    source = Column(String(100), nullable=False, index=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    
    # Payload
    payload = Column(JSONB, nullable=False)
    
    # Tracking
    correlation_id = Column(String(36), index=True)
    causation_id = Column(String(36))
    
    # Compliance
    provenance = Column(JSONB)
    consent_flags = Column(JSONB)
    
    # Metadata
    schema_version = Column(String(20))
    environment = Column(String(20))
    
    __table_args__ = (
        Index('ix_event_logs_type_timestamp', 'event_type', 'timestamp'),
        Index('ix_event_logs_correlation', 'correlation_id', 'timestamp'),
    )


class DeliverabilityMetricsDB(Base):
    """Email deliverability tracking"""
    __tablename__ = 'deliverability_metrics'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Domain tracking
    domain = Column(String(255), nullable=False, index=True)
    date = Column(DateTime, nullable=False, index=True)
    
    # Metrics
    emails_sent = Column(Integer, default=0)
    emails_delivered = Column(Integer, default=0)
    emails_bounced = Column(Integer, default=0)
    emails_complained = Column(Integer, default=0)
    
    # Rates
    delivery_rate = Column(Float)
    bounce_rate = Column(Float)
    complaint_rate = Column(Float)
    
    # Status
    health_status = Column(String(20))  # healthy, warning, critical
    
    __table_args__ = (
        UniqueConstraint('domain', 'date', name='uq_deliverability_domain_date'),
    )
