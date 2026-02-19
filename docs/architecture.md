# Customer Acquisition Super Agent - Architecture

## Overview

The Acquisition Agent is an event-driven customer acquisition system designed to generate qualified pipeline and sales across multiple offers. It operates as a unified "Acquisition Brain" for a multi-offer portfolio.

## Core Principles

1. **Event-driven**: All operations flow through events
2. **Unified Brain**: Single system managing all offers
3. **Measurable**: Full attribution from signal → revenue
4. **LLM as Module**: AI assists decisions, doesn't control system
5. **Compliance Built-in**: Consent and legal basis tracked at data layer
6. **Human-in-loop**: High-value/high-risk decisions require approval
7. **Observable**: Full tracing and logging

## System Layers

```
┌─────────────────────────────────────────────────────────────────┐
│                    Layer A: Signal Discovery                      │
│  BrightData Scrapers │ Webhooks │ First-party Events             │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                  Layer B: Enrichment & Dedup                      │
│  Apollo/Clearbit │ Entity Resolution │ Fit Scoring               │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Layer C: Acquisition Brain                      │
│  Offer Routing │ Channel Selection │ Message Strategy             │
│  Risk/Compliance Guardrails │ Human Review Queue                  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Layer D: Execution                            │
│  Email Sequences │ LinkedIn │ ClickFunnels │ Calls                │
│  Deliverability Guards │ Consent Checks                           │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                Layer E: Analytics & Experiments                   │
│  Attribution │ A/B Testing │ KPI Dashboards │ Reliability         │
└─────────────────────────────────────────────────────────────────┘
```

## Services

### 1. Ingestion Service (Port 8000)
- Receives webhooks from BrightData, ClickFunnels, Shopify
- Parses signals from various sources
- Publishes `signal.created` events

### 2. Enrichment Service (Port 8001)
- Enriches leads with Apollo/Clearbit data
- Deduplicates and resolves entities
- Creates/updates leads, people, companies

### 3. Scoring Service (Port 8002)
- Calculates ICP fit scores
- Evaluates intent signals
- Assigns qualification tiers

### 4. Router Service (Port 8003)
- Routes leads to offers
- Selects channels and funnels
- Generates message strategies

### 5. Outreach Service (Port 8004)
- Executes email campaigns
- Manages deliverability
- Tracks engagement

### 6. Funnels Service (Port 8005)
- Integrates with ClickFunnels
- Manages funnel entry
- Tracks conversions

### 7. Analytics Service (Port 8006)
- Collects metrics
- Calculates KPIs
- Manages experiments

## Event Flow

```
Signal Created
     │
     ▼
Signal Enriched ──► Lead Created/Updated
     │
     ▼
Lead Scored ──► Lead Qualified
     │
     ▼
Offer Routed ──► Outreach Scheduled
     │
     ▼
Outreach Sent ──► Outreach Opened/Clicked/Replied
     │
     ▼
Meeting Booked ──► Deal Won ──► Revenue Recorded
```

## Event Streams (Redis)

- `acquisition:signals` - Signal events
- `acquisition:leads` - Lead lifecycle events
- `acquisition:scoring` - Scoring events
- `acquisition:routing` - Routing decisions
- `acquisition:outreach` - Outreach execution
- `acquisition:funnels` - Funnel events
- `acquisition:outcomes` - Business outcomes
- `acquisition:analytics` - System events
- `acquisition:dlq` - Dead letter queue

## Database Schema

### Core Entities
- **companies** - Company/organization data
- **people** - Individual contacts
- **leads** - Unified lead records
- **signals** - Buying signals

### Operations
- **actions** - Outreach actions
- **outcomes** - Business outcomes
- **experiments** - A/B tests

### System
- **event_logs** - Event audit trail
- **deliverability_metrics** - Email health

## Scoring System

### Tier 1: Hard Rules (ICP Match)
- Industry match
- Company size
- Role/seniority
- Geography
- Platform/tech stack

### Tier 2: Signal Strength
- Signal count
- Signal recency
- Source reliability

### Tier 3: LLM-Assisted (Future)
- Pain clarity
- Offer fit
- Personalization quality

### Qualification Tiers
- **Tier 1 (Hot)**: Score ≥ 70, immediate action
- **Tier 2 (Warm)**: Score ≥ 50, nurture + outreach
- **Tier 3 (Cold)**: Score ≥ 30, nurture only
- **Tier 4 (Unqualified)**: Score < 30, no action

## Guardrails

### Deliverability
- Daily/hourly sending limits
- Bounce rate monitoring
- Complaint rate tracking
- Domain reputation

### Consent
- Opt-in status by channel
- Legal basis tracking
- Unsubscribe handling

### Human Review
- High-value deals
- Enterprise accounts
- Edge cases

## Deployment

### Development
```bash
cd infra
docker-compose up -d
```

### Production
- Kubernetes deployment (Terraform configs in `/infra/terraform`)
- Horizontal scaling via consumer groups
- Redis Cluster for high availability
- PostgreSQL with read replicas

## Monitoring

### Metrics
- Signals/day
- Leads/day
- Qualified leads/day
- Outreach sent/delivered/opened/replied
- Meetings booked
- Revenue

### Alerts
- Deliverability degradation
- High bounce/complaint rates
- Service health
- Pipeline velocity changes
