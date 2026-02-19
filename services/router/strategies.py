"""
Routing Strategies - Decision logic for offer and channel selection
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Set
from enum import Enum

from shared.schemas.entities import (
    OfferType, ChannelType, QualificationTier,
    Lead, Signal, SignalType
)
from shared.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class RoutingDecision:
    """Result of routing decision"""
    lead_id: str
    offer_type: OfferType
    funnel_id: str
    channels: List[ChannelType]
    message_strategy: Dict[str, Any]
    priority: int  # 1 = highest
    routing_reason: str
    confidence: float
    human_review_required: bool = False
    review_reason: Optional[str] = None


@dataclass
class ChannelConfig:
    """Configuration for a channel"""
    channel_type: ChannelType
    priority: int
    daily_limit: int
    requires_consent: bool
    warmup_required: bool
    min_score: float  # Minimum lead score to use this channel


# Channel configurations per offer
CHANNEL_CONFIGS = {
    OfferType.B2B_LUXURY_ECOM: [
        ChannelConfig(ChannelType.EMAIL_COLD, priority=1, daily_limit=50, 
                     requires_consent=False, warmup_required=True, min_score=40),
        ChannelConfig(ChannelType.LINKEDIN_CONNECTION, priority=2, daily_limit=20,
                     requires_consent=False, warmup_required=False, min_score=50),
        ChannelConfig(ChannelType.EMAIL_NURTURE, priority=3, daily_limit=100,
                     requires_consent=True, warmup_required=False, min_score=30),
    ],
    OfferType.AI_FASHION_ARTISTS: [
        ChannelConfig(ChannelType.EMAIL_COLD, priority=1, daily_limit=50,
                     requires_consent=False, warmup_required=True, min_score=40),
        ChannelConfig(ChannelType.LINKEDIN_DM, priority=2, daily_limit=15,
                     requires_consent=False, warmup_required=False, min_score=60),
    ],
    OfferType.UGC_ROBOT: [
        ChannelConfig(ChannelType.EMAIL_COLD, priority=1, daily_limit=50,
                     requires_consent=False, warmup_required=True, min_score=35),
        ChannelConfig(ChannelType.CLICKFUNNEL, priority=2, daily_limit=1000,
                     requires_consent=True, warmup_required=False, min_score=20),
        ChannelConfig(ChannelType.RETARGETING_AD, priority=3, daily_limit=10000,
                     requires_consent=True, warmup_required=False, min_score=10),
    ],
    OfferType.CUSTOM_AUTOMATION: [
        ChannelConfig(ChannelType.EMAIL_COLD, priority=1, daily_limit=30,
                     requires_consent=False, warmup_required=True, min_score=50),
        ChannelConfig(ChannelType.PHONE_CALL, priority=2, daily_limit=10,
                     requires_consent=True, warmup_required=False, min_score=70),
    ],
    OfferType.AFFILIATE_CLICKFUNNEL: [
        ChannelConfig(ChannelType.CLICKFUNNEL, priority=1, daily_limit=10000,
                     requires_consent=True, warmup_required=False, min_score=0),
        ChannelConfig(ChannelType.EMAIL_NURTURE, priority=2, daily_limit=500,
                     requires_consent=True, warmup_required=False, min_score=0),
        ChannelConfig(ChannelType.RETARGETING_AD, priority=3, daily_limit=50000,
                     requires_consent=True, warmup_required=False, min_score=0),
    ],
    OfferType.B2C_LUXURY_ECOM: [
        ChannelConfig(ChannelType.CLICKFUNNEL, priority=1, daily_limit=10000,
                     requires_consent=True, warmup_required=False, min_score=0),
        ChannelConfig(ChannelType.EMAIL_NURTURE, priority=2, daily_limit=1000,
                     requires_consent=True, warmup_required=False, min_score=0),
        ChannelConfig(ChannelType.RETARGETING_AD, priority=3, daily_limit=100000,
                     requires_consent=True, warmup_required=False, min_score=0),
    ],
}


@dataclass
class FunnelConfig:
    """Configuration for a funnel"""
    funnel_id: str
    name: str
    offer_type: OfferType
    entry_points: List[str]
    target_tiers: Set[QualificationTier]
    conversion_goal: str


# Funnel configurations
FUNNEL_CONFIGS = {
    "b2b_luxury_demo": FunnelConfig(
        funnel_id="b2b_luxury_demo",
        name="B2B Luxury Demo Funnel",
        offer_type=OfferType.B2B_LUXURY_ECOM,
        entry_points=["cold_email", "linkedin", "website"],
        target_tiers={QualificationTier.TIER_1_HOT, QualificationTier.TIER_2_WARM},
        conversion_goal="demo_booked",
    ),
    "b2b_luxury_nurture": FunnelConfig(
        funnel_id="b2b_luxury_nurture",
        name="B2B Luxury Nurture Funnel",
        offer_type=OfferType.B2B_LUXURY_ECOM,
        entry_points=["content_download", "webinar"],
        target_tiers={QualificationTier.TIER_3_COLD},
        conversion_goal="mql",
    ),
    "ai_artists_trial": FunnelConfig(
        funnel_id="ai_artists_trial",
        name="AI Artists Trial Funnel",
        offer_type=OfferType.AI_FASHION_ARTISTS,
        entry_points=["sample_pack", "portfolio"],
        target_tiers={QualificationTier.TIER_1_HOT, QualificationTier.TIER_2_WARM},
        conversion_goal="trial_started",
    ),
    "ugc_demo": FunnelConfig(
        funnel_id="ugc_demo",
        name="UGC Robot Demo Funnel",
        offer_type=OfferType.UGC_ROBOT,
        entry_points=["demo_video", "case_study"],
        target_tiers={QualificationTier.TIER_1_HOT, QualificationTier.TIER_2_WARM},
        conversion_goal="demo_requested",
    ),
    "automation_audit": FunnelConfig(
        funnel_id="automation_audit",
        name="Automation Audit Funnel",
        offer_type=OfferType.CUSTOM_AUTOMATION,
        entry_points=["audit_offer", "roi_calculator"],
        target_tiers={QualificationTier.TIER_1_HOT, QualificationTier.TIER_2_WARM},
        conversion_goal="audit_scheduled",
    ),
    "affiliate_optin": FunnelConfig(
        funnel_id="affiliate_optin",
        name="Affiliate Opt-in Funnel",
        offer_type=OfferType.AFFILIATE_CLICKFUNNEL,
        entry_points=["landing_page", "ad"],
        target_tiers={QualificationTier.TIER_1_HOT, QualificationTier.TIER_2_WARM, 
                     QualificationTier.TIER_3_COLD, QualificationTier.TIER_4_UNQUALIFIED},
        conversion_goal="purchase",
    ),
    "b2c_luxury_checkout": FunnelConfig(
        funnel_id="b2c_luxury_checkout",
        name="B2C Luxury Checkout Funnel",
        offer_type=OfferType.B2C_LUXURY_ECOM,
        entry_points=["product_page", "cart"],
        target_tiers={QualificationTier.TIER_1_HOT, QualificationTier.TIER_2_WARM,
                     QualificationTier.TIER_3_COLD, QualificationTier.TIER_4_UNQUALIFIED},
        conversion_goal="purchase",
    ),
}


class MessageStrategy:
    """Generates message strategy based on lead and offer"""
    
    # Message templates by offer and tier
    TEMPLATES = {
        OfferType.B2B_LUXURY_ECOM: {
            QualificationTier.TIER_1_HOT: {
                "tone": "direct",
                "cta": "book_demo",
                "urgency": "high",
                "personalization": "deep",
                "proof_points": ["case_study", "roi_numbers"],
            },
            QualificationTier.TIER_2_WARM: {
                "tone": "consultative",
                "cta": "learn_more",
                "urgency": "medium",
                "personalization": "medium",
                "proof_points": ["testimonial", "features"],
            },
            QualificationTier.TIER_3_COLD: {
                "tone": "educational",
                "cta": "download_guide",
                "urgency": "low",
                "personalization": "light",
                "proof_points": ["industry_trends", "tips"],
            },
        },
        OfferType.AI_FASHION_ARTISTS: {
            QualificationTier.TIER_1_HOT: {
                "tone": "creative",
                "cta": "view_samples",
                "urgency": "high",
                "personalization": "deep",
                "proof_points": ["portfolio", "client_work"],
            },
            QualificationTier.TIER_2_WARM: {
                "tone": "inspiring",
                "cta": "get_sample_pack",
                "urgency": "medium",
                "personalization": "medium",
                "proof_points": ["before_after", "process"],
            },
        },
        OfferType.UGC_ROBOT: {
            QualificationTier.TIER_1_HOT: {
                "tone": "results_focused",
                "cta": "see_demo",
                "urgency": "high",
                "personalization": "deep",
                "proof_points": ["engagement_stats", "cost_savings"],
            },
            QualificationTier.TIER_2_WARM: {
                "tone": "helpful",
                "cta": "try_free",
                "urgency": "medium",
                "personalization": "medium",
                "proof_points": ["examples", "testimonials"],
            },
        },
        OfferType.CUSTOM_AUTOMATION: {
            QualificationTier.TIER_1_HOT: {
                "tone": "professional",
                "cta": "schedule_audit",
                "urgency": "high",
                "personalization": "deep",
                "proof_points": ["roi_calculator", "case_study"],
            },
            QualificationTier.TIER_2_WARM: {
                "tone": "consultative",
                "cta": "get_assessment",
                "urgency": "medium",
                "personalization": "medium",
                "proof_points": ["checklist", "common_wins"],
            },
        },
    }
    
    @classmethod
    def get_strategy(
        cls,
        offer_type: OfferType,
        tier: QualificationTier,
        lead: Lead,
    ) -> Dict[str, Any]:
        """Get message strategy for lead"""
        # Get base template
        offer_templates = cls.TEMPLATES.get(offer_type, {})
        template = offer_templates.get(tier, {
            "tone": "neutral",
            "cta": "learn_more",
            "urgency": "low",
            "personalization": "light",
            "proof_points": [],
        })
        
        # Customize based on lead data
        strategy = dict(template)
        
        # Add personalization hints
        strategy["personalization_data"] = cls._get_personalization_data(lead)
        
        # Add signal-based customization
        strategy["signal_hooks"] = cls._get_signal_hooks(lead)
        
        return strategy
    
    @classmethod
    def _get_personalization_data(cls, lead: Lead) -> Dict[str, Any]:
        """Extract personalization data from lead"""
        data = {}
        
        if lead.person:
            data["first_name"] = lead.person.first_name
            data["title"] = lead.person.title
            data["company_name"] = lead.person.company_name
        
        if lead.company:
            data["company_name"] = lead.company.name
            data["industry"] = lead.company.industry
            data["company_size"] = lead.company.company_size
            if lead.company.platforms:
                data["platform"] = lead.company.platforms[0]
        
        return data
    
    @classmethod
    def _get_signal_hooks(cls, lead: Lead) -> List[str]:
        """Get message hooks based on signals"""
        hooks = []
        
        for signal in lead.signals:
            if signal.signal_type == SignalType.JOB_POSTING:
                hooks.append("noticed_hiring")
            elif signal.signal_type == SignalType.FUNDING_ANNOUNCEMENT:
                hooks.append("congrats_funding")
            elif signal.signal_type == SignalType.PLATFORM_MIGRATION:
                hooks.append("platform_change")
            elif signal.signal_type == SignalType.VENDOR_SEARCH:
                hooks.append("saw_looking_for")
            elif signal.signal_type == SignalType.PRICING_VIEW:
                hooks.append("saw_pricing_interest")
        
        return hooks[:3]  # Max 3 hooks


class RoutingStrategy:
    """
    Main routing strategy engine
    Decides offer, funnel, and channels for each lead
    """
    
    def __init__(self):
        self.channel_configs = CHANNEL_CONFIGS
        self.funnel_configs = FUNNEL_CONFIGS
    
    def route(
        self,
        lead: Lead,
        best_offer: OfferType,
        score: float,
        tier: QualificationTier,
    ) -> RoutingDecision:
        """
        Make routing decision for lead
        
        Args:
            lead: Lead to route
            best_offer: Best matching offer
            score: Lead score
            tier: Qualification tier
            
        Returns:
            RoutingDecision with full routing info
        """
        # Select funnel
        funnel_id = self._select_funnel(best_offer, tier)
        
        # Select channels
        channels = self._select_channels(lead, best_offer, score, tier)
        
        # Generate message strategy
        message_strategy = MessageStrategy.get_strategy(best_offer, tier, lead)
        
        # Determine priority
        priority = self._calculate_priority(tier, score, lead)
        
        # Check if human review needed
        human_review, review_reason = self._check_human_review(lead, score, best_offer)
        
        # Generate routing reason
        reason = self._generate_reason(lead, best_offer, tier, channels)
        
        return RoutingDecision(
            lead_id=lead.id,
            offer_type=best_offer,
            funnel_id=funnel_id,
            channels=channels,
            message_strategy=message_strategy,
            priority=priority,
            routing_reason=reason,
            confidence=score / 100,
            human_review_required=human_review,
            review_reason=review_reason,
        )
    
    def _select_funnel(
        self,
        offer_type: OfferType,
        tier: QualificationTier,
    ) -> str:
        """Select appropriate funnel"""
        # Find funnel matching offer and tier
        for funnel_id, config in self.funnel_configs.items():
            if config.offer_type == offer_type and tier in config.target_tiers:
                return funnel_id
        
        # Default funnels
        defaults = {
            OfferType.B2B_LUXURY_ECOM: "b2b_luxury_demo",
            OfferType.AI_FASHION_ARTISTS: "ai_artists_trial",
            OfferType.UGC_ROBOT: "ugc_demo",
            OfferType.CUSTOM_AUTOMATION: "automation_audit",
            OfferType.AFFILIATE_CLICKFUNNEL: "affiliate_optin",
            OfferType.B2C_LUXURY_ECOM: "b2c_luxury_checkout",
        }
        
        return defaults.get(offer_type, "default")
    
    def _select_channels(
        self,
        lead: Lead,
        offer_type: OfferType,
        score: float,
        tier: QualificationTier,
    ) -> List[ChannelType]:
        """Select channels for outreach"""
        configs = self.channel_configs.get(offer_type, [])
        selected = []
        
        for config in sorted(configs, key=lambda x: x.priority):
            # Check score threshold
            if score < config.min_score:
                continue
            
            # Check consent if required
            if config.requires_consent:
                if config.channel_type in [ChannelType.EMAIL_NURTURE, ChannelType.EMAIL_WARM]:
                    if not lead.consent_email:
                        continue
                elif config.channel_type == ChannelType.PHONE_CALL:
                    if not lead.consent_phone:
                        continue
            
            # Check if we have required data
            if config.channel_type in [ChannelType.EMAIL_COLD, ChannelType.EMAIL_WARM, ChannelType.EMAIL_NURTURE]:
                if not lead.person or not lead.person.email:
                    continue
            
            if config.channel_type in [ChannelType.LINKEDIN_DM, ChannelType.LINKEDIN_CONNECTION]:
                if not lead.person or not lead.person.linkedin_url:
                    continue
            
            if config.channel_type == ChannelType.PHONE_CALL:
                if not lead.person or not lead.person.phone:
                    continue
            
            selected.append(config.channel_type)
            
            # Limit channels based on tier
            max_channels = {
                QualificationTier.TIER_1_HOT: 3,
                QualificationTier.TIER_2_WARM: 2,
                QualificationTier.TIER_3_COLD: 1,
                QualificationTier.TIER_4_UNQUALIFIED: 1,
            }
            
            if len(selected) >= max_channels.get(tier, 1):
                break
        
        return selected
    
    def _calculate_priority(
        self,
        tier: QualificationTier,
        score: float,
        lead: Lead,
    ) -> int:
        """Calculate lead priority (1 = highest)"""
        # Base priority from tier
        base = {
            QualificationTier.TIER_1_HOT: 1,
            QualificationTier.TIER_2_WARM: 2,
            QualificationTier.TIER_3_COLD: 3,
            QualificationTier.TIER_4_UNQUALIFIED: 4,
        }.get(tier, 4)
        
        # Boost for high-value signals
        high_value_signals = {
            SignalType.DEMO_REQUEST,
            SignalType.VENDOR_SEARCH,
            SignalType.PRICING_VIEW,
        }
        
        has_high_value = any(
            s.signal_type in high_value_signals
            for s in lead.signals
        )
        
        if has_high_value and base > 1:
            base -= 1
        
        return base
    
    def _check_human_review(
        self,
        lead: Lead,
        score: float,
        offer_type: OfferType,
    ) -> tuple:
        """Check if human review is needed"""
        from shared.utils.config import get_settings
        settings = get_settings()
        
        # High-value potential deals
        if lead.company and lead.company.annual_revenue:
            if lead.company.annual_revenue > settings.high_value_deal_threshold:
                return True, "high_value_potential"
        
        # Large companies
        if lead.company and lead.company.employee_count:
            if lead.company.employee_count > 500:
                return True, "enterprise_account"
        
        # Edge cases - very high score but missing data
        if score > 80 and (not lead.person or not lead.person.email):
            return True, "high_score_missing_contact"
        
        return False, None
    
    def _generate_reason(
        self,
        lead: Lead,
        offer_type: OfferType,
        tier: QualificationTier,
        channels: List[ChannelType],
    ) -> str:
        """Generate human-readable routing reason"""
        parts = []
        
        # Offer reason
        if lead.company and lead.company.industry:
            parts.append(f"Industry match: {lead.company.industry}")
        
        if lead.person and lead.person.title:
            parts.append(f"Role: {lead.person.title}")
        
        # Signal reasons
        signal_types = {s.signal_type for s in lead.signals}
        if SignalType.JOB_POSTING in signal_types:
            parts.append("Active hiring")
        if SignalType.FUNDING_ANNOUNCEMENT in signal_types:
            parts.append("Recent funding")
        if SignalType.VENDOR_SEARCH in signal_types:
            parts.append("Actively searching")
        
        # Channel reason
        if channels:
            parts.append(f"Channels: {', '.join(c.value for c in channels)}")
        
        return "; ".join(parts) or "Default routing"
