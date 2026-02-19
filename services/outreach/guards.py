"""
Guardrails - Deliverability and consent protection
"""
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from shared.schemas.database import ActionDB, DeliverabilityMetricsDB, LeadDB
from shared.schemas.entities import ChannelType
from shared.utils.config import get_settings
from shared.utils.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


class GuardrailResult(Enum):
    ALLOWED = "allowed"
    BLOCKED = "blocked"
    RATE_LIMITED = "rate_limited"
    CONSENT_REQUIRED = "consent_required"


@dataclass
class GuardrailCheck:
    """Result of guardrail check"""
    result: GuardrailResult
    reason: str
    wait_until: Optional[datetime] = None
    details: Dict[str, Any] = None


class DeliverabilityGuard:
    """
    Protects email deliverability
    
    Monitors:
    - Daily/hourly sending limits per domain
    - Bounce rates
    - Complaint rates
    - Domain reputation
    """
    
    def __init__(self, session: AsyncSession):
        self.session = session
        
        # Limits from settings
        self.daily_limit = settings.daily_email_limit_per_domain
        self.hourly_limit = settings.hourly_email_limit_per_domain
        self.max_bounce_rate = settings.max_bounce_rate
        self.max_complaint_rate = settings.max_complaint_rate
    
    async def check(
        self,
        domain: str,
        channel: ChannelType,
    ) -> GuardrailCheck:
        """
        Check if sending is allowed
        
        Args:
            domain: Sending domain
            channel: Channel type
            
        Returns:
            GuardrailCheck with result
        """
        # Only check email channels
        if channel not in [ChannelType.EMAIL_COLD, ChannelType.EMAIL_WARM, ChannelType.EMAIL_NURTURE]:
            return GuardrailCheck(
                result=GuardrailResult.ALLOWED,
                reason="Non-email channel",
            )
        
        # Check daily limit
        daily_check = await self._check_daily_limit(domain)
        if daily_check.result != GuardrailResult.ALLOWED:
            return daily_check
        
        # Check hourly limit
        hourly_check = await self._check_hourly_limit(domain)
        if hourly_check.result != GuardrailResult.ALLOWED:
            return hourly_check
        
        # Check bounce rate
        bounce_check = await self._check_bounce_rate(domain)
        if bounce_check.result != GuardrailResult.ALLOWED:
            return bounce_check
        
        # Check complaint rate
        complaint_check = await self._check_complaint_rate(domain)
        if complaint_check.result != GuardrailResult.ALLOWED:
            return complaint_check
        
        return GuardrailCheck(
            result=GuardrailResult.ALLOWED,
            reason="All checks passed",
        )
    
    async def _check_daily_limit(self, domain: str) -> GuardrailCheck:
        """Check daily sending limit"""
        today = datetime.utcnow().date()
        
        query = (
            select(func.count(ActionDB.id))
            .where(
                ActionDB.channel.in_([
                    ChannelType.EMAIL_COLD,
                    ChannelType.EMAIL_WARM,
                    ChannelType.EMAIL_NURTURE,
                ]),
                func.date(ActionDB.executed_at) == today,
            )
        )
        
        result = await self.session.execute(query)
        count = result.scalar() or 0
        
        if count >= self.daily_limit:
            # Calculate when limit resets
            tomorrow = datetime.combine(
                today + timedelta(days=1),
                datetime.min.time()
            )
            
            return GuardrailCheck(
                result=GuardrailResult.RATE_LIMITED,
                reason=f"Daily limit reached ({count}/{self.daily_limit})",
                wait_until=tomorrow,
                details={"sent_today": count, "limit": self.daily_limit},
            )
        
        return GuardrailCheck(
            result=GuardrailResult.ALLOWED,
            reason="Within daily limit",
            details={"sent_today": count, "limit": self.daily_limit},
        )
    
    async def _check_hourly_limit(self, domain: str) -> GuardrailCheck:
        """Check hourly sending limit"""
        hour_ago = datetime.utcnow() - timedelta(hours=1)
        
        query = (
            select(func.count(ActionDB.id))
            .where(
                ActionDB.channel.in_([
                    ChannelType.EMAIL_COLD,
                    ChannelType.EMAIL_WARM,
                    ChannelType.EMAIL_NURTURE,
                ]),
                ActionDB.executed_at >= hour_ago,
            )
        )
        
        result = await self.session.execute(query)
        count = result.scalar() or 0
        
        if count >= self.hourly_limit:
            return GuardrailCheck(
                result=GuardrailResult.RATE_LIMITED,
                reason=f"Hourly limit reached ({count}/{self.hourly_limit})",
                wait_until=datetime.utcnow() + timedelta(minutes=10),
                details={"sent_this_hour": count, "limit": self.hourly_limit},
            )
        
        return GuardrailCheck(
            result=GuardrailResult.ALLOWED,
            reason="Within hourly limit",
        )
    
    async def _check_bounce_rate(self, domain: str) -> GuardrailCheck:
        """Check bounce rate"""
        # Get recent metrics
        week_ago = datetime.utcnow() - timedelta(days=7)
        
        query = (
            select(
                func.sum(DeliverabilityMetricsDB.emails_sent),
                func.sum(DeliverabilityMetricsDB.emails_bounced),
            )
            .where(
                DeliverabilityMetricsDB.domain == domain,
                DeliverabilityMetricsDB.date >= week_ago,
            )
        )
        
        result = await self.session.execute(query)
        row = result.one_or_none()
        
        if row and row[0] and row[0] > 0:
            sent = row[0]
            bounced = row[1] or 0
            bounce_rate = bounced / sent
            
            if bounce_rate > self.max_bounce_rate:
                return GuardrailCheck(
                    result=GuardrailResult.BLOCKED,
                    reason=f"Bounce rate too high ({bounce_rate:.1%})",
                    details={
                        "bounce_rate": bounce_rate,
                        "max_allowed": self.max_bounce_rate,
                        "sent": sent,
                        "bounced": bounced,
                    },
                )
        
        return GuardrailCheck(
            result=GuardrailResult.ALLOWED,
            reason="Bounce rate OK",
        )
    
    async def _check_complaint_rate(self, domain: str) -> GuardrailCheck:
        """Check spam complaint rate"""
        week_ago = datetime.utcnow() - timedelta(days=7)
        
        query = (
            select(
                func.sum(DeliverabilityMetricsDB.emails_sent),
                func.sum(DeliverabilityMetricsDB.emails_complained),
            )
            .where(
                DeliverabilityMetricsDB.domain == domain,
                DeliverabilityMetricsDB.date >= week_ago,
            )
        )
        
        result = await self.session.execute(query)
        row = result.one_or_none()
        
        if row and row[0] and row[0] > 0:
            sent = row[0]
            complained = row[1] or 0
            complaint_rate = complained / sent
            
            if complaint_rate > self.max_complaint_rate:
                return GuardrailCheck(
                    result=GuardrailResult.BLOCKED,
                    reason=f"Complaint rate too high ({complaint_rate:.2%})",
                    details={
                        "complaint_rate": complaint_rate,
                        "max_allowed": self.max_complaint_rate,
                    },
                )
        
        return GuardrailCheck(
            result=GuardrailResult.ALLOWED,
            reason="Complaint rate OK",
        )
    
    async def record_send(self, domain: str) -> None:
        """Record an email send"""
        today = datetime.utcnow().date()
        
        # Upsert metrics
        query = select(DeliverabilityMetricsDB).where(
            DeliverabilityMetricsDB.domain == domain,
            func.date(DeliverabilityMetricsDB.date) == today,
        )
        result = await self.session.execute(query)
        metrics = result.scalar_one_or_none()
        
        if metrics:
            metrics.emails_sent += 1
        else:
            metrics = DeliverabilityMetricsDB(
                domain=domain,
                date=datetime.utcnow(),
                emails_sent=1,
            )
            self.session.add(metrics)
    
    async def record_bounce(self, domain: str) -> None:
        """Record a bounce"""
        today = datetime.utcnow().date()
        
        query = select(DeliverabilityMetricsDB).where(
            DeliverabilityMetricsDB.domain == domain,
            func.date(DeliverabilityMetricsDB.date) == today,
        )
        result = await self.session.execute(query)
        metrics = result.scalar_one_or_none()
        
        if metrics:
            metrics.emails_bounced += 1
    
    async def record_complaint(self, domain: str) -> None:
        """Record a spam complaint"""
        today = datetime.utcnow().date()
        
        query = select(DeliverabilityMetricsDB).where(
            DeliverabilityMetricsDB.domain == domain,
            func.date(DeliverabilityMetricsDB.date) == today,
        )
        result = await self.session.execute(query)
        metrics = result.scalar_one_or_none()
        
        if metrics:
            metrics.emails_complained += 1


