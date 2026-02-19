"""
Tracing and observability utilities
"""
import asyncio
import functools
import time
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any, Callable, Dict, Optional
import uuid

from .logging import get_logger


class TraceContext:
    """Context for distributed tracing"""
    
    def __init__(
        self,
        trace_id: Optional[str] = None,
        span_id: Optional[str] = None,
        parent_span_id: Optional[str] = None,
    ):
        self.trace_id = trace_id or str(uuid.uuid4())
        self.span_id = span_id or str(uuid.uuid4())[:16]
        self.parent_span_id = parent_span_id
    
    def child_span(self) -> "TraceContext":
        """Create child span context"""
        return TraceContext(
            trace_id=self.trace_id,
            parent_span_id=self.span_id,
        )
    
    def to_dict(self) -> Dict[str, str]:
        return {
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "parent_span_id": self.parent_span_id or "",
        }


class Span:
    """A single span in a trace"""
    
    def __init__(
        self,
        name: str,
        context: TraceContext,
        service: str,
        operation_type: str = "internal",
    ):
        self.name = name
        self.context = context
        self.service = service
        self.operation_type = operation_type
        
        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None
        self.duration_ms: Optional[float] = None
        
        self.status: str = "unknown"
        self.error: Optional[str] = None
        self.attributes: Dict[str, Any] = {}
        self.events: list = []
    
    def start(self) -> "Span":
        self.start_time = datetime.utcnow()
        return self
    
    def end(self, status: str = "ok", error: Optional[str] = None) -> "Span":
        self.end_time = datetime.utcnow()
        self.status = status
        self.error = error
        
        if self.start_time:
            delta = self.end_time - self.start_time
            self.duration_ms = delta.total_seconds() * 1000
        
        return self
    
    def set_attribute(self, key: str, value: Any) -> "Span":
        self.attributes[key] = value
        return self
    
    def add_event(self, name: str, attributes: Dict[str, Any] = None) -> "Span":
        self.events.append({
            "name": name,
            "timestamp": datetime.utcnow().isoformat(),
            "attributes": attributes or {},
        })
        return self
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "service": self.service,
            "operation_type": self.operation_type,
            **self.context.to_dict(),
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration_ms": self.duration_ms,
            "status": self.status,
            "error": self.error,
            "attributes": self.attributes,
            "events": self.events,
        }


class Tracer:
    """
    Simple tracer for observability
    
    In production, this would integrate with OpenTelemetry, Jaeger, etc.
    For now, it logs spans for debugging and analysis.
    """
    
    def __init__(self, service_name: str):
        self.service_name = service_name
        self.logger = get_logger(f"tracer.{service_name}")
    
    @asynccontextmanager
    async def start_span(
        self,
        name: str,
        context: Optional[TraceContext] = None,
        operation_type: str = "internal",
        **attributes
    ):
        """Start a new span as context manager"""
        ctx = context or TraceContext()
        span = Span(name, ctx, self.service_name, operation_type)
        
        for key, value in attributes.items():
            span.set_attribute(key, value)
        
        span.start()
        
        try:
            yield span
            span.end(status="ok")
        except Exception as e:
            span.end(status="error", error=str(e))
            raise
        finally:
            # Log the span
            self.logger.info(
                f"Span completed: {name}",
                extra={"extra_fields": {"span": span.to_dict()}}
            )
    
    def trace(
        self,
        name: Optional[str] = None,
        operation_type: str = "internal",
    ):
        """Decorator to trace a function"""
        def decorator(func: Callable):
            span_name = name or f"{func.__module__}.{func.__name__}"
            
            @functools.wraps(func)
            async def async_wrapper(*args, **kwargs):
                async with self.start_span(span_name, operation_type=operation_type):
                    return await func(*args, **kwargs)
            
            @functools.wraps(func)
            def sync_wrapper(*args, **kwargs):
                # For sync functions, just time and log
                start = time.time()
                try:
                    result = func(*args, **kwargs)
                    duration = (time.time() - start) * 1000
                    self.logger.info(
                        f"Function completed: {span_name}",
                        extra={"extra_fields": {
                            "function": span_name,
                            "duration_ms": duration,
                            "status": "ok",
                        }}
                    )
                    return result
                except Exception as e:
                    duration = (time.time() - start) * 1000
                    self.logger.error(
                        f"Function failed: {span_name}",
                        extra={"extra_fields": {
                            "function": span_name,
                            "duration_ms": duration,
                            "status": "error",
                            "error": str(e),
                        }}
                    )
                    raise
            
            if asyncio.iscoroutinefunction(func):
                return async_wrapper
            return sync_wrapper
        
        return decorator


def trace_operation(
    tracer: Tracer,
    name: str,
    operation_type: str = "internal",
):
    """Convenience decorator using a tracer instance"""
    return tracer.trace(name, operation_type)
