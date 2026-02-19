"""
Lead Agents Studio - Offer Configuration
AI Video Ads + AI Follow-Up for Aesthetic Clinics
"""
from dataclasses import dataclass, field
from typing import List, Dict, Any

from shared.schemas.entities import OfferType, ChannelType


@dataclass
class LeadAgentsStudioConfig:
    """Configuration for Lead Agents Studio offer"""
    
    # Offer basics
    offer_id: str = "lead_agents_studio"
    offer_name: str = "Lead Agents Studio"
    offer_type: OfferType = OfferType.CUSTOM_AUTOMATION
    
    # Pricing
    setup_price: float = 5000.0
    monthly_managed: float = 500.0
    
    # Value proposition
    headline: str = "AI Video Ads + AI Follow-Up That Books Consults"
    pain_points: List[str] = field(default_factory=lambda: [
        "Ads get tired, CPL rises, filming is slow and expensive",
        "Leads come in but admin is busy or it's after hours",
        "Leads message the next clinic and book whoever replies first",
        "Creative fatigue kills campaigns",
        "Missed calls = missed revenue",
    ])
    
    # Target industries
    target_industries: List[str] = field(default_factory=lambda: [
        "Medical Spa",
        "Medspa",
        "Med Spa",
        "Aesthetic Clinic",
        "Cosmetic Clinic",
        "Plastic Surgery",
        "Cosmetic Surgery",
        "Dermatology",
        "Aesthetics",
        "Beauty Clinic",
        "Skin Clinic",
        "Laser Clinic",
        "Anti-aging Clinic",
        "Wellness Spa",
        "Cosmetic Dermatology",
    ])
    
    # Target services (what they offer)
    target_services: List[str] = field(default_factory=lambda: [
        "Botox",
        "Fillers",
        "Injectables",
        "Laser treatments",
        "Body contouring",
        "CoolSculpting",
        "Microneedling",
        "Chemical peels",
        "PRP",
        "Hydrafacial",
        "IPL",
        "Laser hair removal",
        "Skin tightening",
        "Fat reduction",
        "Kybella",
        "Lip fillers",
        "Facelift",
        "Rhinoplasty",
        "Breast augmentation",
        "Liposuction",
        "Tummy tuck",
        "Eyelid surgery",
        "Mommy makeover",
    ])
    
    # Target geos
    target_countries: List[str] = field(default_factory=lambda: [
        "United States",
        "United Kingdom",
        "Canada",
        "Australia",
    ])
    
    # Top US metros for medspas
    target_metros_us: List[str] = field(default_factory=lambda: [
        "Los Angeles",
        "Miami",
        "New York",
        "Houston",
        "Dallas",
        "Phoenix",
        "San Diego",
        "Las Vegas",
        "Atlanta",
        "Denver",
        "Scottsdale",
        "Beverly Hills",
        "Newport Beach",
        "Boca Raton",
        "Tampa",
        "Austin",
        "San Francisco",
        "Chicago",
        "Seattle",
        "Boston",
    ])
    
    # Success indicators (we want successful clinics, not struggling)
    success_signals: Dict[str, int] = field(default_factory=lambda: {
        "multiple_locations": 20,
        "hiring_staff": 15,
        "running_meta_ads": 25,  # Strong signal - they spend on ads
        "google_reviews_50_plus": 15,
        "google_rating_4_plus": 10,
        "active_instagram_10k_plus": 15,
        "premium_website": 10,
        "offers_high_ticket_services": 15,
    })
    
    # Disqualification signals (struggling or not a fit)
    disqualify_signals: List[str] = field(default_factory=lambda: [
        "closed_permanently",
        "google_rating_below_3",
        "no_website",
        "inactive_social_6_months",
        "franchise_corporate",  # Need to talk to corporate, not franchisee
    ])
    
    # Target roles
    target_roles: List[str] = field(default_factory=lambda: [
        "Owner",
        "Founder",
        "CEO",
        "Medical Director",
        "Practice Manager",
        "Office Manager",
        "Marketing Director",
        "Director of Operations",
        "Managing Partner",
        "Chief Medical Officer",
    ])
    
    # Channels
    primary_channels: List[ChannelType] = field(default_factory=lambda: [
        ChannelType.EMAIL_COLD,
    ])
    
    fallback_channels: List[ChannelType] = field(default_factory=lambda: [
        ChannelType.LINKEDIN,
        ChannelType.FUNNEL,
    ])
    
    # Minimum score to reach out
    min_score_for_outreach: float = 60.0
    
    # Tags for Mailgun
    mailgun_tags: List[str] = field(default_factory=lambda: [
        "lead-agents-studio",
        "medspa",
        "aesthetic-clinic",
    ])


