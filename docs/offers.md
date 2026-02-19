# Offer Routing Rules

## Offers Overview

| Offer | Target | Primary Signals | Primary Channels | Funnel |
|-------|--------|-----------------|------------------|--------|
| B2B Luxury Ecom | Luxury brands, 10-500 employees | Job postings, funding, platform migration | Cold email, LinkedIn | Demo booking |
| AI Fashion Artists | Fashion brands, agencies | Creative hiring, UGC spend | Cold email, LinkedIn DM | Sample pack → Trial |
| UGC Robot | D2C brands, 5-500 employees | UGC hiring, ad spend | Cold email, ClickFunnels | Demo video |
| Custom Automation | Growing SMBs, 20-500 employees | Ops hiring, scaling signals | Cold email, Phone | Audit offer |
| Affiliate Clickfunnel | B2C consumers | Website visits, cart abandon | ClickFunnels, Retargeting | Opt-in → Purchase |
| B2C Luxury Ecom | B2C consumers | UGC engagement, pricing views | ClickFunnels, Nurture | Checkout optimization |

---

## B2B Luxury Ecommerce

### Target ICP
- **Industries**: Fashion, luxury, jewelry, watches, beauty, cosmetics
- **Company Size**: 10-500 employees
- **Revenue**: $1M - $100M
- **Geography**: US, UK, Germany, France, Italy, Canada
- **Platforms**: Shopify, Shopify Plus, Magento, BigCommerce
- **Roles**: Head of Ecommerce, Growth Manager, CMO, VP Marketing

### Signals
| Signal | Weight | Description |
|--------|--------|-------------|
| Job posting (ecom/growth) | High | Hiring indicates growth/investment |
| Platform migration | High | Active project, budget allocated |
| Funding announcement | High | Capital for growth initiatives |
| Vendor search | Very High | Active buying intent |
| Website visit (pricing) | High | Direct interest |

### Routing Rules
```
IF brand = luxury AND hiring growth AND platform = Shopify
  → B2B Luxury Ecom offer
  → Demo funnel
  → Email cold + LinkedIn
```

### Message Strategy
- **Tier 1**: Direct, case study, book demo CTA
- **Tier 2**: Consultative, learn more CTA
- **Tier 3**: Educational, download guide CTA

---

## AI Fashion Artists

### Target ICP
- **Industries**: Fashion, apparel, retail, advertising, creative agencies
- **Company Size**: 5-1000 employees
- **Revenue**: $500K+
- **Roles**: Creative Director, Art Director, Marketing Manager, Brand Manager

### Signals
| Signal | Weight | Description |
|--------|--------|-------------|
| Creative hiring | High | Need for creative resources |
| UGC/creator spending | High | Budget for content |
| New campaign launch | Medium | Timing opportunity |
| Ad creative fatigue | High | Need fresh content |

### Routing Rules
```
IF industry = fashion AND (creative_hiring OR ugc_spend)
  → AI Fashion Artists offer
  → Trial funnel
  → Email cold + LinkedIn DM
```

### Message Strategy
- **Tone**: Creative, inspiring
- **Proof**: Portfolio, before/after, client work
- **CTA**: View samples, get sample pack

---

## UGC Robot

### Target ICP
- **Industries**: E-commerce, retail, fashion, beauty, food, D2C
- **Company Size**: 5-500 employees
- **Revenue**: $500K - $50M
- **Geography**: US, UK, Canada, Australia
- **Roles**: Marketing Manager, Social Media Manager, Content Manager

### Signals
| Signal | Weight | Description |
|--------|--------|-------------|
| UGC engagement | High | Already investing in UGC |
| Creator hiring | High | Need for content |
| Competitor ads | Medium | Competitive pressure |
| Ad spend increase | High | Budget available |

### Routing Rules
```
IF brand = d2c AND (ugc_engagement OR creator_hiring)
  → UGC Robot offer
  → Demo funnel
  → Email cold + ClickFunnels
```

### Message Strategy
- **Tone**: Results-focused
- **Proof**: Engagement stats, cost savings, examples
- **CTA**: See demo, try free

---

## Custom Automation

### Target ICP
- **Industries**: E-commerce, retail, SaaS, technology, logistics
- **Company Size**: 20-500 employees
- **Revenue**: $2M - $100M
- **Roles**: Operations Manager, COO, Process Manager, IT Manager

### Signals
| Signal | Weight | Description |
|--------|--------|-------------|
| Ops hiring | High | Scaling operations |
| Vendor search (automation) | Very High | Active buying |
| Support overload signals | High | Pain point |
| Process bottleneck mentions | High | Problem awareness |

### Routing Rules
```
IF company_size > 20 AND (ops_hiring OR automation_search)
  → Custom Automation offer
  → Audit funnel
  → Email cold + Phone (if qualified)
```

### Message Strategy
- **Tone**: Professional, consultative
- **Proof**: ROI calculator, case studies
- **CTA**: Schedule audit, get assessment

---

## Affiliate Clickfunnel

### Target ICP
- **Audience**: B2C consumers
- **Geography**: US, UK, Canada, Australia
- **Interests**: Varies by offer

### Signals
| Signal | Weight | Description |
|--------|--------|-------------|
| Landing page visit | Medium | Interest |
| Content engagement | Medium | Warming up |
| Cart abandon | High | Purchase intent |
| Email engagement | Medium | Relationship building |

### Routing Rules
```
IF source = affiliate_traffic
  → Affiliate Clickfunnel
  → Opt-in funnel
  → ClickFunnels + Retargeting
```

### Funnel Steps
1. Landing page (opt-in)
2. Value content
3. Offer presentation
4. Checkout
5. Upsell sequence

---

## B2C Luxury Ecommerce

### Target ICP
- **Audience**: Luxury consumers
- **Geography**: US, UK, Germany, France
- **Behavior**: High engagement, repeat visits

### Signals
| Signal | Weight | Description |
|--------|--------|-------------|
| Pricing view | High | Purchase consideration |
| Cart abandon | Very High | Purchase intent |
| UGC engagement | Medium | Brand affinity |
| Repeat visits | High | Strong interest |

### Routing Rules
```
IF visitor = b2c AND (pricing_view OR cart_abandon)
  → B2C Luxury Ecom
  → Checkout funnel
  → Retargeting + Nurture email
```

### Funnel Steps
1. UGC ad / Retargeting
2. Product page
3. Cart recovery
4. Checkout optimization
5. Post-purchase upsell

---

## Routing Priority

When a lead matches multiple offers, priority order:

1. **Explicit intent** (vendor search, demo request)
2. **Highest fit score**
3. **Offer priority** (configurable)
4. **Most recent signal**

## Channel Selection

| Tier | Max Channels | Primary | Fallback |
|------|--------------|---------|----------|
| Tier 1 (Hot) | 3 | Email cold, LinkedIn, Phone | Retargeting |
| Tier 2 (Warm) | 2 | Email cold, LinkedIn | ClickFunnel |
| Tier 3 (Cold) | 1 | Email nurture | Retargeting |
| Tier 4 | 1 | Retargeting only | None |

## Consent Requirements

| Channel | Consent Required | Legal Basis |
|---------|-----------------|-------------|
| Email Cold | No | Legitimate interest |
| Email Warm | Yes | Consent |
| Email Nurture | Yes | Consent |
| LinkedIn | No | Platform ToS |
| Phone | Yes | Consent |
| ClickFunnel | Yes | Consent (on entry) |
| Retargeting | Yes | Cookie consent |
