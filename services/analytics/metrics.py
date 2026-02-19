"""
Metrics Collection and KPI Calculation
"""
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from dataclasses import dataclass
from enum import Enum

from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from shared.schemas.database import (
    LeadDB, SignalDB, ActionDB, OutcomeDB,
    DeliverabilityMetricsDB, ExperimentDB
)
from shared.schemas.entities import (
    OfferType, QualificationTier, ChannelType, LeadStatus
)
from shared.utils.logging import get_logger

logger = get_logger(__name__)


class MetricPeriod(str, Enum):
    TODAY = "today"
    YESTERDAY = "yesterday"
    LAST_7_DAYS = "last_7_days"
    LAST_30_DAYS = "last_30_days"
    THIS_MONTH = "this_month"
    LAST_MONTH = "last_month"


@dataclass
class MetricValue:
    """A single metric value"""
    name: str
    value: float
    unit: str
    period: MetricPeriod
    change_pct: Optional[float] = None  # vs previous period
    breakdown: Dict[str, float] = None


class MetricsCollector:
    """
    Collects and aggregates metrics from the database
    """
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    def _get_period_dates(self, period: MetricPeriod) -> tuple:
        """Get start and end dates for period"""
        now = datetime.utcnow()
        today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        
        if period == MetricPeriod.TODAY:
            return today, now
        elif period == MetricPeriod.YESTERDAY:
            return today - timedelta(days=1), today
        elif period == MetricPeriod.LAST_7_DAYS:
            return today - timedelta(days=7), now
        elif period == MetricPeriod.LAST_30_DAYS:
            return today - timedelta(days=30), now
        elif period == MetricPeriod.THIS_MONTH:
            start = today.replace(day=1)
            return start, now
        elif period == MetricPeriod.LAST_MONTH:
            this_month = today.replace(day=1)
            last_month = (this_month - timedelta(days=1)).replace(day=1)
            return last_month, this_month
        
        return today - timedelta(days=7), now
    
    # ============== Signal Metrics ==============
    
    async def get_signals_count(
        self,
        period: MetricPeriod = MetricPeriod.LAST_7_DAYS,
        by_type: bool = False,
        by_source: bool = False,
    ) -> MetricValue:
        """Get count of signals"""
        start, end = self._get_period_dates(period)
        
        query = (
            select(func.count(SignalDB.id))
            .where(SignalDB.detected_at.between(start, end))
        )
        
        result = await self.session.execute(query)
        count = result.scalar() or 0
        
        breakdown = {}
        
        if by_type:
            type_query = (
                select(SignalDB.signal_type, func.count(SignalDB.id))
                .where(SignalDB.detected_at.between(start, end))
                .group_by(SignalDB.signal_type)
            )
            type_result = await self.session.execute(type_query)
            breakdown["by_type"] = {
                str(row[0].value): row[1] for row in type_result.all()
            }
        
        if by_source:
            source_query = (
                select(SignalDB.source, func.count(SignalDB.id))
                .where(SignalDB.detected_at.between(start, end))
                .group_by(SignalDB.source)
            )
            source_result = await self.session.execute(source_query)
            breakdown["by_source"] = {
                row[0]: row[1] for row in source_result.all()
            }
        
        return MetricValue(
            name="signals_count",
            value=count,
            unit="signals",
            period=period,
            breakdown=breakdown if breakdown else None,
        )
    
    # ============== Lead Metrics ==============
    
    async def get_leads_count(
        self,
        period: MetricPeriod = MetricPeriod.LAST_7_DAYS,
        by_status: bool = False,
        by_tier: bool = False,
        by_offer: bool = False,
    ) -> MetricValue:
        """Get count of leads"""
        start, end = self._get_period_dates(period)
        
        query = (
            select(func.count(LeadDB.id))
            .where(LeadDB.created_at.between(start, end))
        )
        
        result = await self.session.execute(query)
        count = result.scalar() or 0
        
        breakdown = {}
        
        if by_status:
            status_query = (
                select(LeadDB.status, func.count(LeadDB.id))
                .where(LeadDB.created_at.between(start, end))
                .group_by(LeadDB.status)
            )
            status_result = await self.session.execute(status_query)
            breakdown["by_status"] = {
                str(row[0].value) if row[0] else "unknown": row[1] 
                for row in status_result.all()
            }
        
        if by_tier:
            tier_query = (
                select(LeadDB.qualification_tier, func.count(LeadDB.id))
                .where(LeadDB.created_at.between(start, end))
                .group_by(LeadDB.qualification_tier)
            )
            tier_result = await self.session.execute(tier_query)
            breakdown["by_tier"] = {
                str(row[0].value) if row[0] else "unknown": row[1]
                for row in tier_result.all()
            }
        
        if by_offer:
            offer_query = (
                select(LeadDB.assigned_offer, func.count(LeadDB.id))
                .where(LeadDB.created_at.between(start, end))
                .group_by(LeadDB.assigned_offer)
            )
            offer_result = await self.session.execute(offer_query)
            breakdown["by_offer"] = {
                str(row[0].value) if row[0] else "unassigned": row[1]
                for row in offer_result.all()
            }
        
        return MetricValue(
            name="leads_count",
            value=count,
            unit="leads",
            period=period,
            breakdown=breakdown if breakdown else None,
        )
    
    async def get_qualified_leads_count(
        self,
        period: MetricPeriod = MetricPeriod.LAST_7_DAYS,
    ) -> MetricValue:
        """Get count of qualified leads (Tier 1 + Tier 2)"""
        start, end = self._get_period_dates(period)
        
        query = (
            select(func.count(LeadDB.id))
            .where(
                LeadDB.created_at.between(start, end),
                LeadDB.qualification_tier.in_([
                    QualificationTier.TIER_1_HOT,
                    QualificationTier.TIER_2_WARM,
                ])
            )
        )
        
        result = await self.session.execute(query)
        count = result.scalar() or 0
        
        return MetricValue(
            name="qualified_leads_count",
            value=count,
            unit="leads",
            period=period,
        )
    
    # ============== Outreach Metrics ==============
    
    async def get_outreach_metrics(
        self,
        period: MetricPeriod = MetricPeriod.LAST_7_DAYS,
    ) -> Dict[str, MetricValue]:
        """Get outreach metrics"""
        start, end = self._get_period_dates(period)
        
        # Sent count
        sent_query = (
            select(func.count(ActionDB.id))
            .where(
                ActionDB.executed_at.between(start, end),
                ActionDB.action_type == "email_sent",
            )
        )
        sent_result = await self.session.execute(sent_query)
        sent = sent_result.scalar() or 0
        
        # Delivered count
        delivered_query = (
            select(func.count(ActionDB.id))
            .where(
                ActionDB.executed_at.between(start, end),
                ActionDB.delivered == True,
            )
        )
        delivered_result = await self.session.execute(delivered_query)
        delivered = delivered_result.scalar() or 0
        
        # Opened count
        opened_query = (
            select(func.count(ActionDB.id))
            .where(
                ActionDB.executed_at.between(start, end),
                ActionDB.opened == True,
            )
        )
        opened_result = await self.session.execute(opened_query)
        opened = opened_result.scalar() or 0
        
        # Clicked count
        clicked_query = (
            select(func.count(ActionDB.id))
            .where(
                ActionDB.executed_at.between(start, end),
                ActionDB.clicked == True,
            )
        )
        clicked_result = await self.session.execute(clicked_query)
        clicked = clicked_result.scalar() or 0
        
        # Replied count
        replied_query = (
            select(func.count(ActionDB.id))
            .where(
                ActionDB.executed_at.between(start, end),
                ActionDB.replied == True,
            )
        )
        replied_result = await self.session.execute(replied_query)
        replied = replied_result.scalar() or 0
        
        return {
            "sent": MetricValue("emails_sent", sent, "emails", period),
            "delivered": MetricValue("emails_delivered", delivered, "emails", period),
            "opened": MetricValue("emails_opened", opened, "emails", period),
            "clicked": MetricValue("emails_clicked", clicked, "emails", period),
            "replied": MetricValue("emails_replied", replied, "emails", period),
            "delivery_rate": MetricValue(
                "delivery_rate",
                (delivered / sent * 100) if sent > 0 else 0,
                "%",
                period,
            ),
            "open_rate": MetricValue(
                "open_rate",
                (opened / delivered * 100) if delivered > 0 else 0,
                "%",
                period,
            ),
            "click_rate": MetricValue(
                "click_rate",
                (clicked / opened * 100) if opened > 0 else 0,
                "%",
                period,
            ),
            "reply_rate": MetricValue(
                "reply_rate",
                (replied / sent * 100) if sent > 0 else 0,
                "%",
                period,
            ),
        }
    
    # ============== Outcome Metrics ==============
    
    async def get_outcome_metrics(
        self,
        period: MetricPeriod = MetricPeriod.LAST_7_DAYS,
    ) -> Dict[str, MetricValue]:
        """Get outcome metrics"""
        start, end = self._get_period_dates(period)
        
        # Meetings booked
        meetings_query = (
            select(func.count(OutcomeDB.id))
            .where(
                OutcomeDB.occurred_at.between(start, end),
                OutcomeDB.outcome_type == "meeting_booked",
            )
        )
        meetings_result = await self.session.execute(meetings_query)
        meetings = meetings_result.scalar() or 0
        
        # Deals won
        deals_query = (
            select(func.count(OutcomeDB.id))
            .where(
                OutcomeDB.occurred_at.between(start, end),
                OutcomeDB.outcome_type == "deal_won",
            )
        )
        deals_result = await self.session.execute(deals_query)
        deals = deals_result.scalar() or 0
        
        # Revenue
        revenue_query = (
            select(func.sum(OutcomeDB.revenue))
            .where(
                OutcomeDB.occurred_at.between(start, end),
                OutcomeDB.revenue.isnot(None),
            )
        )
        revenue_result = await self.session.execute(revenue_query)
        revenue = revenue_result.scalar() or 0
        
        return {
            "meetings_booked": MetricValue("meetings_booked", meetings, "meetings", period),
            "deals_won": MetricValue("deals_won", deals, "deals", period),
            "revenue": MetricValue("revenue", revenue, "$", period),
        }


