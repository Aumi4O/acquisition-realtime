"""
Funnel Manager - Orchestrates funnel operations
"""
from datetime import datetime
from typing import Any, Dict, List, Optional
from dataclasses import dataclass

from shared.schemas.entities import OfferType, QualificationTier, Lead
from shared.utils.logging import get_logger

from .clickfunnels import ClickFunnelsClient

logger = get_logger(__name__)


@dataclass
class FunnelEntry:
    """Result of funnel entry"""
    success: bool
    funnel_id: str
    contact_id: Optional[str] = None
    error: Optional[str] = None


@dataclass
class FunnelConfig:
    """Funnel configuration"""
    funnel_id: str
    cf_funnel_id: str  # ClickFunnels funnel ID
    name: str
    offer_type: OfferType
    entry_tags: List[str]
    target_tiers: List[QualificationTier]


# Funnel configurations mapped to ClickFunnels
FUNNEL_MAPPINGS = {
    "b2b_luxury_demo": FunnelConfig(
        funnel_id="b2b_luxury_demo",
        cf_funnel_id="cf_funnel_123",  # Replace with actual CF funnel ID
        name="B2B Luxury Demo Funnel",
        offer_type=OfferType.B2B_LUXURY_ECOM,
        entry_tags=["b2b_lead", "luxury", "demo_request"],
        target_tiers=[QualificationTier.TIER_1_HOT, QualificationTier.TIER_2_WARM],
    ),
    "ai_artists_trial": FunnelConfig(
        funnel_id="ai_artists_trial",
        cf_funnel_id="cf_funnel_456",
        name="AI Artists Trial Funnel",
        offer_type=OfferType.AI_FASHION_ARTISTS,
        entry_tags=["ai_artists", "trial"],
        target_tiers=[QualificationTier.TIER_1_HOT, QualificationTier.TIER_2_WARM],
    ),
    "ugc_demo": FunnelConfig(
        funnel_id="ugc_demo",
        cf_funnel_id="cf_funnel_789",
        name="UGC Robot Demo Funnel",
        offer_type=OfferType.UGC_ROBOT,
        entry_tags=["ugc_robot", "demo"],
        target_tiers=[QualificationTier.TIER_1_HOT, QualificationTier.TIER_2_WARM],
    ),
    "automation_audit": FunnelConfig(
        funnel_id="automation_audit",
        cf_funnel_id="cf_funnel_101",
        name="Automation Audit Funnel",
        offer_type=OfferType.CUSTOM_AUTOMATION,
        entry_tags=["automation", "audit"],
        target_tiers=[QualificationTier.TIER_1_HOT, QualificationTier.TIER_2_WARM],
    ),
    "affiliate_optin": FunnelConfig(
        funnel_id="affiliate_optin",
        cf_funnel_id="cf_funnel_102",
        name="Affiliate Opt-in Funnel",
        offer_type=OfferType.AFFILIATE_CLICKFUNNEL,
        entry_tags=["affiliate", "optin"],
        target_tiers=[
            QualificationTier.TIER_1_HOT,
            QualificationTier.TIER_2_WARM,
            QualificationTier.TIER_3_COLD,
        ],
    ),
}


