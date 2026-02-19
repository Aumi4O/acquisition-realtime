"""
Ingestion Service - Signal Discovery Layer
Handles incoming webhooks and scraper results from BrightData and other sources
"""
from .service import IngestionService
from .webhooks import WebhookRouter
from .brightdata import BrightDataClient, BrightDataWebhookHandler
from .parsers import SignalParser, SignalParserRegistry

__all__ = [
    "IngestionService",
    "WebhookRouter",
    "BrightDataClient",
    "BrightDataWebhookHandler",
    "SignalParser",
    "SignalParserRegistry",
]
