# Compliance & Data Protection

## Overview

The Acquisition Agent is designed with compliance built into the data layer. This document outlines the compliance framework, legal bases for processing, and operational guardrails.

## Legal Framework

### Applicable Regulations
- **GDPR** (EU/EEA)
- **CCPA/CPRA** (California)
- **CAN-SPAM** (US email)
- **CASL** (Canada)
- **PECR** (UK)

### Legal Bases for Processing

| Activity | Legal Basis | Notes |
|----------|-------------|-------|
| B2B cold email | Legitimate interest | Business context required |
| B2C marketing email | Consent | Explicit opt-in required |
| Phone calls | Consent | Explicit opt-in required |
| LinkedIn outreach | Platform ToS | Follow LinkedIn limits |
| Retargeting | Consent | Cookie consent required |
| Data enrichment | Legitimate interest | Proportionality test |

## Data Collection

### Provenance Tracking

Every piece of data includes provenance:

```python
Provenance(
    original_source="brightdata:job_123",
    collection_method="web_scraper",
    collection_timestamp=datetime.utcnow(),
    legal_basis="legitimate_interest",
    retention_days=365,
    processing_purposes=["lead_generation", "market_research"],
)
```

### Data Sources

| Source | Type | Legal Basis | Retention |
|--------|------|-------------|-----------|
| BrightData scrapers | Third-party | Legitimate interest | 365 days |
| ClickFunnels | First-party | Consent | Until opt-out |
| Shopify webhooks | First-party | Contract | Until opt-out |
| Website tracking | First-party | Consent | 365 days |
| Manual entry | First-party | Varies | 365 days |
| Enrichment APIs | Third-party | Legitimate interest | 365 days |

## Consent Management

### Consent Flags

```python
ConsentFlags(
    email=ConsentStatus.OPT_IN,
    phone=ConsentStatus.UNKNOWN,
    sms=ConsentStatus.OPT_OUT,
    linkedin=ConsentStatus.UNKNOWN,
    retargeting=ConsentStatus.OPT_IN,
    recorded_at=datetime.utcnow(),
    source="clickfunnels_optin",
    ip_address="192.168.1.1",
)
```

### Consent Status Values
- `UNKNOWN` - No consent recorded
- `OPT_IN` - Explicit consent given
- `OPT_OUT` - Explicit opt-out
- `SOFT_OPT_IN` - Legitimate interest basis
- `PENDING` - Awaiting confirmation

### Consent Requirements by Channel

| Channel | B2B | B2C |
|---------|-----|-----|
| Cold email | Soft opt-in OK | Explicit opt-in required |
| Warm email | Explicit opt-in | Explicit opt-in |
| Nurture email | Explicit opt-in | Explicit opt-in |
| Phone | Explicit opt-in | Explicit opt-in |
| SMS | Explicit opt-in | Explicit opt-in |
| LinkedIn | Platform rules | Platform rules |
| Retargeting | Cookie consent | Cookie consent |

## Email Compliance

### CAN-SPAM Requirements
- ✅ Clear sender identification
- ✅ Accurate subject lines
- ✅ Physical address included
- ✅ Unsubscribe mechanism
- ✅ Honor opt-outs within 10 days

### GDPR Email Requirements
- ✅ Legal basis documented
- ✅ Purpose limitation
- ✅ Data minimization
- ✅ Right to erasure
- ✅ Right to object

### Deliverability Guardrails

```python
# Limits enforced by DeliverabilityGuard
DAILY_EMAIL_LIMIT_PER_DOMAIN = 50
HOURLY_EMAIL_LIMIT_PER_DOMAIN = 10
MAX_BOUNCE_RATE = 0.05  # 5%
MAX_COMPLAINT_RATE = 0.001  # 0.1%
```

### Domain Strategy
- Separate domains for cold outreach
- SPF/DKIM/DMARC configured
- Gradual warm-up for new domains
- Reputation monitoring

## Data Subject Rights

### Right to Access
- Export lead data via API
- Include all associated signals, actions, outcomes

### Right to Erasure
- Delete lead and all associated data
- Propagate deletion to enrichment providers
- Maintain audit log of deletion

### Right to Object
- Immediate cessation of processing
- Add to suppression list
- Maintain objection record

### Right to Rectification
- Update incorrect data
- Propagate corrections

## Guardrails Implementation

### Consent Guard
```python
class ConsentGuard:
    async def check(self, lead_id, channel):
        # Verify consent before any outreach
        # Block if consent not recorded for required channels
        # Log all consent checks
```

### Deliverability Guard
```python
class DeliverabilityGuard:
    async def check(self, domain, channel):
        # Check daily/hourly limits
        # Check bounce/complaint rates
        # Block if thresholds exceeded
```

### Human Review Guard
```python
# Automatic human review triggers:
- High-value deals (> $10,000)
- Enterprise accounts (> 500 employees)
- Missing contact data with high score
- Compliance edge cases
```

## Audit Trail

### Event Logging
All events are logged with:
- Event ID
- Event type
- Timestamp
- Payload
- Correlation ID
- Provenance
- Consent flags

### Retention
- Event logs: 7 years
- Lead data: 365 days (or until erasure request)
- Consent records: 7 years
- Deliverability metrics: 2 years

## Incident Response

### Data Breach Protocol
1. Identify scope of breach
2. Contain and remediate
3. Notify authorities (72 hours for GDPR)
4. Notify affected individuals
5. Document and review

### Complaint Handling
1. Log complaint
2. Investigate
3. Take corrective action
4. Respond to complainant
5. Update processes

## Vendor Compliance

### BrightData
- Data processing agreement in place
- Compliant data collection methods
- No scraping of private data

### Apollo/Clearbit
- Data processing agreements
- B2B data only
- Opt-out mechanisms

### ClickFunnels
- Data processing agreement
- Consent collection on forms
- Unsubscribe handling

## Best Practices

### Do
- ✅ Always check consent before outreach
- ✅ Honor opt-outs immediately
- ✅ Use legitimate interest only for B2B
- ✅ Maintain accurate records
- ✅ Respect rate limits
- ✅ Monitor deliverability

### Don't
- ❌ Send to opted-out contacts
- ❌ Ignore bounce signals
- ❌ Exceed sending limits
- ❌ Use deceptive subject lines
- ❌ Scrape private data
- ❌ Skip consent for B2C

## Regular Reviews

### Weekly
- Deliverability metrics
- Bounce/complaint rates
- Consent status distribution

### Monthly
- Compliance audit
- Suppression list review
- Vendor compliance check

### Quarterly
- Full data audit
- Process review
- Training updates
