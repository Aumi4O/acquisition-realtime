"""
Acquisition Agent - Offer Configurations
Each offer has its own configuration, scoring rules, and templates
"""
from typing import Dict, Any

# Import offer modules
from .lead_agents_studio import (
    LeadAgentsStudioConfig,
    MedspaScoringEngine,
    TEMPLATES as LAS_TEMPLATES,
    SIGNAL_SOURCES as LAS_SIGNAL_SOURCES,
    BRIGHTDATA_SCRAPERS as LAS_SCRAPERS,
)

# Registry of all offers
OFFERS = {
    "lead_agents_studio": {
        "config": LeadAgentsStudioConfig(),
        "scoring_engine": MedspaScoringEngine(),
        "templates": LAS_TEMPLATES,
        "signal_sources": LAS_SIGNAL_SOURCES,
        "scrapers": LAS_SCRAPERS,
    },
    # Add more offers here as needed
    # "b2b_luxury_ecom": {...},
    # "ai_fashion_artists": {...},
}


def get_offer(offer_id: str) -> Dict[str, Any]:
    """Get offer configuration by ID"""
    return OFFERS.get(offer_id)


def get_all_offers() -> Dict[str, Dict[str, Any]]:
    """Get all offer configurations"""
    return OFFERS