class KPICalculator:
    """
    Calculates key performance indicators
    """
    
    def __init__(self, metrics_collector: MetricsCollector):
        self.collector = metrics_collector
    
    async def get_pipeline_kpis(
        self,
        period: MetricPeriod = MetricPeriod.LAST_7_DAYS,
    ) -> Dict[str, Any]:
        """Get pipeline KPIs"""
        signals = await self.collector.get_signals_count(period)
        leads = await self.collector.get_leads_count(period, by_tier=True)
        qualified = await self.collector.get_qualified_leads_count(period)
        outreach = await self.collector.get_outreach_metrics(period)
        outcomes = await self.collector.get_outcome_metrics(period)
        
        # Calculate conversion rates
        signal_to_lead = (
            (leads.value / signals.value * 100) 
            if signals.value > 0 else 0
        )
        
        lead_to_qualified = (
            (qualified.value / leads.value * 100)
            if leads.value > 0 else 0
        )
        
        qualified_to_meeting = (
            (outcomes["meetings_booked"].value / qualified.value * 100)
            if qualified.value > 0 else 0
        )
        
        meeting_to_deal = (
            (outcomes["deals_won"].value / outcomes["meetings_booked"].value * 100)
            if outcomes["meetings_booked"].value > 0 else 0
        )
        
        return {
            "period": period.value,
            "funnel": {
                "signals": signals.value,
                "leads": leads.value,
                "qualified_leads": qualified.value,
                "meetings": outcomes["meetings_booked"].value,
                "deals": outcomes["deals_won"].value,
            },
            "conversion_rates": {
                "signal_to_lead": round(signal_to_lead, 1),
                "lead_to_qualified": round(lead_to_qualified, 1),
                "qualified_to_meeting": round(qualified_to_meeting, 1),
                "meeting_to_deal": round(meeting_to_deal, 1),
            },
            "outreach": {
                "sent": outreach["sent"].value,
                "delivery_rate": round(outreach["delivery_rate"].value, 1),
                "open_rate": round(outreach["open_rate"].value, 1),
                "reply_rate": round(outreach["reply_rate"].value, 1),
            },
            "revenue": {
                "total": outcomes["revenue"].value,
                "per_deal": (
                    outcomes["revenue"].value / outcomes["deals_won"].value
                    if outcomes["deals_won"].value > 0 else 0
                ),
            },
            "breakdown": {
                "leads_by_tier": leads.breakdown.get("by_tier", {}) if leads.breakdown else {},
            },
        }
    
    async def get_offer_kpis(
        self,
        offer_type: OfferType,
        period: MetricPeriod = MetricPeriod.LAST_7_DAYS,
    ) -> Dict[str, Any]:
        """Get KPIs for specific offer"""
        # Would filter all metrics by offer_type
        # Simplified for now
        return {
            "offer_type": offer_type.value,
            "period": period.value,
            "leads": 0,
            "qualified": 0,
            "meetings": 0,
            "deals": 0,
            "revenue": 0,
        }
