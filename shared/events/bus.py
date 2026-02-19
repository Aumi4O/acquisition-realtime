"""
Event Bus Implementation using Redis Streams
Provides reliable, ordered event delivery with consumer groups
"""
import json
import asyncio
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, AsyncIterator
import redis.asyncio as redis
from pydantic import BaseModel

from ..schemas.events import AcquisitionEvent, EventType


class EventBus(ABC):
    """Abstract event bus interface"""
    
    @abstractmethod
    async def publish(self, stream: str, event: AcquisitionEvent) -> str:
        """Publish event to stream, returns message ID"""
        pass
    
    @abstractmethod
    async def subscribe(
        self, 
        streams: List[str], 
        group: str, 
        consumer: str,
        handler: Callable[[AcquisitionEvent], None]
    ) -> None:
        """Subscribe to streams with consumer group"""
        pass
    
    @abstractmethod
    async def acknowledge(self, stream: str, group: str, message_id: str) -> None:
        """Acknowledge message processing"""
        pass


class RedisEventBus(EventBus):
    """
    Redis Streams-based event bus
    
    Features:
    - Reliable delivery with consumer groups
    - At-least-once semantics
    - Message persistence
    - Dead letter queue support
    """
    
    def __init__(
        self,
        redis_url: str = "redis://localhost:6379",
        max_retries: int = 3,
        retry_delay_ms: int = 1000,
    ):
        self.redis_url = redis_url
        self.max_retries = max_retries
        self.retry_delay_ms = retry_delay_ms
        self._redis: Optional[redis.Redis] = None
        self._running = False
    
    async def connect(self) -> None:
        """Connect to Redis"""
        self._redis = redis.from_url(
            self.redis_url,
            encoding="utf-8",
            decode_responses=True
        )
        await self._redis.ping()
    
    async def disconnect(self) -> None:
        """Disconnect from Redis"""
        if self._redis:
            await self._redis.close()
            self._redis = None
    
    async def _ensure_connected(self) -> redis.Redis:
        """Ensure Redis connection exists"""
        if not self._redis:
            await self.connect()
        return self._redis
    
    async def create_consumer_group(
        self, 
        stream: str, 
        group: str,
        start_id: str = "0"
    ) -> bool:
        """Create consumer group if not exists"""
        r = await self._ensure_connected()
        try:
            await r.xgroup_create(stream, group, id=start_id, mkstream=True)
            return True
        except redis.ResponseError as e:
            if "BUSYGROUP" in str(e):
                # Group already exists
                return False
            raise
    
    async def publish(self, stream: str, event: AcquisitionEvent) -> str:
        """
        Publish event to stream
        
        Args:
            stream: Stream name (e.g., "signals", "leads", "outreach")
            event: Event to publish
            
        Returns:
            Message ID from Redis
        """
        r = await self._ensure_connected()
        
        # Serialize event
        event_data = {
            "event_id": event.event_id,
            "event_type": event.event_type.value,
            "source": event.source,
            "timestamp": event.timestamp.isoformat(),
            "payload": json.dumps(event.payload),
            "correlation_id": event.correlation_id or "",
            "causation_id": event.causation_id or "",
            "schema_version": event.schema_version,
        }
        
        # Add provenance if present
        if event.provenance:
            event_data["provenance"] = event.provenance.json()
        
        # Add consent flags if present
        if event.consent_flags:
            event_data["consent_flags"] = event.consent_flags.json()
        
        # Publish to stream
        message_id = await r.xadd(stream, event_data)
        
        return message_id
    
    async def publish_batch(
        self, 
        stream: str, 
        events: List[AcquisitionEvent]
    ) -> List[str]:
        """Publish multiple events in pipeline"""
        r = await self._ensure_connected()
        
        async with r.pipeline() as pipe:
            for event in events:
                event_data = {
                    "event_id": event.event_id,
                    "event_type": event.event_type.value,
                    "source": event.source,
                    "timestamp": event.timestamp.isoformat(),
                    "payload": json.dumps(event.payload),
                    "correlation_id": event.correlation_id or "",
                    "causation_id": event.causation_id or "",
                }
                pipe.xadd(stream, event_data)
            
            results = await pipe.execute()
        
        return results
    
    async def subscribe(
        self,
        streams: List[str],
        group: str,
        consumer: str,
        handler: Callable[[str, str, AcquisitionEvent], Any],
        batch_size: int = 10,
        block_ms: int = 5000,
    ) -> None:
        """
        Subscribe to streams with consumer group
        
        Args:
            streams: List of stream names
            group: Consumer group name
            consumer: Consumer name within group
            handler: Async function(stream, message_id, event) to handle events
            batch_size: Max messages to read at once
            block_ms: Block timeout in milliseconds
        """
        r = await self._ensure_connected()
        
        # Ensure consumer groups exist
        for stream in streams:
            await self.create_consumer_group(stream, group)
        
        self._running = True
        
        # Build stream dict for XREADGROUP
        stream_ids = {stream: ">" for stream in streams}
        
        while self._running:
            try:
                # Read from streams
                messages = await r.xreadgroup(
                    groupname=group,
                    consumername=consumer,
                    streams=stream_ids,
                    count=batch_size,
                    block=block_ms,
                )
                
                if not messages:
                    continue
                
                # Process messages
                for stream_name, stream_messages in messages:
                    for message_id, data in stream_messages:
                        try:
                            # Deserialize event
                            event = self._deserialize_event(data)
                            
                            # Call handler
                            await handler(stream_name, message_id, event)
                            
                            # Acknowledge on success
                            await self.acknowledge(stream_name, group, message_id)
                            
                        except Exception as e:
                            # Log error, don't acknowledge (will retry)
                            print(f"Error processing message {message_id}: {e}")
                            # Could implement retry logic here
                            
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"Error in consumer loop: {e}")
                await asyncio.sleep(1)
    
    async def read_pending(
        self,
        stream: str,
        group: str,
        consumer: str,
        min_idle_ms: int = 60000,
        count: int = 10,
    ) -> AsyncIterator[tuple]:
        """
        Read pending messages that haven't been acknowledged
        Used for recovering from failures
        """
        r = await self._ensure_connected()
        
        # Get pending messages
        pending = await r.xpending_range(
            stream, group,
            min="-",
            max="+",
            count=count,
        )
        
        for entry in pending:
            message_id = entry["message_id"]
            idle_time = entry["time_since_delivered"]
            
            if idle_time >= min_idle_ms:
                # Claim the message
                claimed = await r.xclaim(
                    stream, group, consumer,
                    min_idle_time=min_idle_ms,
                    message_ids=[message_id],
                )
                
                for msg_id, data in claimed:
                    event = self._deserialize_event(data)
                    yield stream, msg_id, event
    
    async def acknowledge(self, stream: str, group: str, message_id: str) -> None:
        """Acknowledge message processing"""
        r = await self._ensure_connected()
        await r.xack(stream, group, message_id)
    
    async def move_to_dlq(
        self,
        source_stream: str,
        dlq_stream: str,
        message_id: str,
        data: Dict,
        error: str,
    ) -> None:
        """Move failed message to dead letter queue"""
        r = await self._ensure_connected()
        
        dlq_data = {
            **data,
            "original_stream": source_stream,
            "original_message_id": message_id,
            "error": error,
            "moved_at": datetime.utcnow().isoformat(),
        }
        
        await r.xadd(dlq_stream, dlq_data)
    
    def _deserialize_event(self, data: Dict) -> AcquisitionEvent:
        """Deserialize event from Redis data"""
        return AcquisitionEvent(
            event_id=data["event_id"],
            event_type=EventType(data["event_type"]),
            source=data["source"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            payload=json.loads(data["payload"]),
            correlation_id=data.get("correlation_id") or None,
            causation_id=data.get("causation_id") or None,
            schema_version=data.get("schema_version", "1.0"),
        )
    
    def stop(self) -> None:
        """Stop consumer loop"""
        self._running = False
    
    async def get_stream_info(self, stream: str) -> Dict:
        """Get stream information"""
        r = await self._ensure_connected()
        
        info = await r.xinfo_stream(stream)
        groups = await r.xinfo_groups(stream)
        
        return {
            "length": info["length"],
            "first_entry": info.get("first-entry"),
            "last_entry": info.get("last-entry"),
            "groups": groups,
        }
    
    async def trim_stream(self, stream: str, max_len: int) -> int:
        """Trim stream to max length"""
        r = await self._ensure_connected()
        return await r.xtrim(stream, maxlen=max_len, approximate=True)


# Stream names for different event types
class Streams:
    """Standard stream names"""
    SIGNALS = "acquisition:signals"
    LEADS = "acquisition:leads"
    SCORING = "acquisition:scoring"
    ROUTING = "acquisition:routing"
    OUTREACH = "acquisition:outreach"
    FUNNELS = "acquisition:funnels"
    OUTCOMES = "acquisition:outcomes"
    ANALYTICS = "acquisition:analytics"
    DLQ = "acquisition:dlq"  # Dead letter queue


# Consumer group names
class ConsumerGroups:
    """Standard consumer group names"""
    ENRICHMENT = "enrichment-service"
    SCORING = "scoring-service"
    ROUTING = "routing-service"
    OUTREACH = "outreach-service"
    FUNNELS = "funnels-service"
    ANALYTICS = "analytics-service"
