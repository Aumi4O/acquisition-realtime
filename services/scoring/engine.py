"""
Scoring Engine - Main scoring orchestrator
"""
from datetime import datetime
from typing import Any, Dict, List, Optional

from shared.schemas.entities import (
    Lead, Signal, Company, Person,
    OfferType, QualificationTier, FitScore
)
from shared.utils.logging import get_logger

from .rules import ScoringRules, ICPMatcher, SignalScorer

logger = get_logger(__name__)


class ScoreCalculator:
    """
    Calculates and manages lead scores
    """
    
    def __init__(self):
        self.rules = ScoringRules()
    
    def calculate_score(
        self,
        lead: Lead,
        offer_type: Optional[OfferType] = None,
    ) -> FitScore:
        """
        Calculate comprehensive score for lead
        
        Args:
            lead: Lead to score
            offer_type: Specific offer to score against (optional)
            
        Returns:
            FitScore with full breakdown
        """
        result = self.rules.calculate_total_score(lead, offer_type)
        
        return FitScore(
            lead_id=lead.id,
            
            # Tier 1: ICP match
            icp_match=result["icp_breakdown"].get("industry", 0) * 100,
            role_match=result["icp_breakdown"].get("role", 0) * 100,
            budget_proxy=result["icp_breakdown"].get("size", 0) * 100,
            urgency_signal=result["signal_breakdown"].get("intent_score", 0),
            
            # Tier 2: Signal strength
            signal_count_score=result["signal_breakdown"].get("signal_count_score", 0),
            signal_recency_score=result["signal_breakdown"].get("recency_score", 0),
            source_reliability_score=50,  # Default, can be enhanced
            
            # Tier 3: LLM-assisted (placeholder for future)
            pain_clarity_score=0,
            offer_fit_score=0,
            
            # Totals
            tier_1_score=result["fit_score"],
            tier_2_score=result["intent_score"],
            tier_3_score=0,
            total_score=result["total_score"],
            
            # Metadata
            scored_at=datetime.utcnow(),
            scoring_version="1.0",
            explanation=self._generate_explanation(result),
        )
    
    def _generate_explanation(self, result: Dict[str, Any]) -> str:
        """Generate human-readable score explanation"""
        parts = []
        
        tier = result["qualification_tier"]
        if tier == QualificationTier.TIER_1_HOT:
            parts.append("Hot lead - high fit and intent.")
        elif tier == QualificationTier.TIER_2_WARM:
            parts.append("Warm lead - good potential.")
        elif tier == QualificationTier.TIER_3_COLD:
            parts.append("Cold lead - needs nurturing.")
        else:
            parts.append("Unqualified - poor fit.")
        
        # Add specific insights
        icp = result["icp_breakdown"]
        if icp.get("industry", 0) > 0.8:
            parts.append("Strong industry match.")
        if icp.get("role", 0) > 0.8:
            parts.append("Decision maker role.")
        if icp.get("platform", 0) > 0.8:
            parts.append("Uses preferred platforms.")
        
        signals = result["signal_breakdown"]
        if signals.get("intent_score", 0) > 70:
            parts.append("High buying intent signals.")
        if signals.get("recency_score", 0) > 70:
            parts.append("Recent activity.")
        
        return " ".join(parts)
    
    def score_for_all_offers(self, lead: Lead) -> Dict[OfferType, FitScore]:
        """Score lead against all offers"""
        scores = {}
        
        for offer_type in OfferType:
            scores[offer_type] = self.calculate_score(lead, offer_type)
        
        return scores
    
    def find_best_offer(self, lead: Lead) -> tuple:
        """
        Find best offer for lead
        
        Returns:
            (best_offer_type, score)
        """
        scores = self.score_for_all_offers(lead)
        
        best_offer = None
        best_score = 0
        
        for offer_type, fit_score in scores.items():
            if fit_score.total_score > best_score:
                best_score = fit_score.total_score
                best_offer = offer_type
        
        return best_offer, best_score


class ScoringEngine:
    """
    Main scoring engine with batch processing and caching
    """
    
    def __init__(self):
        self.calculator = ScoreCalculator()
        self._score_cache: Dict[str, FitScore] = {}
    
    def score_lead(
        self,
        lead: Lead,
        offer_type: Optional[OfferType] = None,
        use_cache: bool = True,
    ) -> FitScore:
        """
        Score a single lead
        
        Args:
            lead: Lead to score
            offer_type: Specific offer (optional)
            use_cache: Whether to use cached scores
            
        Returns:
            FitScore
        """
        cache_key = f"{lead.id}:{offer_type.value if offer_type else 'best'}"
        
        if use_cache and cache_key in self._score_cache:
            cached = self._score_cache[cache_key]
            # Check if cache is still valid (less than 1 hour old)
            if (datetime.utcnow() - cached.scored_at).seconds < 3600:
                return cached
        
        score = self.calculator.calculate_score(lead, offer_type)
        self._score_cache[cache_key] = score
        
        return score
    
    def score_leads_batch(
        self,
        leads: List[Lead],
        offer_type: Optional[OfferType] = None,
    ) -> List[FitScore]:
        """Score multiple leads"""
        return [
            self.score_lead(lead, offer_type, use_cache=False)
            for lead in leads
        ]
    
    def should_qualify(self, lead: Lead) -> bool:
        """Quick check if lead should be qualified"""
        score = self.score_lead(lead)
        return score.total_score >= 40  # Tier 3 or better
    
    def get_qualification_tier(self, lead: Lead) -> QualificationTier:
        """Get qualification tier for lead"""
        score = self.score_lead(lead)
        
        if score.total_score >= 70:
            return QualificationTier.TIER_1_HOT
        elif score.total_score >= 50:
            return QualificationTier.TIER_2_WARM
        elif score.total_score >= 30:
            return QualificationTier.TIER_3_COLD
        else:
            return QualificationTier.TIER_4_UNQUALIFIED
    
    def prioritize_leads(
        self,
        leads: List[Lead],
        offer_type: Optional[OfferType] = None,
    ) -> List[tuple]:
        """
        Prioritize leads by score
        
        Returns:
            List of (lead, score) tuples sorted by score descending
        """
        scored = [
            (lead, self.score_lead(lead, offer_type))
            for lead in leads
        ]
        
        return sorted(scored, key=lambda x: x[1].total_score, reverse=True)
    
    def clear_cache(self, lead_id: Optional[str] = None):
        """Clear score cache"""
        if lead_id:
            # Clear specific lead
            keys_to_remove = [k for k in self._score_cache if k.startswith(lead_id)]
            for key in keys_to_remove:
                del self._score_cache[key]
        else:
            # Clear all
            self._score_cache.clear()
