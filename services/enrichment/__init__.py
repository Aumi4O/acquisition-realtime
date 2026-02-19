"""
Enrichment Service - Data enrichment and deduplication
"""
from .service import EnrichmentService
from .enrichers import EnricherRegistry, ApolloEnricher, ClearbitEnricher
from .dedup import DeduplicationEngine, EntityResolver

__all__ = [
    "EnrichmentService",
    "EnricherRegistry",
    "ApolloEnricher",
    "ClearbitEnricher",
    "DeduplicationEngine",
    "EntityResolver",
]
