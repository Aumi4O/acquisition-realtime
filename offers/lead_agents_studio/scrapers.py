"""
Lead Agents Studio - BrightData Scraper Configurations
Ready-to-use scraper jobs for finding medspa leads
"""
from typing import Dict, Any, List
from dataclasses import dataclass


@dataclass 
class ScraperJob:
    """BrightData scraper job configuration"""
    id: str
    name: str
    scraper_type: str  # "web_scraper", "serp", "browser"
    target: str
    config: Dict[str, Any]
    schedule: str  # "daily", "weekly", "manual"
    priority: int = 1
    score_boost: int = 0


# ============== META AD LIBRARY SCRAPER ==============
# Highest intent signal: clinics actively spending on ads

META_AD_LIBRARY_SCRAPER = ScraperJob(
    id="medspa_meta_ads",
    name="Medspa Meta Ad Library",
    scraper_type="browser",
    target="https://www.facebook.com/ads/library",
    config={
        "search_queries": [
            "medspa",
            "medical spa", 
            "botox clinic",
            "filler injections",
            "coolsculpting",
            "aesthetic clinic",
            "cosmetic clinic",
            "hydrafacial",
            "laser skin",
            "body contouring",
            "med spa specials",
            "botox specials",
            "lip filler",
        ],
        "filters": {
            "country": "US",
            "ad_type": "all",
            "active_status": "active",
            "media_type": "video",  # Prioritize video ads (our target)
        },
        "extract_fields": [
            "page_name",
            "page_id", 
            "ad_creative_body",
            "ad_creative_link_title",
            "ad_delivery_start_time",
            "ad_snapshot_url",
            "page_profile_uri",
            "publisher_platforms",
        ],
        "max_results_per_query": 50,
    },
    schedule="weekly",
    priority=1,
    score_boost=25,
)


# ============== GOOGLE MAPS SCRAPER ==============
# Find clinics with good reviews in target metros

GOOGLE_MAPS_QUERIES = [
    # Top US markets
    ("medspa Los Angeles", "Los Angeles, CA"),
    ("medspa Beverly Hills", "Beverly Hills, CA"),
    ("medspa Miami", "Miami, FL"),
    ("medspa Boca Raton", "Boca Raton, FL"),
    ("medspa New York", "New York, NY"),
    ("medspa Manhattan", "New York, NY"),
    ("medspa Houston", "Houston, TX"),
    ("medspa Dallas", "Dallas, TX"),
    ("medspa Scottsdale", "Scottsdale, AZ"),
    ("medspa Phoenix", "Phoenix, AZ"),
    ("medspa San Diego", "San Diego, CA"),
    ("medspa Newport Beach", "Newport Beach, CA"),
    ("medspa Las Vegas", "Las Vegas, NV"),
    ("medspa Atlanta", "Atlanta, GA"),
    ("medspa Denver", "Denver, CO"),
    ("medspa Austin", "Austin, TX"),
    ("medspa Tampa", "Tampa, FL"),
    ("medspa Chicago", "Chicago, IL"),
    ("medspa Seattle", "Seattle, WA"),
    ("medspa Boston", "Boston, MA"),
    ("medspa San Francisco", "San Francisco, CA"),
    # Service-specific searches
    ("botox clinic Los Angeles", "Los Angeles, CA"),
    ("botox clinic Miami", "Miami, FL"),
    ("cosmetic clinic Beverly Hills", "Beverly Hills, CA"),
    ("aesthetic clinic Scottsdale", "Scottsdale, AZ"),
    ("laser clinic Dallas", "Dallas, TX"),
    ("plastic surgeon Houston", "Houston, TX"),
]

GOOGLE_MAPS_SCRAPER = ScraperJob(
    id="medspa_google_maps",
    name="Medspa Google Maps",
    scraper_type="serp",
    target="google_maps",
    config={
        "queries": [q[0] for q in GOOGLE_MAPS_QUERIES],
        "locations": [q[1] for q in GOOGLE_MAPS_QUERIES],
        "results_per_query": 20,
        "extract_fields": [
            "name",
            "address",
            "phone",
            "website",
            "rating",
            "reviews_count",
            "place_id",
            "category",
            "hours",
            "latitude",
            "longitude",
        ],
        "filters": {
            "min_rating": 3.5,  # Filter out low-rated
            "min_reviews": 10,  # Need some social proof
        },
    },
    schedule="weekly",
    priority=2,
    score_boost=10,
)


# ============== JOB POSTING SCRAPER ==============
# Growing clinics are hiring

