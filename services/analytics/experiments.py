"""
Experiment Engine - A/B testing and optimization
"""
from datetime import datetime
from typing import Any, Dict, List, Optional
from dataclasses import dataclass
import random
import math

from sqlalchemy import select, func, update
from sqlalchemy.ext.asyncio import AsyncSession

from shared.schemas.database import ExperimentDB, ActionDB
from shared.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class ExperimentVariant:
    """A variant in an experiment"""
    id: str
    name: str
    weight: float = 1.0  # For weighted random assignment
    config: Dict[str, Any] = None


@dataclass
class ExperimentResult:
    """Results for an experiment"""
    experiment_id: str
    variants: Dict[str, Dict[str, float]]  # variant_id -> metrics
    winner: Optional[str]
    confidence: float
    sample_size: int
    is_significant: bool


class ExperimentEngine:
    """
    Manages A/B experiments
    
    Features:
    - Variant assignment
    - Result tracking
    - Statistical significance calculation
    - Auto-winner detection
    """
    
    def __init__(self, session: AsyncSession):
        self.session = session
        self.min_sample_size = 100  # Minimum samples per variant
        self.significance_threshold = 0.95  # 95% confidence
    
    async def create_experiment(
        self,
        name: str,
        experiment_type: str,
        variants: List[ExperimentVariant],
        target_offer: Optional[str] = None,
        target_segment: Optional[str] = None,
    ) -> str:
        """Create a new experiment"""
        import uuid
        
        experiment = ExperimentDB(
            id=uuid.uuid4(),
            name=name,
            experiment_type=experiment_type,
            variants=[
                {
                    "id": v.id,
                    "name": v.name,
                    "weight": v.weight,
                    "config": v.config or {},
                }
                for v in variants
            ],
            control_variant=variants[0].id if variants else None,
            target_offer=target_offer,
            target_segment=target_segment,
            status="draft",
        )
        
        self.session.add(experiment)
        await self.session.commit()
        
        logger.info(f"Created experiment: {name} ({experiment.id})")
        
        return str(experiment.id)
    
    async def start_experiment(self, experiment_id: str) -> bool:
        """Start an experiment"""
        stmt = (
            update(ExperimentDB)
            .where(ExperimentDB.id == experiment_id)
            .values(
                status="running",
                started_at=datetime.utcnow(),
            )
        )
        await self.session.execute(stmt)
        await self.session.commit()
        
        logger.info(f"Started experiment: {experiment_id}")
        return True
    
    async def stop_experiment(self, experiment_id: str) -> bool:
        """Stop an experiment"""
        stmt = (
            update(ExperimentDB)
            .where(ExperimentDB.id == experiment_id)
            .values(
                status="completed",
                ended_at=datetime.utcnow(),
            )
        )
        await self.session.execute(stmt)
        await self.session.commit()
        
        logger.info(f"Stopped experiment: {experiment_id}")
        return True
    
    async def assign_variant(
        self,
        experiment_id: str,
        lead_id: str,
    ) -> Optional[str]:
        """
        Assign a variant to a lead
        
        Uses weighted random assignment
        """
        query = select(ExperimentDB).where(
            ExperimentDB.id == experiment_id,
            ExperimentDB.status == "running",
        )
        result = await self.session.execute(query)
        experiment = result.scalar_one_or_none()
        
        if not experiment:
            return None
        
        variants = experiment.variants or []
        if not variants:
            return None
        
        # Weighted random selection
        total_weight = sum(v.get("weight", 1.0) for v in variants)
        r = random.uniform(0, total_weight)
        
        cumulative = 0
        for variant in variants:
            cumulative += variant.get("weight", 1.0)
            if r <= cumulative:
                return variant["id"]
        
        return variants[0]["id"]
    
    async def get_results(self, experiment_id: str) -> ExperimentResult:
        """
        Calculate experiment results
        
        Computes metrics per variant and statistical significance
        """
        query = select(ExperimentDB).where(ExperimentDB.id == experiment_id)
        result = await self.session.execute(query)
        experiment = result.scalar_one_or_none()
        
        if not experiment:
            return ExperimentResult(
                experiment_id=experiment_id,
                variants={},
                winner=None,
                confidence=0,
                sample_size=0,
                is_significant=False,
            )
        
        variants = experiment.variants or []
        variant_ids = [v["id"] for v in variants]
        
        # Get metrics per variant
        variant_metrics = {}
        total_samples = 0
        
        for variant_id in variant_ids:
            metrics = await self._get_variant_metrics(experiment_id, variant_id)
            variant_metrics[variant_id] = metrics
            total_samples += metrics.get("sample_size", 0)
        
        # Calculate winner and significance
        winner, confidence = self._calculate_winner(
            variant_metrics,
            experiment.control_variant,
        )
        
        is_significant = (
            confidence >= self.significance_threshold and
            all(
                m.get("sample_size", 0) >= self.min_sample_size
                for m in variant_metrics.values()
            )
        )
        
        return ExperimentResult(
            experiment_id=experiment_id,
            variants=variant_metrics,
            winner=winner if is_significant else None,
            confidence=confidence,
            sample_size=total_samples,
            is_significant=is_significant,
        )
    
    async def _get_variant_metrics(
        self,
        experiment_id: str,
        variant_id: str,
    ) -> Dict[str, float]:
        """Get metrics for a variant"""
        # Count actions
        count_query = (
            select(func.count(ActionDB.id))
            .where(
                ActionDB.experiment_id == experiment_id,
                ActionDB.variant == variant_id,
            )
        )
        count_result = await self.session.execute(count_query)
        sample_size = count_result.scalar() or 0
        
        if sample_size == 0:
            return {
                "sample_size": 0,
                "open_rate": 0,
                "click_rate": 0,
                "reply_rate": 0,
            }
        
        # Open rate
        opened_query = (
            select(func.count(ActionDB.id))
            .where(
                ActionDB.experiment_id == experiment_id,
                ActionDB.variant == variant_id,
                ActionDB.opened == True,
            )
        )
        opened_result = await self.session.execute(opened_query)
        opened = opened_result.scalar() or 0
        
        # Click rate
        clicked_query = (
            select(func.count(ActionDB.id))
            .where(
                ActionDB.experiment_id == experiment_id,
                ActionDB.variant == variant_id,
                ActionDB.clicked == True,
            )
        )
        clicked_result = await self.session.execute(clicked_query)
        clicked = clicked_result.scalar() or 0
        
        # Reply rate
        replied_query = (
            select(func.count(ActionDB.id))
            .where(
                ActionDB.experiment_id == experiment_id,
                ActionDB.variant == variant_id,
                ActionDB.replied == True,
            )
        )
        replied_result = await self.session.execute(replied_query)
        replied = replied_result.scalar() or 0
        
        return {
            "sample_size": sample_size,
            "open_rate": (opened / sample_size * 100) if sample_size > 0 else 0,
            "click_rate": (clicked / sample_size * 100) if sample_size > 0 else 0,
            "reply_rate": (replied / sample_size * 100) if sample_size > 0 else 0,
        }
    
    def _calculate_winner(
        self,
        variant_metrics: Dict[str, Dict[str, float]],
        control_variant: Optional[str],
    ) -> tuple:
        """
        Calculate winner and confidence
        
        Uses reply_rate as primary metric
        """
        if not variant_metrics:
            return None, 0
        
        # Find best performing variant by reply rate
        best_variant = None
        best_rate = -1
        
        for variant_id, metrics in variant_metrics.items():
            rate = metrics.get("reply_rate", 0)
            if rate > best_rate:
                best_rate = rate
                best_variant = variant_id
        
        if not best_variant or not control_variant:
            return best_variant, 0.5
        
        # Calculate confidence using simple z-test approximation
        control_metrics = variant_metrics.get(control_variant, {})
        best_metrics = variant_metrics.get(best_variant, {})
        
        control_n = control_metrics.get("sample_size", 0)
        best_n = best_metrics.get("sample_size", 0)
        
        if control_n < 10 or best_n < 10:
            return best_variant, 0.5
        
        control_rate = control_metrics.get("reply_rate", 0) / 100
        best_rate_pct = best_metrics.get("reply_rate", 0) / 100
        
        # Pooled standard error
        pooled_rate = (
            (control_rate * control_n + best_rate_pct * best_n) /
            (control_n + best_n)
        )
        
        if pooled_rate == 0 or pooled_rate == 1:
            return best_variant, 0.5
        
        se = math.sqrt(
            pooled_rate * (1 - pooled_rate) * (1/control_n + 1/best_n)
        )
        
        if se == 0:
            return best_variant, 0.5
        
        z = abs(best_rate_pct - control_rate) / se
        
        # Convert z-score to confidence (simplified)
        # Using approximation for standard normal CDF
        confidence = min(0.5 + 0.5 * math.erf(z / math.sqrt(2)), 0.99)
        
        return best_variant, confidence
    
    async def auto_complete_experiments(self) -> List[str]:
        """
        Check running experiments and auto-complete if significant
        """
        query = select(ExperimentDB).where(ExperimentDB.status == "running")
        result = await self.session.execute(query)
        experiments = result.scalars().all()
        
        completed = []
        
        for experiment in experiments:
            results = await self.get_results(str(experiment.id))
            
            if results.is_significant and results.winner:
                # Update experiment with winner
                stmt = (
                    update(ExperimentDB)
                    .where(ExperimentDB.id == experiment.id)
                    .values(
                        status="completed",
                        ended_at=datetime.utcnow(),
                        winner=results.winner,
                        confidence=results.confidence,
                        results={
                            "variants": results.variants,
                            "sample_size": results.sample_size,
                        },
                    )
                )
                await self.session.execute(stmt)
                completed.append(str(experiment.id))
                
                logger.info(
                    f"Auto-completed experiment {experiment.id}: "
                    f"winner={results.winner}, confidence={results.confidence:.2%}"
                )
        
        if completed:
            await self.session.commit()
        
        return completed
