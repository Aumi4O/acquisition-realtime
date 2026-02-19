"""
Lead Agents Studio Offer Configuration
AI Video Ads + AI Follow-Up for Aesthetic Clinics
"""
from .config import (
    LeadAgentsStudioConfig,
    SIGNAL_SOURCES,
    BRIGHTDATA_SCRAPERS,
)
from .scoring import MedspaScoringEngine, MedspaScore
from .templates import (
    TEMPLATES,
    get_template,
    get_sequence,
    select_sequence,
    personalize_template,
)

__all__ = [
    "LeadAgentsStudioConfig",
    "SIGNAL_SOURCES",
    "BRIGHTDATA_SCRAPERS",
    "MedspaScoringEngine",
    "MedspaScore",
    "TEMPLATES",
    "get_template",
    "get_sequence",
    "select_sequence",
    "personalize_template",
]
