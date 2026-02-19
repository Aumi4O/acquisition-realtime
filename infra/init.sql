-- Acquisition Agent Database Initialization
-- This script runs when the PostgreSQL container is first created

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create enum types
CREATE TYPE offer_type AS ENUM (
    'b2b_luxury_ecom',
    'b2c_luxury_ecom',
    'ai_fashion_artists',
    'affiliate_clickfunnel',
    'ugc_robot',
    'custom_automation'
);

CREATE TYPE lead_status AS ENUM (
    'new',
    'enriching',
    'scoring',
    'qualified',
    'disqualified',
    'nurturing',
    'engaged',
    'meeting_booked',
    'opportunity',
    'customer',
    'churned'
);

CREATE TYPE signal_type AS ENUM (
    'job_posting',
    'funding_announcement',
    'product_launch',
    'platform_migration',
    'website_redesign',
    'vendor_search',
    'website_visit',
    'pricing_view',
    'content_download',
    'demo_request',
    'cart_abandon',
    'checkout_start',
    'linkedin_post',
    'twitter_mention',
    'ugc_engagement',
    'influencer_collab',
    'competitor_ad',
    'market_trend',
    'email_open',
    'email_click',
    'email_reply',
    'funnel_step',
    'call_completed'
);

CREATE TYPE channel_type AS ENUM (
    'email_cold',
    'email_warm',
    'email_nurture',
    'linkedin_dm',
    'linkedin_connection',
    'clickfunnel',
    'retargeting_ad',
    'phone_call',
    'sms',
    'webinar'
);

CREATE TYPE qualification_tier AS ENUM (
    'tier_1_hot',
    'tier_2_warm',
    'tier_3_cold',
    'tier_4_unqualified'
);

-- Companies table
CREATE TABLE IF NOT EXISTS companies (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    domain VARCHAR(255) UNIQUE,
    website VARCHAR(500),
    industry VARCHAR(100),
    sub_industry VARCHAR(100),
    company_size VARCHAR(50),
    employee_count INTEGER,
    country VARCHAR(100),
    city VARCHAR(100),
    region VARCHAR(100),
    annual_revenue FLOAT,
    funding_total FLOAT,
    funding_stage VARCHAR(50),
    platforms TEXT[],
    technologies TEXT[],
    linkedin_url VARCHAR(500),
    twitter_handle VARCHAR(100),
    instagram_handle VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    enrichment_sources TEXT[],
    raw_data JSONB DEFAULT '{}'
);

CREATE INDEX idx_companies_domain ON companies(domain);
CREATE INDEX idx_companies_industry ON companies(industry);
CREATE INDEX idx_companies_name_domain ON companies(name, domain);

-- People table
CREATE TABLE IF NOT EXISTS people (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    full_name VARCHAR(255),
    email VARCHAR(255),
    email_verified BOOLEAN DEFAULT FALSE,
    phone VARCHAR(50),
    title VARCHAR(255),
    seniority VARCHAR(50),
    department VARCHAR(100),
    company_id UUID REFERENCES companies(id),
    linkedin_url VARCHAR(500) UNIQUE,
    twitter_handle VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    enrichment_sources TEXT[],
    raw_data JSONB DEFAULT '{}',
    UNIQUE(email, company_id)
);

CREATE INDEX idx_people_email ON people(email);
CREATE INDEX idx_people_company ON people(company_id);
CREATE INDEX idx_people_title ON people(title);

-- Leads table
CREATE TABLE IF NOT EXISTS leads (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    person_id UUID REFERENCES people(id),
    company_id UUID REFERENCES companies(id),
    status lead_status DEFAULT 'new',
    signal_count INTEGER DEFAULT 0,
    latest_signal_at TIMESTAMP,
    fit_score FLOAT DEFAULT 0.0,
    intent_score FLOAT DEFAULT 0.0,
    engagement_score FLOAT DEFAULT 0.0,
    total_score FLOAT DEFAULT 0.0,
    qualification_tier qualification_tier DEFAULT 'tier_4_unqualified',
    assigned_offer offer_type,
    assigned_funnel VARCHAR(100),
    assigned_channels TEXT[],
    outreach_count INTEGER DEFAULT 0,
    last_outreach_at TIMESTAMP,
    last_response_at TIMESTAMP,
    consent_email BOOLEAN DEFAULT FALSE,
    consent_phone BOOLEAN DEFAULT FALSE,
    consent_recorded_at TIMESTAMP,
    consent_data JSONB DEFAULT '{}',
    first_touch_source VARCHAR(100),
    first_touch_at TIMESTAMP,
    last_touch_source VARCHAR(100),
    last_touch_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    notes TEXT[],
    canonical_id UUID REFERENCES leads(id),
    merged_from UUID[]
);

CREATE INDEX idx_leads_status ON leads(status);
CREATE INDEX idx_leads_score ON leads(total_score);
CREATE INDEX idx_leads_tier ON leads(qualification_tier);
CREATE INDEX idx_leads_offer ON leads(assigned_offer);
CREATE INDEX idx_leads_created ON leads(created_at);

