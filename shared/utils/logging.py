"""
Structured logging setup
"""
import logging
import sys
from datetime import datetime
from typing import Any, Dict, Optional
import json


class JSONFormatter(logging.Formatter):
    """JSON log formatter for structured logging"""
    
    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        
        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        
        # Add extra fields
        if hasattr(record, "extra_fields"):
            log_data.update(record.extra_fields)
        
        return json.dumps(log_data)


class ContextLogger(logging.LoggerAdapter):
    """Logger adapter that adds context to all log messages"""
    
    def __init__(self, logger: logging.Logger, context: Dict[str, Any] = None):
        super().__init__(logger, context or {})
    
    def process(self, msg: str, kwargs: Dict) -> tuple:
        # Add context to extra
        extra = kwargs.get("extra", {})
        extra["extra_fields"] = {**self.extra, **extra.get("extra_fields", {})}
        kwargs["extra"] = extra
        return msg, kwargs
    
    def with_context(self, **context) -> "ContextLogger":
        """Create new logger with additional context"""
        new_context = {**self.extra, **context}
        return ContextLogger(self.logger, new_context)


def setup_logging(
    level: str = "INFO",
    json_format: bool = True,
    service_name: str = "acquisition-agent",
) -> None:
    """Setup logging configuration"""
    
    # Get root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, level.upper()))
    
    # Remove existing handlers
    root_logger.handlers = []
    
    # Create handler
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(getattr(logging, level.upper()))
    
    # Set formatter
    if json_format:
        handler.setFormatter(JSONFormatter())
    else:
        handler.setFormatter(logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        ))
    
    root_logger.addHandler(handler)
    
    # Set levels for noisy libraries
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("asyncio").setLevel(logging.WARNING)


def get_logger(
    name: str,
    correlation_id: Optional[str] = None,
    lead_id: Optional[str] = None,
    **context
) -> ContextLogger:
    """Get a context-aware logger"""
    logger = logging.getLogger(name)
    
    ctx = {}
    if correlation_id:
        ctx["correlation_id"] = correlation_id
    if lead_id:
        ctx["lead_id"] = lead_id
    ctx.update(context)
    
    return ContextLogger(logger, ctx)