# Signal sources configuration
SIGNAL_SOURCES = {
    # Job postings = growing clinic
    "job_postings": {
        "enabled": True,
        "keywords": [
            "medspa hiring",
            "medical spa hiring",
            "aesthetic clinic hiring",
            "cosmetic clinic hiring",
            "injector hiring",
            "aesthetician hiring",
            "plastic surgery hiring",
            "medspa receptionist",
            "medspa patient coordinator",
            "aesthetic nurse",
            "cosmetic nurse injector",
        ],
        "sources": ["indeed", "linkedin", "ziprecruiter"],
        "score_boost": 15,
    },
    
    # Meta Ad Library = actively spending on ads
    "meta_ads": {
        "enabled": True,
        "keywords": [
            "medspa",
            "botox",
            "fillers",
            "coolsculpting",
            "laser treatment",
            "aesthetic clinic",
            "cosmetic surgery",
            "plastic surgery",
            "body contouring",
            "hydrafacial",
        ],
        "ad_types": ["video", "image"],
        "min_ads_running": 2,  # At least 2 active ads = serious advertiser
        "score_boost": 25,
    },
    
    # Google Maps/Places = find clinics with good reviews
    "google_places": {
        "enabled": True,
        "search_terms": [
            "medspa near me",
            "medical spa",
            "botox clinic",
            "cosmetic clinic",
            "aesthetic clinic",
            "plastic surgeon",
            "cosmetic dermatologist",
        ],
        "min_rating": 4.0,
        "min_reviews": 30,
        "score_boost": 10,
    },
    
    # Instagram = active marketing presence
    "instagram": {
        "enabled": True,
        "hashtags": [
            "#medspa",
            "#medicalspa",
            "#aestheticnurse",
            "#botoxclinic",
            "#cosmeticclinic",
            "#injectables",
            "#fillers",
        ],
        "min_followers": 5000,
        "min_posts_last_30_days": 4,
        "score_boost": 15,
    },
    
    # Website technology = can afford tools
    "tech_stack": {
        "enabled": True,
        "positive_signals": [
            "booking_software",  # Vagaro, Zenoti, Boulevard, etc.
            "crm_software",      # HubSpot, Salesforce
            "email_marketing",   # Klaviyo, Mailchimp
            "chat_widget",       # Intercom, Drift
            "facebook_pixel",    # Running ads
            "google_analytics",  # Tracking
        ],
        "score_per_signal": 5,
    },
}


# BrightData scraper configurations
BRIGHTDATA_SCRAPERS = {
    "medspa_job_postings": {
        "type": "web_scraper",
        "target": "indeed",
        "config": {
            "search_query": "medspa OR medical spa OR aesthetic clinic",
            "location": "United States",
            "job_type": "all",
            "date_posted": "7days",
        },
        "schedule": "daily",
    },
    
    "meta_ad_library": {
        "type": "browser",
        "target": "facebook_ad_library",
        "config": {
            "search_terms": [
                "medspa",
                "botox",
                "fillers", 
                "coolsculpting",
                "aesthetic clinic",
            ],
            "country": "US",
            "ad_type": "all",
            "active_status": "active",
        },
        "schedule": "weekly",
    },
    
    "google_maps_medspas": {
        "type": "serp",
        "target": "google_maps",
        "config": {
            "queries": [
                "medspa Los Angeles",
                "medspa Miami",
                "medspa New York",
                "medspa Houston",
                "medspa Dallas",
                "medspa Phoenix",
                "medspa Scottsdale",
                "medspa Beverly Hills",
                "medspa Boca Raton",
                "medspa San Diego",
                "medical spa Las Vegas",
                "medical spa Atlanta",
                "medical spa Denver",
                "medical spa Austin",
                "medical spa Tampa",
                "cosmetic clinic Chicago",
                "aesthetic clinic Seattle",
                "plastic surgeon Boston",
            ],
            "results_per_query": 20,
        },
        "schedule": "weekly",
    },
    
    "instagram_medspa_accounts": {
        "type": "web_scraper",
        "target": "instagram",
        "config": {
            "hashtags": ["medspa", "medicalspa", "aestheticclinic"],
            "account_type": "business",
            "min_followers": 5000,
        },
        "schedule": "weekly",
    },
}