-- Signals table
CREATE TABLE IF NOT EXISTS signals (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    signal_type signal_type NOT NULL,
    source VARCHAR(100) NOT NULL,
    confidence FLOAT DEFAULT 0.5,
    recency_score FLOAT DEFAULT 1.0,
    raw_data JSONB DEFAULT '{}',
    summary TEXT,
    url VARCHAR(1000),
    lead_id UUID REFERENCES leads(id),
    company_id UUID REFERENCES companies(id),
    person_id UUID REFERENCES people(id),
    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    signal_date TIMESTAMP,
    processed BOOLEAN DEFAULT FALSE,
    valid BOOLEAN DEFAULT TRUE
);

CREATE INDEX idx_signals_type ON signals(signal_type);
CREATE INDEX idx_signals_source ON signals(source);
CREATE INDEX idx_signals_detected ON signals(detected_at);
CREATE INDEX idx_signals_lead ON signals(lead_id);

-- Fit scores table
CREATE TABLE IF NOT EXISTS fit_scores (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    lead_id UUID NOT NULL REFERENCES leads(id),
    icp_match FLOAT DEFAULT 0.0,
    role_match FLOAT DEFAULT 0.0,
    budget_proxy FLOAT DEFAULT 0.0,
    urgency_signal FLOAT DEFAULT 0.0,
    signal_count_score FLOAT DEFAULT 0.0,
    signal_recency_score FLOAT DEFAULT 0.0,
    source_reliability_score FLOAT DEFAULT 0.0,
    pain_clarity_score FLOAT DEFAULT 0.0,
    offer_fit_score FLOAT DEFAULT 0.0,
    tier_1_score FLOAT DEFAULT 0.0,
    tier_2_score FLOAT DEFAULT 0.0,
    tier_3_score FLOAT DEFAULT 0.0,
    total_score FLOAT DEFAULT 0.0,
    scored_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    scoring_version VARCHAR(20) DEFAULT '1.0',
    explanation TEXT,
    score_breakdown JSONB DEFAULT '{}'
);

CREATE INDEX idx_fit_scores_lead ON fit_scores(lead_id);

-- Offers table
CREATE TABLE IF NOT EXISTS offers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    offer_type offer_type UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    target_industries TEXT[],
    target_company_sizes TEXT[],
    target_roles TEXT[],
    target_platforms TEXT[],
    target_geos TEXT[],
    relevant_signals TEXT[],
    primary_channels TEXT[],
    fallback_channels TEXT[],
    primary_funnel VARCHAR(100),
    funnel_config JSONB DEFAULT '{}',
    min_deal_size FLOAT,
    avg_deal_size FLOAT,
    active BOOLEAN DEFAULT TRUE,
    priority INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Actions table (with Mailgun tracking fields)
CREATE TABLE IF NOT EXISTS actions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    lead_id UUID NOT NULL REFERENCES leads(id),
    action_type VARCHAR(50) NOT NULL,
    channel channel_type NOT NULL,
    subject VARCHAR(500),
    body TEXT,
    template_id VARCHAR(100),
    
    -- Mailgun tracking
    message_id VARCHAR(255),  -- Mailgun message ID for webhook matching
    
    -- Timing
    scheduled_at TIMESTAMP,
    executed_at TIMESTAMP,
    delivered_at TIMESTAMP,
    
    -- Results (updated via Mailgun webhooks)
    delivered BOOLEAN DEFAULT FALSE,
    opened BOOLEAN DEFAULT FALSE,
    opened_at TIMESTAMP,
    open_count INTEGER DEFAULT 0,  -- Track multiple opens
    clicked BOOLEAN DEFAULT FALSE,
    clicked_at TIMESTAMP,
    click_count INTEGER DEFAULT 0,  -- Track multiple clicks
    replied BOOLEAN DEFAULT FALSE,
    replied_at TIMESTAMP,
    bounced BOOLEAN DEFAULT FALSE,
    bounce_type VARCHAR(20),  -- "hard" or "soft"
    complained BOOLEAN DEFAULT FALSE,
    unsubscribed BOOLEAN DEFAULT FALSE,
    
    -- Experiment
    experiment_id UUID,
    variant VARCHAR(50),
    
    -- Metadata
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    metadata JSONB DEFAULT '{}'  -- Stores click URLs, client info, etc.
);

CREATE INDEX idx_actions_lead ON actions(lead_id);
CREATE INDEX idx_actions_channel ON actions(channel);
CREATE INDEX idx_actions_executed ON actions(executed_at);
CREATE INDEX idx_actions_message_id ON actions(message_id);  -- For Mailgun webhook lookups

