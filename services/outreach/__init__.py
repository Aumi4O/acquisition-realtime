"""
Outreach Service - Email execution and deliverability management
"""
from .service import OutreachService
from .executor import OutreachExecutor, EmailSender
from .guards import DeliverabilityGuard, ConsentGuard
from .templates import TemplateEngine

__all__ = [
    "OutreachService",
    "OutreachExecutor",
    "EmailSender",
    "DeliverabilityGuard",
    "ConsentGuard",
    "TemplateEngine",
]