JOB_POSTING_SCRAPER = ScraperJob(
    id="medspa_job_postings",
    name="Medspa Job Postings",
    scraper_type="web_scraper",
    target="indeed",
    config={
        "search_queries": [
            "medspa",
            "medical spa",
            "aesthetic clinic",
            "cosmetic clinic",
            "aesthetic nurse",
            "cosmetic nurse injector",
            "medspa receptionist",
            "patient coordinator medspa",
            "aesthetician medical spa",
            "laser technician",
            "injector RN",
            "medspa manager",
        ],
        "locations": [
            "Los Angeles, CA",
            "Miami, FL",
            "New York, NY",
            "Houston, TX",
            "Dallas, TX",
            "Phoenix, AZ",
            "San Diego, CA",
            "Las Vegas, NV",
            "Atlanta, GA",
            "Denver, CO",
            "Austin, TX",
            "Tampa, FL",
            "Chicago, IL",
        ],
        "filters": {
            "date_posted": "14days",  # Recent postings
            "job_type": "all",
        },
        "extract_fields": [
            "job_title",
            "company_name",
            "company_url",
            "location",
            "job_description",
            "date_posted",
            "salary_info",
        ],
    },
    schedule="daily",
    priority=1,
    score_boost=15,
)


# ============== INSTAGRAM SCRAPER ==============
# Active marketing presence

INSTAGRAM_SCRAPER = ScraperJob(
    id="medspa_instagram",
    name="Medspa Instagram Accounts",
    scraper_type="web_scraper", 
    target="instagram",
    config={
        "search_hashtags": [
            "medspa",
            "medicalspa",
            "medspas",
            "aestheticclinic",
            "cosmeticclinic",
            "botoxclinic",
            "medspalifeestyle",
            "medicalesthetics",
            "aestheticnurse",
        ],
        "search_locations": [
            "Los Angeles",
            "Miami",
            "Beverly Hills",
            "Scottsdale",
            "New York",
            "Dallas",
            "Houston",
        ],
        "filters": {
            "account_type": "business",
            "min_followers": 3000,
            "min_posts": 50,
            "verified": False,  # Verified are usually big brands
        },
        "extract_fields": [
            "username",
            "full_name",
            "bio",
            "followers_count",
            "following_count",
            "posts_count",
            "website",
            "email",  # Sometimes in bio
            "phone",  # Sometimes in bio
            "is_business",
            "category",
            "recent_posts",
        ],
    },
    schedule="weekly",
    priority=3,
    score_boost=15,
)


# ============== WEBSITE TECH STACK SCRAPER ==============
# Enrich with technology data

TECH_STACK_SCRAPER = ScraperJob(
    id="medspa_tech_stack",
    name="Medspa Website Tech Stack",
    scraper_type="browser",
    target="builtwith_alternative",
    config={
        "check_for": [
            # Booking software
            "vagaro",
            "zenoti",
            "boulevard",
            "mindbody",
            "acuity",
            "calendly",
            "jane app",
            # CRM
            "hubspot",
            "salesforce",
            "zoho",
            # Email marketing
            "klaviyo",
            "mailchimp",
            "constant contact",
            # Chat
            "intercom",
            "drift",
            "zendesk",
            "freshdesk",
            # Analytics
            "google analytics",
            "google tag manager",
            "facebook pixel",
            "hotjar",
            # Ecommerce
            "shopify",
            "woocommerce",
            "square",
        ],
    },
    schedule="on_demand",  # Run when we have a domain
    priority=4,
    score_boost=5,
)


# ============== COMBINED SCRAPER PIPELINE ==============

ALL_SCRAPERS = [
    META_AD_LIBRARY_SCRAPER,
    GOOGLE_MAPS_SCRAPER,
    JOB_POSTING_SCRAPER,
    INSTAGRAM_SCRAPER,
    TECH_STACK_SCRAPER,
]


def get_scraper_by_id(scraper_id: str) -> ScraperJob:
    """Get scraper configuration by ID"""
    for scraper in ALL_SCRAPERS:
        if scraper.id == scraper_id:
            return scraper
    return None


def get_scrapers_by_schedule(schedule: str) -> List[ScraperJob]:
    """Get all scrapers for a given schedule"""
    return [s for s in ALL_SCRAPERS if s.schedule == schedule]


def get_brightdata_payload(scraper: ScraperJob) -> Dict[str, Any]:
    """Convert scraper config to BrightData API payload"""
    
    if scraper.scraper_type == "serp":
        return {
            "zone": "serp",
            "url": f"https://www.google.com/maps/search/{scraper.config['queries'][0]}",
            "format": "json",
            **scraper.config,
        }
    
    elif scraper.scraper_type == "web_scraper":
        return {
            "zone": "web_scraper",
            "target": scraper.target,
            **scraper.config,
        }
    
    elif scraper.scraper_type == "browser":
        return {
            "zone": "browser",
            "url": scraper.target,
            **scraper.config,
        }
    
    return scraper.config
