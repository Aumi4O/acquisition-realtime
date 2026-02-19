"""
Lead Agents Studio - Scoring Rules
Score medspas/aesthetic clinics for fit and readiness
"""
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
from datetime import datetime, timedelta

from shared.schemas.entities import QualificationTier


@dataclass
class MedspaScore:
    """Scoring result for a medspa lead"""
    total_score: float
    tier: QualificationTier
    fit_score: float
    intent_score: float
    success_score: float
    breakdown: Dict[str, float]
    reasons: List[str]
    disqualified: bool = False
    disqualify_reason: Optional[str] = None


class MedspaScoringEngine:
    """
    Score medspas for Lead Agents Studio offer
    
    We want:
    - Successful clinics (not struggling)
    - Running ads (they understand paid acquisition)
    - Growing (hiring, expanding)
    - Decision maker contact available
    """
    
    # Weights
    FIT_WEIGHT = 0.30      # Is this a medspa/aesthetic clinic?
    INTENT_WEIGHT = 0.25   # Are they showing buying signals?
    SUCCESS_WEIGHT = 0.45  # Are they successful (not struggling)?
    
    def score(
        self,
        company_data: Dict[str, Any],
        person_data: Dict[str, Any],
        signals: List[Dict[str, Any]],
    ) -> MedspaScore:
        """Score a lead for Lead Agents Studio"""
        
        breakdown = {}
        reasons = []
        
        # Check for disqualification first
        disqualified, disqualify_reason = self._check_disqualification(company_data)
        if disqualified:
            return MedspaScore(
                total_score=0,
                tier=QualificationTier.DISQUALIFIED,
                fit_score=0,
                intent_score=0,
                success_score=0,
                breakdown={},
                reasons=[],
                disqualified=True,
                disqualify_reason=disqualify_reason,
            )
        
        # 1. Fit Score - Is this a medspa/aesthetic clinic?
        fit_score, fit_breakdown, fit_reasons = self._score_fit(company_data)
        breakdown.update(fit_breakdown)
        reasons.extend(fit_reasons)
        
        # 2. Intent Score - Are they showing buying signals?
        intent_score, intent_breakdown, intent_reasons = self._score_intent(
            company_data, signals
        )
        breakdown.update(intent_breakdown)
        reasons.extend(intent_reasons)
        
        # 3. Success Score - Are they successful?
        success_score, success_breakdown, success_reasons = self._score_success(
            company_data
        )
        breakdown.update(success_breakdown)
        reasons.extend(success_reasons)
        
        # 4. Role Score Bonus - Do we have the right contact?
        role_bonus = self._score_role(person_data)
        breakdown["role_bonus"] = role_bonus
        if role_bonus > 0:
            reasons.append(f"Decision maker: {person_data.get('title', 'Owner')}")
        
        # Calculate total
        total_score = (
            fit_score * self.FIT_WEIGHT +
            intent_score * self.INTENT_WEIGHT +
            success_score * self.SUCCESS_WEIGHT +
            role_bonus
        )
        
        # Cap at 100
        total_score = min(100, total_score)
        
        # Determine tier
        tier = self._get_tier(total_score)
        
        return MedspaScore(
            total_score=total_score,
            tier=tier,
            fit_score=fit_score,
            intent_score=intent_score,
            success_score=success_score,
            breakdown=breakdown,
            reasons=reasons,
        )
    
    def _check_disqualification(
        self,
        company_data: Dict[str, Any],
    ) -> tuple[bool, Optional[str]]:
        """Check if lead should be disqualified"""
        
        # Closed business
        if company_data.get("status") == "closed":
            return True, "Business is closed"
        
        # Very low rating
        rating = company_data.get("google_rating", 5.0)
        if rating and rating < 3.0:
            return True, f"Google rating too low: {rating}"
        
        # No website (can't verify legitimacy)
        if not company_data.get("website") and not company_data.get("domain"):
            return True, "No website found"
        
        # Franchise corporate (need to reach franchisees individually)
        if company_data.get("is_franchise_corporate"):
            return True, "Franchise corporate - need individual locations"
        
        return False, None
    
    def _score_fit(
        self,
        company_data: Dict[str, Any],
    ) -> tuple[float, Dict[str, float], List[str]]:
        """Score industry/service fit"""
        
        score = 0
        breakdown = {}
        reasons = []
        
        industry = (company_data.get("industry") or "").lower()
        sub_industry = (company_data.get("sub_industry") or "").lower()
        name = (company_data.get("name") or "").lower()
        services = company_data.get("services") or []
        
        # Industry match
        medspa_keywords = [
            "medspa", "med spa", "medical spa", "aesthetic", "cosmetic",
            "dermatology", "plastic surgery", "beauty clinic", "skin clinic",
            "laser clinic", "wellness spa", "anti-aging",
        ]
        
        industry_match = any(
            kw in industry or kw in sub_industry or kw in name
            for kw in medspa_keywords
        )
        
        if industry_match:
            score += 60
            breakdown["industry_match"] = 60
            reasons.append("Industry: Medspa/Aesthetic clinic")
        
        # Services match
        target_services = [
            "botox", "filler", "injectable", "laser", "coolsculpt",
            "microneedling", "hydrafacial", "peel", "prp", "ipl",
            "skin tightening", "body contouring", "kybella", "lip filler",
            "facelift", "rhinoplasty", "liposuction", "breast augmentation",
        ]
        
        services_str = " ".join(str(s).lower() for s in services)
        services_matched = sum(
            1 for svc in target_services
            if svc in services_str
        )
        
        if services_matched > 0:
            service_score = min(40, services_matched * 10)
            score += service_score
            breakdown["services_match"] = service_score
            reasons.append(f"Offers {services_matched} target services")
        
        return min(100, score), breakdown, reasons
    
    def _score_intent(
        self,
        company_data: Dict[str, Any],
        signals: List[Dict[str, Any]],
    ) -> tuple[float, Dict[str, float], List[str]]:
        """Score buying intent signals"""
        
        score = 0
        breakdown = {}
        reasons = []
        
        # Running Meta/Facebook ads (strong signal!)
        if company_data.get("running_meta_ads"):
            score += 40
            breakdown["running_meta_ads"] = 40
            reasons.append("Running Meta/Facebook ads (spends on marketing)")
            
            # Bonus for multiple ads
            ad_count = company_data.get("meta_ad_count", 0)
            if ad_count >= 5:
                score += 10
                breakdown["multiple_ads"] = 10
                reasons.append(f"Running {ad_count} active ads")
        
        # Hiring (growing)
        hiring_signals = [s for s in signals if s.get("type") == "job_posting"]
        if hiring_signals:
            score += 25
            breakdown["hiring"] = 25
            reasons.append("Actively hiring (growing business)")
        
        # Recent website activity
        if company_data.get("website_recently_updated"):
            score += 10
            breakdown["website_active"] = 10
            reasons.append("Website recently updated")
        
        # Active on social (marketing focused)
        if company_data.get("instagram_active"):
            score += 15
            breakdown["social_active"] = 15
            reasons.append("Active Instagram presence")
        
        # Signal recency bonus
        recent_signals = [
            s for s in signals
            if self._is_recent(s.get("detected_at"))
        ]
        if recent_signals:
            recency_score = min(10, len(recent_signals) * 3)
            score += recency_score
            breakdown["signal_recency"] = recency_score
        
        return min(100, score), breakdown, reasons
    
    def _score_success(
        self,
        company_data: Dict[str, Any],
    ) -> tuple[float, Dict[str, float], List[str]]:
        """Score business success indicators"""
        
        score = 0
        breakdown = {}
        reasons = []
        
        # Google rating
        rating = company_data.get("google_rating")
        if rating:
            if rating >= 4.8:
                score += 25
                breakdown["google_rating"] = 25
                reasons.append(f"Excellent Google rating: {rating}")
            elif rating >= 4.5:
                score += 20
                breakdown["google_rating"] = 20
                reasons.append(f"Great Google rating: {rating}")
            elif rating >= 4.0:
                score += 15
                breakdown["google_rating"] = 15
                reasons.append(f"Good Google rating: {rating}")
        
        # Review count (social proof = established business)
        review_count = company_data.get("google_review_count", 0)
        if review_count >= 200:
            score += 20
            breakdown["review_count"] = 20
            reasons.append(f"{review_count}+ Google reviews (established)")
        elif review_count >= 100:
            score += 15
            breakdown["review_count"] = 15
            reasons.append(f"{review_count}+ Google reviews")
        elif review_count >= 50:
            score += 10
            breakdown["review_count"] = 10
            reasons.append(f"{review_count}+ Google reviews")
        
        # Multiple locations
        location_count = company_data.get("location_count", 1)
        if location_count > 1:
            location_score = min(20, location_count * 5)
            score += location_score
            breakdown["multiple_locations"] = location_score
            reasons.append(f"{location_count} locations (multi-unit)")
        
        # Instagram followers
        followers = company_data.get("instagram_followers", 0)
        if followers >= 50000:
            score += 15
            breakdown["instagram_followers"] = 15
            reasons.append(f"{followers:,} Instagram followers")
        elif followers >= 20000:
            score += 10
            breakdown["instagram_followers"] = 10
            reasons.append(f"{followers:,} Instagram followers")
        elif followers >= 10000:
            score += 5
            breakdown["instagram_followers"] = 5
        
        # Premium tech stack (can afford tools)
        tech_signals = company_data.get("technologies") or []
        premium_tech = [
            "zenoti", "boulevard", "hubspot", "salesforce",
            "intercom", "drift", "klaviyo",
        ]
        has_premium_tech = any(
            t.lower() in " ".join(tech_signals).lower()
            for t in premium_tech
        )
        if has_premium_tech:
            score += 10
            breakdown["premium_tech"] = 10
            reasons.append("Uses premium business software")
        
        # In target metro (premium markets)
        target_metros = [
            "los angeles", "miami", "new york", "beverly hills",
            "scottsdale", "boca raton", "newport beach", "san diego",
            "dallas", "houston", "las vegas", "atlanta",
        ]
        city = (company_data.get("city") or "").lower()
        if any(metro in city for metro in target_metros):
            score += 10
            breakdown["premium_market"] = 10
            reasons.append(f"Premium market: {company_data.get('city')}")
        
        return min(100, score), breakdown, reasons
    
    def _score_role(self, person_data: Dict[str, Any]) -> float:
        """Bonus points for decision maker contact"""
        
        title = (person_data.get("title") or "").lower()
        
        # Owner/Founder = highest value
        if any(t in title for t in ["owner", "founder", "ceo", "principal"]):
            return 10
        
        # Medical Director = decision maker
        if "medical director" in title or "chief medical" in title:
            return 8
        
        # Director level
        if "director" in title:
            return 6
        
        # Manager
        if "manager" in title:
            return 4
        
        return 0
    
    def _get_tier(self, score: float) -> QualificationTier:
        """Determine qualification tier"""
        if score >= 80:
            return QualificationTier.TIER_1
        elif score >= 60:
            return QualificationTier.TIER_2
        elif score >= 40:
            return QualificationTier.TIER_3
        else:
            return QualificationTier.DISQUALIFIED
    
    def _is_recent(self, timestamp: Any) -> bool:
        """Check if timestamp is within last 14 days"""
        if not timestamp:
            return False
        
        if isinstance(timestamp, str):
            try:
                timestamp = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
            except:
                return False
        
        if isinstance(timestamp, datetime):
            return timestamp > datetime.utcnow() - timedelta(days=14)
        
        return False
