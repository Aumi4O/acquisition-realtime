"""
Event Publisher - Simplified interface for publishing events
"""
from datetime import datetime
from typing import Any, Dict, List, Optional
import uuid

from .bus import RedisEventBus, Streams
from ..schemas.events import (
    AcquisitionEvent, 
    EventType, 
    Provenance, 
    ConsentFlags,
    SignalSource
)


class EventPublisher:
    """
    High-level event publisher with convenience methods
    for common event types
    """
    
    def __init__(self, event_bus: RedisEventBus, service_name: str):
        self.event_bus = event_bus
        self.service_name = service_name
    
    async def publish(
        self,
        stream: str,
        event_type: EventType,
        payload: Dict[str, Any],
        correlation_id: Optional[str] = None,
        causation_id: Optional[str] = None,
        provenance: Optional[Provenance] = None,
        consent_flags: Optional[ConsentFlags] = None,
    ) -> str:
        """Publish a generic event"""
        event = AcquisitionEvent(
            event_type=event_type,
            source=self.service_name,
            payload=payload,
            correlation_id=correlation_id,
            causation_id=causation_id,
            provenance=provenance,
            consent_flags=consent_flags,
        )
        
        return await self.event_bus.publish(stream, event)
    
    # ============== Signal Events ==============
    
    async def signal_created(
        self,
        signal_id: str,
        signal_type: str,
        source: str,
        raw_data: Dict[str, Any],
        confidence: float = 0.5,
        lead_id: Optional[str] = None,
        company_id: Optional[str] = None,
        person_id: Optional[str] = None,
        provenance: Optional[Provenance] = None,
    ) -> str:
        """Publish signal.created event"""
        return await self.publish(
            stream=Streams.SIGNALS,
            event_type=EventType.SIGNAL_CREATED,
            payload={
                "signal_id": signal_id,
                "signal_type": signal_type,
                "source": source,
                "raw_data": raw_data,
                "confidence": confidence,
                "lead_id": lead_id,
                "company_id": company_id,
                "person_id": person_id,
            },
            provenance=provenance,
        )
    
    async def signal_enriched(
        self,
        signal_id: str,
        enrichment_data: Dict[str, Any],
        correlation_id: Optional[str] = None,
    ) -> str:
        """Publish signal.enriched event"""
        return await self.publish(
            stream=Streams.SIGNALS,
            event_type=EventType.SIGNAL_ENRICHED,
            payload={
                "signal_id": signal_id,
                "enrichment_data": enrichment_data,
            },
            correlation_id=correlation_id,
        )
    
    # ============== Lead Events ==============
    
    async def lead_created(
        self,
        lead_id: str,
        person_data: Optional[Dict] = None,
        company_data: Optional[Dict] = None,
        source_signal_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
    ) -> str:
        """Publish lead.created event"""
        return await self.publish(
            stream=Streams.LEADS,
            event_type=EventType.LEAD_CREATED,
            payload={
                "lead_id": lead_id,
                "person": person_data,
                "company": company_data,
                "source_signal_id": source_signal_id,
            },
            correlation_id=correlation_id,
        )
    
    async def lead_scored(
        self,
        lead_id: str,
        fit_score: float,
        intent_score: float,
        engagement_score: float,
        total_score: float,
        qualification_tier: str,
        score_breakdown: Dict[str, Any],
        correlation_id: Optional[str] = None,
    ) -> str:
        """Publish lead.scored event"""
        return await self.publish(
            stream=Streams.SCORING,
            event_type=EventType.LEAD_SCORED,
            payload={
                "lead_id": lead_id,
                "fit_score": fit_score,
                "intent_score": intent_score,
                "engagement_score": engagement_score,
                "total_score": total_score,
                "qualification_tier": qualification_tier,
                "score_breakdown": score_breakdown,
            },
            correlation_id=correlation_id,
        )
    
    async def lead_qualified(
        self,
        lead_id: str,
        qualification_tier: str,
        reason: str,
        correlation_id: Optional[str] = None,
    ) -> str:
        """Publish lead.qualified event"""
        return await self.publish(
            stream=Streams.LEADS,
            event_type=EventType.LEAD_QUALIFIED,
            payload={
                "lead_id": lead_id,
                "qualification_tier": qualification_tier,
                "reason": reason,
            },
            correlation_id=correlation_id,
        )
    
    async def lead_merged(
        self,
        canonical_lead_id: str,
        merged_lead_ids: List[str],
        correlation_id: Optional[str] = None,
    ) -> str:
        """Publish lead.merged event"""
        return await self.publish(
            stream=Streams.LEADS,
            event_type=EventType.LEAD_MERGED,
            payload={
                "canonical_lead_id": canonical_lead_id,
                "merged_lead_ids": merged_lead_ids,
            },
            correlation_id=correlation_id,
        )
    
    # ============== Routing Events ==============
    
    async def offer_routed(
        self,
        lead_id: str,
        offer_type: str,
        funnel: str,
        channels: List[str],
        message_strategy: Dict[str, Any],
        routing_reason: str,
        correlation_id: Optional[str] = None,
    ) -> str:
        """Publish offer.routed event"""
        return await self.publish(
            stream=Streams.ROUTING,
            event_type=EventType.OFFER_ROUTED,
            payload={
                "lead_id": lead_id,
                "offer_type": offer_type,
                "funnel": funnel,
                "channels": channels,
                "message_strategy": message_strategy,
                "routing_reason": routing_reason,
            },
            correlation_id=correlation_id,
        )
    
    # ============== Outreach Events ==============
    
    async def outreach_scheduled(
        self,
        action_id: str,
        lead_id: str,
        channel: str,
        scheduled_at: datetime,
        template_id: Optional[str] = None,
        experiment_id: Optional[str] = None,
        variant: Optional[str] = None,
        correlation_id: Optional[str] = None,
    ) -> str:
        """Publish outreach.scheduled event"""
        return await self.publish(
            stream=Streams.OUTREACH,
            event_type=EventType.OUTREACH_SCHEDULED,
            payload={
                "action_id": action_id,
                "lead_id": lead_id,
                "channel": channel,
                "scheduled_at": scheduled_at.isoformat(),
                "template_id": template_id,
                "experiment_id": experiment_id,
                "variant": variant,
            },
            correlation_id=correlation_id,
        )
    
    async def outreach_sent(
        self,
        action_id: str,
        lead_id: str,
        channel: str,
        subject: Optional[str] = None,
        message_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
    ) -> str:
        """Publish outreach.sent event"""
        return await self.publish(
            stream=Streams.OUTREACH,
            event_type=EventType.OUTREACH_SENT,
            payload={
                "action_id": action_id,
                "lead_id": lead_id,
                "channel": channel,
                "subject": subject,
                "message_id": message_id,  # Mailgun message ID
            },
            correlation_id=correlation_id,
        )
    
    # ============== Email Tracking Events (Mailgun webhooks) ==============
    
    async def email_opened(
        self,
        action_id: str,
        lead_id: Optional[str] = None,
        opened_at: Optional[datetime] = None,
        correlation_id: Optional[str] = None,
    ) -> str:
        """Publish email.opened event (from Mailgun webhook)"""
        return await self.publish(
            stream=Streams.OUTREACH,
            event_type=EventType.EMAIL_OPENED,
            payload={
                "action_id": action_id,
                "lead_id": lead_id,
                "opened_at": opened_at.isoformat() if opened_at else None,
            },
            correlation_id=correlation_id,
        )
    
    async def email_clicked(
        self,
        action_id: str,
        lead_id: Optional[str] = None,
        url: Optional[str] = None,
        clicked_at: Optional[datetime] = None,
        correlation_id: Optional[str] = None,
    ) -> str:
        """Publish email.clicked event (from Mailgun webhook)"""
        return await self.publish(
            stream=Streams.OUTREACH,
            event_type=EventType.EMAIL_CLICKED,
            payload={
                "action_id": action_id,
                "lead_id": lead_id,
                "url": url,
                "clicked_at": clicked_at.isoformat() if clicked_at else None,
            },
            correlation_id=correlation_id,
        )
    
    async def email_bounced(
        self,
        action_id: str,
        lead_id: Optional[str] = None,
        bounce_type: Optional[str] = None,  # "hard" or "soft"
        correlation_id: Optional[str] = None,
    ) -> str:
        """Publish email.bounced event (from Mailgun webhook)"""
        return await self.publish(
            stream=Streams.OUTREACH,
            event_type=EventType.EMAIL_BOUNCED,
            payload={
                "action_id": action_id,
                "lead_id": lead_id,
                "bounce_type": bounce_type,
            },
            correlation_id=correlation_id,
        )
    
    async def email_complained(
        self,
        action_id: str,
        lead_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
    ) -> str:
        """Publish email.complained event (from Mailgun webhook)"""
        return await self.publish(
            stream=Streams.OUTREACH,
            event_type=EventType.EMAIL_COMPLAINED,
            payload={
                "action_id": action_id,
                "lead_id": lead_id,
            },
            correlation_id=correlation_id,
        )
    
    async def outreach_replied(
        self,
        action_id: str,
        lead_id: str,
        channel: str,
        reply_sentiment: Optional[str] = None,
        correlation_id: Optional[str] = None,
    ) -> str:
        """Publish outreach.replied event"""
        return await self.publish(
            stream=Streams.OUTREACH,
            event_type=EventType.OUTREACH_REPLIED,
            payload={
                "action_id": action_id,
                "lead_id": lead_id,
                "channel": channel,
                "reply_sentiment": reply_sentiment,
            },
            correlation_id=correlation_id,
        )
    
    # ============== Funnel Events ==============
    
    async def funnel_entered(
        self,
        lead_id: str,
        funnel_id: str,
        entry_point: str,
        correlation_id: Optional[str] = None,
    ) -> str:
        """Publish funnel.entered event"""
        return await self.publish(
            stream=Streams.FUNNELS,
            event_type=EventType.FUNNEL_ENTERED,
            payload={
                "lead_id": lead_id,
                "funnel_id": funnel_id,
                "entry_point": entry_point,
            },
            correlation_id=correlation_id,
        )
    
    async def funnel_converted(
        self,
        lead_id: str,
        funnel_id: str,
        conversion_type: str,
        value: Optional[float] = None,
        correlation_id: Optional[str] = None,
    ) -> str:
        """Publish funnel.converted event"""
        return await self.publish(
            stream=Streams.FUNNELS,
            event_type=EventType.FUNNEL_CONVERTED,
            payload={
                "lead_id": lead_id,
                "funnel_id": funnel_id,
                "conversion_type": conversion_type,
                "value": value,
            },
            correlation_id=correlation_id,
        )
    
    # ============== Outcome Events ==============
    
    async def meeting_booked(
        self,
        lead_id: str,
        meeting_time: datetime,
        meeting_type: str,
        correlation_id: Optional[str] = None,
    ) -> str:
        """Publish meeting.booked event"""
        return await self.publish(
            stream=Streams.OUTCOMES,
            event_type=EventType.MEETING_BOOKED,
            payload={
                "lead_id": lead_id,
                "meeting_time": meeting_time.isoformat(),
                "meeting_type": meeting_type,
            },
            correlation_id=correlation_id,
        )
    
    async def deal_won(
        self,
        lead_id: str,
        deal_size: float,
        offer_type: str,
        attributed_channel: str,
        correlation_id: Optional[str] = None,
    ) -> str:
        """Publish deal.won event"""
        return await self.publish(
            stream=Streams.OUTCOMES,
            event_type=EventType.DEAL_WON,
            payload={
                "lead_id": lead_id,
                "deal_size": deal_size,
                "offer_type": offer_type,
                "attributed_channel": attributed_channel,
            },
            correlation_id=correlation_id,
        )
    
    async def revenue_recorded(
        self,
        lead_id: str,
        revenue: float,
        revenue_type: str,  # one_time, recurring, etc.
        offer_type: str,
        correlation_id: Optional[str] = None,
    ) -> str:
        """Publish revenue.recorded event"""
        return await self.publish(
            stream=Streams.OUTCOMES,
            event_type=EventType.REVENUE_RECORDED,
            payload={
                "lead_id": lead_id,
                "revenue": revenue,
                "revenue_type": revenue_type,
                "offer_type": offer_type,
            },
            correlation_id=correlation_id,
        )
    
    # ============== System Events ==============
    
    async def guardrail_triggered(
        self,
        guardrail_type: str,
        lead_id: Optional[str] = None,
        action_id: Optional[str] = None,
        reason: str = "",
        blocked: bool = True,
        correlation_id: Optional[str] = None,
    ) -> str:
        """Publish guardrail.triggered event"""
        return await self.publish(
            stream=Streams.ANALYTICS,
            event_type=EventType.GUARDRAIL_TRIGGERED,
            payload={
                "guardrail_type": guardrail_type,
                "lead_id": lead_id,
                "action_id": action_id,
                "reason": reason,
                "blocked": blocked,
            },
            correlation_id=correlation_id,
        )
    
    async def human_review_required(
        self,
        lead_id: str,
        reason: str,
        review_type: str,  # high_value, compliance, edge_case
        priority: str = "normal",
        correlation_id: Optional[str] = None,
    ) -> str:
        """Publish human_review.required event"""
        return await self.publish(
            stream=Streams.ANALYTICS,
            event_type=EventType.HUMAN_REVIEW_REQUIRED,
            payload={
                "lead_id": lead_id,
                "reason": reason,
                "review_type": review_type,
                "priority": priority,
            },
            correlation_id=correlation_id,
        )
