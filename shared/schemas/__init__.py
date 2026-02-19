"""
Shared schemas for Acquisition Agent
"""
from .events import (
    EventType,
    SignalSource,
    ConsentStatus,
    ConsentFlags,
    Provenance,
    AcquisitionEvent,
    EventBatch,
)

from .entities import (
    OfferType,
    LeadStatus,
    SignalType,
    ChannelType,
    QualificationTier,
    Company,
    Person,
    Signal,
    Lead,
    FitScore,
    Offer,
    Action,
    Outcome,
    Experiment,
)

from .database import (
    Base,
    CompanyDB,
    PersonDB,
    SignalDB,
    LeadDB,
    FitScoreDB,
    OfferDB,
    ActionDB,
    OutcomeDB,
    ExperimentDB,
    TagDB,
    EventLogDB,
    DeliverabilityMetricsDB,
)

__all__ = [
    # Events
    "EventType",
    "SignalSource",
    "ConsentStatus",
    "ConsentFlags",
    "Provenance",
    "AcquisitionEvent",
    "EventBatch",
    # Entities
    "OfferType",
    "LeadStatus",
    "SignalType",
    "ChannelType",
    "QualificationTier",
    "Company",
    "Person",
    "Signal",
    "Lead",
    "FitScore",
    "Offer",
    "Action",
    "Outcome",
    "Experiment",
    # Database
    "Base",
    "CompanyDB",
    "PersonDB",
    "SignalDB",
    "LeadDB",
    "FitScoreDB",
    "OfferDB",
    "ActionDB",
    "OutcomeDB",
    "ExperimentDB",
    "TagDB",
    "EventLogDB",
    "DeliverabilityMetricsDB",
]