-- Outcomes table
CREATE TABLE IF NOT EXISTS outcomes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    lead_id UUID NOT NULL REFERENCES leads(id),
    outcome_type VARCHAR(50) NOT NULL,
    revenue FLOAT,
    deal_size FLOAT,
    attributed_offer offer_type,
    attributed_channel channel_type,
    attributed_funnel VARCHAR(100),
    attribution_data JSONB DEFAULT '{}',
    occurred_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    notes TEXT
);

CREATE INDEX idx_outcomes_lead ON outcomes(lead_id);
CREATE INDEX idx_outcomes_type ON outcomes(outcome_type);
CREATE INDEX idx_outcomes_occurred ON outcomes(occurred_at);

-- Experiments table
CREATE TABLE IF NOT EXISTS experiments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    experiment_type VARCHAR(50) NOT NULL,
    variants JSONB DEFAULT '[]',
    control_variant VARCHAR(50),
    target_offer offer_type,
    target_segment VARCHAR(100),
    status VARCHAR(20) DEFAULT 'draft',
    started_at TIMESTAMP,
    ended_at TIMESTAMP,
    winner VARCHAR(50),
    confidence FLOAT,
    results JSONB DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_experiments_status ON experiments(status);

-- Tags table
CREATE TABLE IF NOT EXISTS tags (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) UNIQUE NOT NULL,
    color VARCHAR(20)
);

-- Lead tags junction table
CREATE TABLE IF NOT EXISTS lead_tags (
    lead_id UUID REFERENCES leads(id) ON DELETE CASCADE,
    tag_id UUID REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (lead_id, tag_id)
);

-- Event logs table
CREATE TABLE IF NOT EXISTS event_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    event_id VARCHAR(36) UNIQUE NOT NULL,
    event_type VARCHAR(100) NOT NULL,
    source VARCHAR(100) NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    payload JSONB NOT NULL,
    correlation_id VARCHAR(36),
    causation_id VARCHAR(36),
    provenance JSONB,
    consent_flags JSONB,
    schema_version VARCHAR(20),
    environment VARCHAR(20)
);

CREATE INDEX idx_event_logs_type ON event_logs(event_type);
CREATE INDEX idx_event_logs_timestamp ON event_logs(timestamp);
CREATE INDEX idx_event_logs_correlation ON event_logs(correlation_id);

-- Deliverability metrics table
CREATE TABLE IF NOT EXISTS deliverability_metrics (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    domain VARCHAR(255) NOT NULL,
    date TIMESTAMP NOT NULL,
    emails_sent INTEGER DEFAULT 0,
    emails_delivered INTEGER DEFAULT 0,
    emails_bounced INTEGER DEFAULT 0,
    emails_complained INTEGER DEFAULT 0,
    delivery_rate FLOAT,
    bounce_rate FLOAT,
    complaint_rate FLOAT,
    health_status VARCHAR(20),
    UNIQUE(domain, date)
);

CREATE INDEX idx_deliverability_domain ON deliverability_metrics(domain);
CREATE INDEX idx_deliverability_date ON deliverability_metrics(date);

-- Insert default offers
INSERT INTO offers (offer_type, name, description, target_industries, primary_channels, active, priority)
VALUES
    ('b2b_luxury_ecom', 'B2B Luxury Ecommerce', 'Full-service ecommerce solutions for luxury brands', 
     ARRAY['fashion', 'luxury', 'jewelry', 'watches', 'beauty'], ARRAY['email_cold', 'linkedin_connection'], true, 1),
    ('ai_fashion_artists', 'AI Fashion Artists', 'AI-generated fashion visuals and creative content',
     ARRAY['fashion', 'apparel', 'retail', 'advertising'], ARRAY['email_cold', 'linkedin_dm'], true, 2),
    ('ugc_robot', 'UGC Robot', 'AI-powered UGC content generation at scale',
     ARRAY['e-commerce', 'retail', 'fashion', 'beauty', 'd2c'], ARRAY['email_cold', 'clickfunnel'], true, 3),
    ('custom_automation', 'Custom Automation', 'Custom automation solutions for growing businesses',
     ARRAY['e-commerce', 'retail', 'saas', 'technology'], ARRAY['email_cold', 'phone_call'], true, 4),
    ('affiliate_clickfunnel', 'Affiliate Clickfunnel', 'High-converting affiliate marketing funnels',
     ARRAY['all'], ARRAY['clickfunnel', 'retargeting_ad'], true, 5),
    ('b2c_luxury_ecom', 'B2C Luxury Ecommerce', 'Direct-to-consumer luxury shopping experiences',
     ARRAY['all'], ARRAY['clickfunnel', 'email_nurture', 'retargeting_ad'], true, 6)
ON CONFLICT (offer_type) DO NOTHING;

-- Create function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create triggers for updated_at
CREATE TRIGGER update_companies_updated_at BEFORE UPDATE ON companies
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_people_updated_at BEFORE UPDATE ON people
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_leads_updated_at BEFORE UPDATE ON leads
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_offers_updated_at BEFORE UPDATE ON offers
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Grant permissions
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO postgres;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO postgres;
