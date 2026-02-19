# Customer Acquisition Super Agent

An event-driven customer acquisition system for multi-offer portfolios. Generates qualified pipeline and sales across B2B and B2C offers through intelligent signal discovery, lead scoring, and automated outreach.

## Features

- **Event-driven architecture** - All operations flow through Redis Streams
- **Multi-offer routing** - Single brain managing 6+ offer types
- **Real-time signal discovery** - BrightData integration for web scraping
- **Intelligent scoring** - Rule-based ICP matching with ML-ready architecture
- **Deliverability protection** - Built-in guardrails for email health
- **Compliance by design** - Consent and legal basis tracking
- **Full observability** - Tracing, metrics, and dashboards

## Offers Supported

| Offer | Type | Target |
|-------|------|--------|
| B2B Luxury Ecom | B2B | Luxury brands, 10-500 employees |
| AI Fashion Artists | B2B | Fashion brands, creative agencies |
| UGC Robot | B2B | D2C brands, content teams |
| Custom Automation | B2B | Growing SMBs |
| Affiliate Clickfunnel | B2C | Consumers |
| B2C Luxury Ecom | B2C | Luxury consumers |

## Architecture

```
Signal Discovery → Enrichment → Scoring → Routing → Outreach → Analytics
     │                │           │          │          │          │
     └────────────────┴───────────┴──────────┴──────────┴──────────┘
                              Event Bus (Redis Streams)
```

## Quick Start

### Prerequisites

- Docker & Docker Compose
- Python 3.11+
- PostgreSQL 15+
- Redis 7+

### Development Setup

1. Clone and setup environment:

```bash
cd acquisition-agent
cp .env.example .env
# Edit .env with your API keys
```

2. Start infrastructure:

```bash
cd infra
docker-compose up -d postgres redis
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Run services:

```bash
# Terminal 1 - Ingestion
python -m services.ingestion.service

# Terminal 2 - Enrichment
python -m services.enrichment.service

# Terminal 3 - Scoring
python -m services.scoring.service

# Terminal 4 - Router
python -m services.router.service

# Terminal 5 - Outreach
python -m services.outreach.service

# Terminal 6 - Funnels
python -m services.funnels.service

# Terminal 7 - Analytics
python -m services.analytics.service
```

### Docker Deployment

```bash
cd infra
docker-compose up -d
```

## API Endpoints

### Ingestion (Port 8000)
- `POST /webhooks/brightdata` - BrightData webhook
- `POST /webhooks/clickfunnels` - ClickFunnels webhook
- `POST /webhooks/shopify` - Shopify webhook
- `POST /signals/manual` - Manual signal ingestion

### Enrichment (Port 8001)
- `POST /enrich/person` - Enrich person by email
- `POST /enrich/company` - Enrich company by domain

### Scoring (Port 8002)
- `POST /score/{lead_id}` - Score a lead
- `GET /scores/{lead_id}` - Get scoring history

### Router (Port 8003)
- `GET /rules` - Get all routing rules
- `GET /rules/{offer_type}` - Get offer routing rules
- `POST /route/{lead_id}` - Manually route a lead

### Outreach (Port 8004)
- `GET /templates` - List email templates
- `GET /templates/{id}/preview` - Preview template
- `POST /send/{lead_id}` - Send to lead
- `GET /actions/{lead_id}` - Get outreach history

### Funnels (Port 8005)
- `GET /funnels` - List funnels
- `POST /funnels/{id}/enter` - Enter lead into funnel
- `POST /webhooks/clickfunnels` - ClickFunnels webhook

### Analytics (Port 8006)
- `GET /dashboard` - Main dashboard
- `GET /dashboard/signals` - Signals metrics
- `GET /dashboard/leads` - Leads metrics
- `GET /dashboard/outreach` - Outreach metrics
- `GET /experiments` - List experiments
- `POST /experiments` - Create experiment

## Configuration

Key environment variables:

```bash
# Database
DATABASE_URL=postgresql://user:pass@host:5432/db

# Redis
REDIS_URL=redis://host:6379

# BrightData
BRIGHTDATA_API_KEY=your_key
BRIGHTDATA_ZONE=your_zone

# Enrichment
APOLLO_API_KEY=your_key

# Email
SMTP_HOST=smtp.example.com
EMAIL_FROM_ADDRESS=outreach@example.com

# Limits
DAILY_EMAIL_LIMIT_PER_DOMAIN=50
MAX_BOUNCE_RATE=0.05
```

## Project Structure

```
acquisition-agent/
├── services/
│   ├── ingestion/      # Signal discovery
│   ├── enrichment/     # Data enrichment & dedup
│   ├── scoring/        # Lead qualification
│   ├── router/         # Offer & channel routing
│   ├── outreach/       # Email execution
│   ├── funnels/        # ClickFunnels integration
│   └── analytics/      # Metrics & experiments
├── shared/
│   ├── schemas/        # Data models
│   ├── events/         # Event bus
│   └── utils/          # Config, logging, tracing
├── infra/
│   ├── docker-compose.yml
│   ├── Dockerfile
│   └── init.sql
├── docs/
│   ├── architecture.md
│   ├── offers.md
│   ├── compliance.md
│   └── signals.md
├── requirements.txt
└── .env.example
```

## Documentation

- [Architecture](docs/architecture.md) - System design and event flow
- [Offers](docs/offers.md) - Offer routing rules and ICP definitions
- [Compliance](docs/compliance.md) - Data protection and guardrails
- [Signals](docs/signals.md) - Signal taxonomy and scoring

## MVP Roadmap

### MVP (Week 1-2)
- [x] Event bus (Redis Streams)
- [x] BrightData webhook ingestion
- [x] Deduplication + enrichment
- [x] Rule-based scoring
- [x] Single-channel outreach (email)
- [x] Basic dashboard

### V1 (Week 3-4)
- [ ] Multi-offer routing
- [ ] Multi-channel (email + ClickFunnels + retargeting)
- [ ] A/B testing engine
- [ ] Human-in-loop UI
- [ ] Full tracing

### V2 (Month 2-3)
- [ ] Voice calling (Twilio)
- [ ] ML scoring
- [ ] Auto-experimentation
- [ ] AI visitor detection

## License

Proprietary - All rights reserved
