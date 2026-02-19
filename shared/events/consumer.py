"""
Event Consumer - Base class for event-driven services
"""
import asyncio
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Set
import logging

from .bus import RedisEventBus, Streams, ConsumerGroups
from ..schemas.events import AcquisitionEvent, EventType

logger = logging.getLogger(__name__)


class EventHandler(ABC):
    """Base class for event handlers"""
    
    @property
    @abstractmethod
    def handled_event_types(self) -> Set[EventType]:
        """Event types this handler processes"""
        pass
    
    @abstractmethod
    async def handle(self, event: AcquisitionEvent) -> None:
        """Process the event"""
        pass


class EventConsumer:
    """
    Base event consumer that routes events to handlers
    
    Usage:
        consumer = EventConsumer(event_bus, "my-service", "my-group")
        consumer.register_handler(MyHandler())
        await consumer.start([Streams.SIGNALS, Streams.LEADS])
    """
    
    def __init__(
        self,
        event_bus: RedisEventBus,
        service_name: str,
        consumer_group: str,
        batch_size: int = 10,
        block_ms: int = 5000,
    ):
        self.event_bus = event_bus
        self.service_name = service_name
        self.consumer_group = consumer_group
        self.batch_size = batch_size
        self.block_ms = block_ms
        
        self._handlers: Dict[EventType, List[EventHandler]] = {}
        self._running = False
        self._tasks: List[asyncio.Task] = []
    
    def register_handler(self, handler: EventHandler) -> None:
        """Register an event handler"""
        for event_type in handler.handled_event_types:
            if event_type not in self._handlers:
                self._handlers[event_type] = []
            self._handlers[event_type].append(handler)
            logger.info(f"Registered handler for {event_type.value}")
    
    async def start(self, streams: List[str]) -> None:
        """Start consuming from streams"""
        self._running = True
        
        logger.info(f"Starting consumer {self.service_name} for streams: {streams}")
        
        # Start main consumer loop
        await self.event_bus.subscribe(
            streams=streams,
            group=self.consumer_group,
            consumer=self.service_name,
            handler=self._process_event,
            batch_size=self.batch_size,
            block_ms=self.block_ms,
        )
    
    async def stop(self) -> None:
        """Stop consuming"""
        self._running = False
        self.event_bus.stop()
        
        # Cancel any running tasks
        for task in self._tasks:
            task.cancel()
        
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)
    
    async def _process_event(
        self, 
        stream: str, 
        message_id: str, 
        event: AcquisitionEvent
    ) -> None:
        """Process a single event"""
        event_type = event.event_type
        
        handlers = self._handlers.get(event_type, [])
        
        if not handlers:
            logger.debug(f"No handlers for event type {event_type.value}")
            return
        
        logger.info(
            f"Processing event {event.event_id} "
            f"type={event_type.value} "
            f"correlation_id={event.correlation_id}"
        )
        
        # Run all handlers for this event type
        for handler in handlers:
            try:
                await handler.handle(event)
            except Exception as e:
                logger.error(
                    f"Handler {handler.__class__.__name__} failed "
                    f"for event {event.event_id}: {e}"
                )
                # Re-raise to prevent acknowledgment
                raise


class ConsumerGroup:
    """
    Manages multiple consumers for horizontal scaling
    """
    
    def __init__(
        self,
        event_bus: RedisEventBus,
        group_name: str,
        num_consumers: int = 1,
    ):
        self.event_bus = event_bus
        self.group_name = group_name
        self.num_consumers = num_consumers
        self._consumers: List[EventConsumer] = []
    
    def create_consumers(
        self,
        handler_factory: Callable[[], List[EventHandler]],
    ) -> List[EventConsumer]:
        """Create multiple consumers with the same handlers"""
        for i in range(self.num_consumers):
            consumer = EventConsumer(
                event_bus=self.event_bus,
                service_name=f"{self.group_name}-{i}",
                consumer_group=self.group_name,
            )
            
            # Register handlers
            for handler in handler_factory():
                consumer.register_handler(handler)
            
            self._consumers.append(consumer)
        
        return self._consumers
    
    async def start_all(self, streams: List[str]) -> None:
        """Start all consumers"""
        tasks = [
            asyncio.create_task(consumer.start(streams))
            for consumer in self._consumers
        ]
        await asyncio.gather(*tasks)
    
    async def stop_all(self) -> None:
        """Stop all consumers"""
        for consumer in self._consumers:
            await consumer.stop()


# ============== Utility Decorators ==============

def handles(*event_types: EventType):
    """Decorator to specify which event types a handler processes"""
    def decorator(cls):
        cls._handled_event_types = set(event_types)
        
        @property
        def handled_event_types(self) -> Set[EventType]:
            return self._handled_event_types
        
        cls.handled_event_types = handled_event_types
        return cls
    return decorator
