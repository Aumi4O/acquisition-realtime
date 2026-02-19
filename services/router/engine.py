"""
Router Engine - Main routing orchestrator
"""
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from shared.schemas.entities import (
    Lead, OfferType, ChannelType, QualificationTier
)
from shared.utils.logging import get_logger

from .strategies import RoutingStrategy, RoutingDecision, MessageStrategy

logger = get_logger(__name__)


class OfferRouter:
    """
    Routes leads to appropriate offers
    """
    
    def __init__(self):
        self.strategy = RoutingStrategy()
    
    def route_lead(
        self,
        lead: Lead,
        best_offer: OfferType,
        score: float,
        tier: QualificationTier,
    ) -> RoutingDecision:
        """
        Route a lead to offer, funnel, and channels
        
        Args:
            lead: Lead to route
            best_offer: Best matching offer from scoring
            score: Lead score
            tier: Qualification tier
            
        Returns:
            RoutingDecision
        """
        decision = self.strategy.route(lead, best_offer, score, tier)
        
        logger.info(
            f"Routed lead {lead.id} to {decision.offer_type.value} "
            f"via {[c.value for c in decision.channels]} "
            f"(priority={decision.priority})"
        )
        
        return decision
    
    def get_routing_rules(self, offer_type: OfferType) -> Dict[str, Any]:
        """Get routing rules for an offer"""
        from .strategies import CHANNEL_CONFIGS, FUNNEL_CONFIGS
        
        channels = CHANNEL_CONFIGS.get(offer_type, [])
        funnels = [
            f for f in FUNNEL_CONFIGS.values()
            if f.offer_type == offer_type
        ]
        
        return {
            "offer_type": offer_type.value,
            "channels": [
                {
                    "type": c.channel_type.value,
                    "priority": c.priority,
                    "daily_limit": c.daily_limit,
                    "min_score": c.min_score,
                }
                for c in channels
            ],
            "funnels": [
                {
                    "id": f.funnel_id,
                    "name": f.name,
                    "target_tiers": [t.value for t in f.target_tiers],
                    "conversion_goal": f.conversion_goal,
                }
                for f in funnels
            ],
        }


class ChannelSelector:
    """
    Selects and prioritizes channels for outreach
    """
    
    def __init__(self):
        self.daily_counts: Dict[str, Dict[ChannelType, int]] = {}
        self.hourly_counts: Dict[str, Dict[ChannelType, int]] = {}
    
    def select_channels(
        self,
        lead: Lead,
        offer_type: OfferType,
        tier: QualificationTier,
        available_channels: List[ChannelType],
    ) -> List[ChannelType]:
        """
        Select best channels for lead
        
        Considers:
        - Lead data availability
        - Consent status
        - Daily/hourly limits
        - Channel effectiveness
        """
        selected = []
        
        for channel in available_channels:
            if self._can_use_channel(lead, channel):
                if self._check_limits(channel):
                    selected.append(channel)
        
        return selected
    
    def _can_use_channel(self, lead: Lead, channel: ChannelType) -> bool:
        """Check if channel can be used for lead"""
        # Email channels need email
        if channel in [ChannelType.EMAIL_COLD, ChannelType.EMAIL_WARM, ChannelType.EMAIL_NURTURE]:
            return lead.person and lead.person.email
        
        # LinkedIn needs profile
        if channel in [ChannelType.LINKEDIN_DM, ChannelType.LINKEDIN_CONNECTION]:
            return lead.person and lead.person.linkedin_url
        
        # Phone needs number and consent
        if channel == ChannelType.PHONE_CALL:
            return lead.person and lead.person.phone and lead.consent_phone
        
        # Funnels and ads always available
        if channel in [ChannelType.CLICKFUNNEL, ChannelType.RETARGETING_AD]:
            return True
        
        return False
    
    def _check_limits(self, channel: ChannelType) -> bool:
        """Check if channel is within limits"""
        # In production, this would check actual usage
        return True
    
    def record_usage(self, channel: ChannelType) -> None:
        """Record channel usage for limit tracking"""
        today = datetime.utcnow().strftime("%Y-%m-%d")
        hour = datetime.utcnow().strftime("%Y-%m-%d-%H")
        
        if today not in self.daily_counts:
            self.daily_counts[today] = {}
        if hour not in self.hourly_counts:
            self.hourly_counts[hour] = {}
        
        self.daily_counts[today][channel] = self.daily_counts[today].get(channel, 0) + 1
        self.hourly_counts[hour][channel] = self.hourly_counts[hour].get(channel, 0) + 1
    
    def get_usage_stats(self) -> Dict[str, Any]:
        """Get channel usage statistics"""
        today = datetime.utcnow().strftime("%Y-%m-%d")
        
        return {
            "date": today,
            "daily_usage": self.daily_counts.get(today, {}),
        }


class RoutingEngine:
    """
    Main routing engine combining offer routing and channel selection
    """
    
    def __init__(self):
        self.offer_router = OfferRouter()
        self.channel_selector = ChannelSelector()
    
    def route(
        self,
        lead: Lead,
        best_offer: OfferType,
        score: float,
        tier: QualificationTier,
    ) -> RoutingDecision:
        """
        Full routing pipeline
        
        1. Route to offer and funnel
        2. Select channels
        3. Generate message strategy
        4. Check for human review
        """
        # Get base routing decision
        decision = self.offer_router.route_lead(lead, best_offer, score, tier)
        
        # Validate and potentially adjust channels
        validated_channels = self.channel_selector.select_channels(
            lead, best_offer, tier, decision.channels
        )
        
        # Update decision with validated channels
        decision.channels = validated_channels
        
        # Record usage
        for channel in validated_channels:
            self.channel_selector.record_usage(channel)
        
        return decision
    
    def get_stats(self) -> Dict[str, Any]:
        """Get routing statistics"""
        return {
            "channel_usage": self.channel_selector.get_usage_stats(),
        }