class ConsentGuard:
    """
    Ensures consent compliance
    
    Checks:
    - Opt-in status by channel
    - Unsubscribe status
    - Legal basis for contact
    """
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def check(
        self,
        lead_id: str,
        channel: ChannelType,
    ) -> GuardrailCheck:
        """
        Check if we have consent to contact
        
        Args:
            lead_id: Lead to check
            channel: Channel to use
            
        Returns:
            GuardrailCheck with result
        """
        # Load lead
        query = select(LeadDB).where(LeadDB.id == lead_id)
        result = await self.session.execute(query)
        lead = result.scalar_one_or_none()
        
        if not lead:
            return GuardrailCheck(
                result=GuardrailResult.BLOCKED,
                reason="Lead not found",
            )
        
        # Check channel-specific consent
        if channel in [ChannelType.EMAIL_WARM, ChannelType.EMAIL_NURTURE]:
            # Warm/nurture emails require explicit consent
            if not lead.consent_email:
                return GuardrailCheck(
                    result=GuardrailResult.CONSENT_REQUIRED,
                    reason="Email consent not recorded",
                )
        
        if channel == ChannelType.PHONE_CALL:
            if not lead.consent_phone:
                return GuardrailCheck(
                    result=GuardrailResult.CONSENT_REQUIRED,
                    reason="Phone consent not recorded",
                )
        
        if channel == ChannelType.SMS:
            if not lead.consent_phone:  # SMS uses phone consent
                return GuardrailCheck(
                    result=GuardrailResult.CONSENT_REQUIRED,
                    reason="SMS consent not recorded",
                )
        
        # Cold email - check legitimate interest basis
        if channel == ChannelType.EMAIL_COLD:
            # Cold email allowed under legitimate interest
            # But check for explicit opt-out
            consent_data = lead.consent_data or {}
            if consent_data.get("email_opt_out"):
                return GuardrailCheck(
                    result=GuardrailResult.BLOCKED,
                    reason="Lead has opted out of email",
                )
        
        return GuardrailCheck(
            result=GuardrailResult.ALLOWED,
            reason="Consent verified",
        )
    
    async def record_consent(
        self,
        lead_id: str,
        channel: str,
        consent: bool,
        source: str,
    ) -> None:
        """Record consent status"""
        query = select(LeadDB).where(LeadDB.id == lead_id)
        result = await self.session.execute(query)
        lead = result.scalar_one_or_none()
        
        if not lead:
            return
        
        if channel == "email":
            lead.consent_email = consent
        elif channel == "phone":
            lead.consent_phone = consent
        
        lead.consent_recorded_at = datetime.utcnow()
        
        # Update consent data
        consent_data = lead.consent_data or {}
        consent_data[f"{channel}_consent"] = consent
        consent_data[f"{channel}_consent_source"] = source
        consent_data[f"{channel}_consent_at"] = datetime.utcnow().isoformat()
        lead.consent_data = consent_data


