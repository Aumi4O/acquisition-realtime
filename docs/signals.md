# Signal Taxonomy

## Overview

Signals are the foundation of the acquisition system. They represent buying intent, engagement, or relevant business events that indicate a potential customer.

## Signal Categories

### 1. Intent Signals (External)

High-value signals indicating active buying intent or business changes.

| Signal Type | Source | Confidence | Decay Rate | Best For |
|-------------|--------|------------|------------|----------|
| `vendor_search` | SERP, Reddit, LinkedIn | 0.95 | Fast (7 days) | All B2B offers |
| `demo_request` | Website | 0.95 | Slow (30 days) | All offers |
| `pricing_view` | Website | 0.90 | Medium (14 days) | All offers |
| `job_posting` | LinkedIn, Indeed | 0.65 | Medium (14 days) | B2B offers |
| `funding_announcement` | News, Crunchbase | 0.60 | Slow (30 days) | B2B Luxury, Automation |
| `platform_migration` | Tech detection | 0.60 | Medium (14 days) | B2B Luxury |
| `product_launch` | News, Press | 0.50 | Medium (14 days) | AI Artists, UGC |

### 2. Engagement Signals (First-party)

Signals from direct interactions with our properties.

| Signal Type | Source | Confidence | Decay Rate | Best For |
|-------------|--------|------------|------------|----------|
| `checkout_start` | Shopify, ClickFunnels | 0.85 | Fast (3 days) | B2C, Affiliate |
| `cart_abandon` | Shopify, ClickFunnels | 0.80 | Fast (3 days) | B2C, Affiliate |
| `content_download` | Website | 0.70 | Medium (14 days) | All B2B |
| `website_visit` | Website | 0.40 | Fast (7 days) | All offers |
| `email_reply` | Email | 0.80 | Slow (30 days) | All offers |
| `email_click` | Email | 0.50 | Medium (14 days) | All offers |
| `email_open` | Email | 0.35 | Fast (7 days) | All offers |

### 3. Social Signals

Signals from social media and community platforms.

| Signal Type | Source | Confidence | Decay Rate | Best For |
|-------------|--------|------------|------------|----------|
| `ugc_engagement` | Instagram, TikTok | 0.50 | Medium (14 days) | UGC, B2C |
| `linkedin_post` | LinkedIn | 0.30 | Fast (7 days) | B2B offers |
| `twitter_mention` | Twitter/X | 0.25 | Fast (3 days) | All offers |
| `influencer_collab` | Social platforms | 0.45 | Medium (14 days) | AI Artists, UGC |

### 4. Competitive Signals

Signals related to market and competitor activity.

| Signal Type | Source | Confidence | Decay Rate | Best For |
|-------------|--------|------------|------------|----------|
| `competitor_ad` | Meta Ad Library | 0.30 | Fast (7 days) | UGC, Affiliate |
| `market_trend` | SERP, News | 0.20 | Slow (30 days) | All offers |

## Signal Sources

### BrightData Scrapers

```yaml
Web Scraper API:
  - Job boards (LinkedIn, Indeed, Glassdoor)
  - Company websites
  - News sites
  - Review platforms

SERP API:
  - "Looking for vendor" queries
  - Industry trend searches
  - Competitor monitoring

Browser API:
  - Dynamic job boards
  - SPAs
  - Protected content
```

### First-party Sources

```yaml
Website:
  - Page views (pricing, features)
  - Form submissions
  - Content downloads
  - Demo requests

ClickFunnels:
  - Opt-ins
  - Step completions
  - Purchases
  - Abandonments

Shopify:
  - Cart events
  - Checkout events
  - Customer creation
```

### Third-party Webhooks

```yaml
Enrichment:
  - Apollo signals
  - Clearbit updates

Social:
  - LinkedIn (via approved APIs)
  - Twitter/X (via API)
```

## Signal Scoring

### Confidence Calculation

```python
base_confidence = SIGNAL_WEIGHTS[signal_type]  # 0.0 - 1.0
source_reliability = SOURCE_WEIGHTS[source]     # 0.0 - 1.0
recency_factor = calculate_decay(signal_date)   # 0.1 - 1.0

final_confidence = base_confidence * source_reliability * recency_factor
```

### Recency Decay

```python
def calculate_decay(signal_date, half_life_days=14):
    age_days = (now - signal_date).days
    decay = 0.5 ** (age_days / half_life_days)
    return max(decay, 0.1)  # Minimum 10%
```

### Source Reliability

| Source | Reliability |
|--------|-------------|
| Website (first-party) | 1.0 |
| ClickFunnels | 0.95 |
| Shopify | 0.95 |
| Manual entry | 0.80 |
| BrightData | 0.70 |
| LinkedIn | 0.60 |
| Enrichment | 0.50 |

## Signal Processing Pipeline

```
1. Signal Detected
   │
   ▼
2. Parse & Validate
   │
   ▼
3. Calculate Confidence
   │
   ▼
4. Entity Resolution (Dedup)
   │
   ▼
5. Enrich Data
   │
   ▼
6. Link to Lead
   │
   ▼
7. Update Lead Score
   │
   ▼
8. Trigger Routing (if qualified)
```

## Signal-to-Offer Mapping

### B2B Luxury Ecom
```
High Value:
- vendor_search (ecommerce, shopify)
- job_posting (ecommerce manager, growth)
- platform_migration
- funding_announcement

Medium Value:
- pricing_view
- content_download
- demo_request
```

### AI Fashion Artists
```
High Value:
- job_posting (creative director, art director)
- ugc_engagement (high volume)
- vendor_search (creative, content)

Medium Value:
- influencer_collab
- competitor_ad (creative fatigue)
```

### UGC Robot
```
High Value:
- job_posting (content, ugc, creator)
- ugc_engagement
- vendor_search (ugc, content)

Medium Value:
- competitor_ad
- influencer_collab
```

### Custom Automation
```
High Value:
- job_posting (operations, systems)
- vendor_search (automation, workflow)

Medium Value:
- website_visit (automation pages)
- content_download (automation guides)
```

### Affiliate / B2C
```
High Value:
- checkout_start
- cart_abandon
- pricing_view

Medium Value:
- website_visit
- email_click
- ugc_engagement
```

## Scraper Configurations

### Job Posting Monitor

```python
keywords = [
    "ecommerce manager",
    "head of growth",
    "performance marketing",
    "shopify developer",
    "ugc creator",
    "marketing automation",
    "creative director",
    "operations manager",
]

schedule = "hourly"
sources = ["linkedin", "indeed", "glassdoor"]
```

### Vendor Search Monitor

```python
queries = [
    '"looking for" ecommerce agency',
    '"need help with" shopify store',
    '"recommendations for" marketing automation',
    'site:reddit.com "recommend" ecommerce',
    '"hiring" ugc creators',
]

schedule = "every_30_minutes"
sources = ["google", "reddit", "linkedin"]
```

### Funding News Monitor

```python
industries = ["fashion", "luxury", "ecommerce", "d2c", "retail"]
keywords = ["raises", "funding", "series", "seed round", "investment"]

schedule = "every_2_hours"
sources = ["techcrunch", "crunchbase", "venturebeat"]
```

## Best Practices

### Do
- ✅ Prioritize high-confidence signals
- ✅ Combine multiple signals for scoring
- ✅ Apply recency decay
- ✅ Validate signal data quality
- ✅ Track signal → outcome attribution

### Don't
- ❌ Act on single low-confidence signals
- ❌ Ignore signal recency
- ❌ Over-weight vanity signals
- ❌ Scrape private/protected data
- ❌ Ignore source reliability