class FunnelManager:
    """
    Manages funnel operations
    
    Responsibilities:
    - Add leads to appropriate funnels
    - Track funnel progress
    - Handle funnel events
    """
    
    def __init__(self, cf_client: Optional[ClickFunnelsClient] = None):
        self.cf_client = cf_client
        self.funnel_configs = FUNNEL_MAPPINGS
    
    async def enter_funnel(
        self,
        lead_data: Dict[str, Any],
        funnel_id: str,
        additional_tags: List[str] = None,
    ) -> FunnelEntry:
        """
        Add lead to a funnel
        
        Args:
            lead_data: Lead information
            funnel_id: Internal funnel ID
            additional_tags: Extra tags to add
            
        Returns:
            FunnelEntry result
        """
        config = self.funnel_configs.get(funnel_id)
        if not config:
            return FunnelEntry(
                success=False,
                funnel_id=funnel_id,
                error=f"Unknown funnel: {funnel_id}",
            )
        
        email = lead_data.get("email")
        if not email:
            return FunnelEntry(
                success=False,
                funnel_id=funnel_id,
                error="No email provided",
            )
        
        # Prepare tags
        tags = list(config.entry_tags)
        if additional_tags:
            tags.extend(additional_tags)
        
        # Add offer-specific tag
        tags.append(f"offer_{config.offer_type.value}")
        
        # Add timestamp tag
        tags.append(f"entered_{datetime.utcnow().strftime('%Y%m%d')}")
        
        if self.cf_client:
            try:
                # Check if contact exists
                existing = await self.cf_client.find_contact_by_email(email)
                
                if existing:
                    contact_id = existing.get("id")
                    # Add tags to existing contact
                    await self.cf_client.add_tags(contact_id, tags)
                else:
                    # Create new contact
                    result = await self.cf_client.create_contact(
                        email=email,
                        first_name=lead_data.get("first_name"),
                        last_name=lead_data.get("last_name"),
                        phone=lead_data.get("phone"),
                        tags=tags,
                        custom_fields={
                            "lead_id": lead_data.get("lead_id"),
                            "company": lead_data.get("company_name"),
                            "source": lead_data.get("source", "acquisition_agent"),
                        },
                    )
                    
                    if "error" in result:
                        return FunnelEntry(
                            success=False,
                            funnel_id=funnel_id,
                            error=result["error"],
                        )
                    
                    contact_id = result.get("contact", {}).get("id")
                
                # Add to funnel
                if contact_id:
                    await self.cf_client.add_to_funnel(
                        contact_id=contact_id,
                        funnel_id=config.cf_funnel_id,
                    )
                
                logger.info(
                    f"Added {email} to funnel {funnel_id} "
                    f"(CF: {config.cf_funnel_id})"
                )
                
                return FunnelEntry(
                    success=True,
                    funnel_id=funnel_id,
                    contact_id=contact_id,
                )
                
            except Exception as e:
                logger.error(f"Failed to add to funnel: {e}")
                return FunnelEntry(
                    success=False,
                    funnel_id=funnel_id,
                    error=str(e),
                )
        else:
            # Mock mode
            logger.info(
                f"[MOCK] Would add {email} to funnel {funnel_id} "
                f"with tags {tags}"
            )
            return FunnelEntry(
                success=True,
                funnel_id=funnel_id,
                contact_id="mock_contact_id",
            )
    
    def get_funnel_for_offer(
        self,
        offer_type: OfferType,
        tier: QualificationTier,
    ) -> Optional[str]:
        """Get appropriate funnel for offer and tier"""
        for funnel_id, config in self.funnel_configs.items():
            if config.offer_type == offer_type and tier in config.target_tiers:
                return funnel_id
        return None
    
    def get_funnel_config(self, funnel_id: str) -> Optional[FunnelConfig]:
        """Get funnel configuration"""
        return self.funnel_configs.get(funnel_id)
    
    async def get_funnel_stats(self, funnel_id: str) -> Dict[str, Any]:
        """Get funnel statistics"""
        config = self.funnel_configs.get(funnel_id)
        if not config:
            return {"error": "Unknown funnel"}
        
        if self.cf_client:
            try:
                funnel = await self.cf_client.get_funnel(config.cf_funnel_id)
                if funnel:
                    return {
                        "funnel_id": funnel_id,
                        "cf_funnel_id": config.cf_funnel_id,
                        "name": config.name,
                        "stats": funnel.get("stats", {}),
                    }
            except Exception as e:
                logger.error(f"Failed to get funnel stats: {e}")
        
        return {
            "funnel_id": funnel_id,
            "name": config.name,
            "stats": {"mock": True},
        }