class OutreachGuardrails:
    """
    Combined guardrails for outreach
    """
    
    def __init__(self, session: AsyncSession):
        self.deliverability = DeliverabilityGuard(session)
        self.consent = ConsentGuard(session)
        self.session = session
    
    async def check_all(
        self,
        lead_id: str,
        channel: ChannelType,
        sending_domain: str,
    ) -> GuardrailCheck:
        """
        Run all guardrail checks
        
        Returns first blocking check or ALLOWED
        """
        # Check consent first
        consent_check = await self.consent.check(lead_id, channel)
        if consent_check.result != GuardrailResult.ALLOWED:
            logger.warning(
                f"Consent check failed for lead {lead_id}: {consent_check.reason}"
            )
            return consent_check
        
        # Check deliverability
        deliverability_check = await self.deliverability.check(sending_domain, channel)
        if deliverability_check.result != GuardrailResult.ALLOWED:
            logger.warning(
                f"Deliverability check failed for {sending_domain}: {deliverability_check.reason}"
            )
            return deliverability_check
        
        # Check outreach frequency for this lead
        frequency_check = await self._check_outreach_frequency(lead_id, channel)
        if frequency_check.result != GuardrailResult.ALLOWED:
            return frequency_check
        
        return GuardrailCheck(
            result=GuardrailResult.ALLOWED,
            reason="All guardrails passed",
        )
    
    async def _check_outreach_frequency(
        self,
        lead_id: str,
        channel: ChannelType,
    ) -> GuardrailCheck:
        """Check if we're contacting this lead too frequently"""
        # Don't send more than 1 email per day to same lead
        day_ago = datetime.utcnow() - timedelta(days=1)
        
        query = (
            select(func.count(ActionDB.id))
            .where(
                ActionDB.lead_id == lead_id,
                ActionDB.channel == channel,
                ActionDB.executed_at >= day_ago,
            )
        )
        
        result = await self.session.execute(query)
        count = result.scalar() or 0
        
        if count > 0:
            return GuardrailCheck(
                result=GuardrailResult.RATE_LIMITED,
                reason=f"Already contacted via {channel.value} today",
                wait_until=datetime.utcnow() + timedelta(days=1),
            )
        
        # Don't send more than 3 emails per week
        week_ago = datetime.utcnow() - timedelta(days=7)
        
        query = (
            select(func.count(ActionDB.id))
            .where(
                ActionDB.lead_id == lead_id,
                ActionDB.channel.in_([
                    ChannelType.EMAIL_COLD,
                    ChannelType.EMAIL_WARM,
                    ChannelType.EMAIL_NURTURE,
                ]),
                ActionDB.executed_at >= week_ago,
            )
        )
        
        result = await self.session.execute(query)
        count = result.scalar() or 0
        
        if count >= 3:
            return GuardrailCheck(
                result=GuardrailResult.RATE_LIMITED,
                reason="Weekly email limit reached for this lead",
                wait_until=datetime.utcnow() + timedelta(days=3),
            )
        
        return GuardrailCheck(
            result=GuardrailResult.ALLOWED,
            reason="Frequency OK",
        )
