"""
Insight Prioritization Engine - Rank and Prioritize Financial Insights
Determines which insights matter most based on impact and risk.
Production-grade insight ranking without ML.
"""

from typing import List, Dict, Optional
from dataclasses import dataclass, field
from enum import Enum
import statistics


class InsightType(Enum):
    """Categories of financial insights"""
    CRITICAL_RISK = "critical_risk"  # Weight: 5
    OVERSPENDING = "overspending"  # Weight: 4
    ANOMALY = "anomaly"  # Weight: 3
    TREND = "trend"  # Weight: 2
    OPPORTUNITY = "opportunity"  # Weight: 1


@dataclass
class Insight:
    """A single financial insight with metadata"""
    type: InsightType
    title: str  # e.g., "Budget Overspend Alert"
    description: str  # Detailed explanation
    category: Optional[str] = None  # e.g., "Food", "Transport"
    affected_amount: float = 0.0  # Rupees at risk or wasted
    confidence: float = 0.5  # 0-1 how certain is this insight
    metric_name: Optional[str] = None  # e.g., "daily_avg", "month_end_projection"
    action_items: List[str] = field(default_factory=list)  # Recommended actions


@dataclass
class RankedInsight:
    """Insight with priority score"""
    insight: Insight
    priority_score: float  # 0-100
    rank: int  # 1, 2, 3, etc.
    impact_label: str  # "Critical", "High", "Medium", "Low"
    reasoning: str  # Why this matters


class InsightPrioritizationEngine:
    """
    Ranks financial insights by priority and impact.
    Used by orchestrator to decide which insights to show first.
    """

    # Weight multipliers for each insight type
    TYPE_WEIGHTS = {
        InsightType.CRITICAL_RISK: 5.0,
        InsightType.OVERSPENDING: 4.0,
        InsightType.ANOMALY: 3.0,
        InsightType.TREND: 2.0,
        InsightType.OPPORTUNITY: 1.0,
    }

    # Impact thresholds (Rupees)
    IMPACT_THRESHOLDS = {
        "critical": 5000,  # ₹5000+
        "high": 2000,      # ₹2000+
        "medium": 500,     # ₹500+
        "low": 0,          # < ₹500
    }

    def __init__(self, max_insights: int = 5):
        """
        Initialize engine.
        
        Args:
            max_insights: Maximum insights to return
        """
        self.max_insights = max_insights

    def rank_insights(self, insights: List[Insight]) -> List[RankedInsight]:
        """
        Rank insights by priority and return top N.
        
        Ranking Algorithm:
        1. Base score = insight_type_weight
        2. Impact multiplier = affected_amount / 1000 (capped at 2.0)
        3. Confidence factor = confidence score
        4. Final score = base * impact * confidence (normalized 0-100)
        
        Args:
            insights: List of insights to rank
        
        Returns:
            List of top insights ranked by priority
        """
        if not insights:
            return []

        scored_insights = []
        
        for insight in insights:
            score = self._calculate_insight_priority(insight)
            impact_label = self._get_impact_label(insight.affected_amount)
            
            scored_insights.append((insight, score, impact_label))
        
        # Sort by score descending
        scored_insights.sort(key=lambda x: x[1], reverse=True)
        
        # Create RankedInsight objects with reasoning
        ranked = []
        for rank, (insight, score, impact_label) in enumerate(scored_insights[:self.max_insights], 1):
            reasoning = self._generate_ranking_reasoning(insight, score, impact_label)
            
            ranked.append(RankedInsight(
                insight=insight,
                priority_score=round(score, 1),
                rank=rank,
                impact_label=impact_label,
                reasoning=reasoning
            ))
        
        return ranked

    def filter_by_impact_threshold(
        self,
        ranked_insights: List[RankedInsight],
        min_impact: float
    ) -> List[RankedInsight]:
        """
        Filter insights to only those exceeding minimum impact.
        
        Args:
            ranked_insights: Already-ranked insights
            min_impact: Minimum affected amount (₹)
        
        Returns:
            Filtered insights
        """
        return [
            ri for ri in ranked_insights
            if ri.insight.affected_amount >= min_impact
        ]

    def get_critical_insights(self, insights: List[Insight]) -> List[RankedInsight]:
        """
        Get only critical and high-priority insights.
        Used when user needs immediate action.
        
        Args:
            insights: All insights
        
        Returns:
            Critical insights only
        """
        critical_types = {InsightType.CRITICAL_RISK, InsightType.OVERSPENDING}
        critical = [i for i in insights if i.type in critical_types]
        return self.rank_insights(critical)

    def get_opportunities(self, insights: List[Insight]) -> List[RankedInsight]:
        """
        Get optimization and opportunity insights.
        Used for positive recommendations.
        
        Args:
            insights: All insights
        
        Returns:
            Opportunity insights ranked
        """
        opportunities = [i for i in insights if i.type == InsightType.OPPORTUNITY]
        return self.rank_insights(opportunities)

    def merge_and_rank(
        self,
        recent_insights: List[Insight],
        duplicate_threshold: float = 0.8
    ) -> List[RankedInsight]:
        """
        Merge similar insights and rank.
        Prevents duplicate insights from appearing.
        
        Args:
            recent_insights: Insights from this session/period
            duplicate_threshold: Similarity score (0-1) to consider duplicates
        
        Returns:
            Deduplicated and ranked insights
        """
        if not recent_insights:
            return []
        
        # Merge similar insights
        merged = []
        processed_indices = set()
        
        for i, insight in enumerate(recent_insights):
            if i in processed_indices:
                continue
            
            # Check for duplicates
            similar = [insight]
            for j in range(i + 1, len(recent_insights)):
                if j in processed_indices:
                    continue
                
                similarity = self._calculate_similarity(insight, recent_insights[j])
                if similarity >= duplicate_threshold:
                    similar.append(recent_insights[j])
                    processed_indices.add(j)
            
            # If multiple similar insights, merge them
            if len(similar) > 1:
                merged_insight = self._merge_insights(similar)
                merged.append(merged_insight)
            else:
                merged.append(insight)
            
            processed_indices.add(i)
        
        return self.rank_insights(merged)

    # === PRIVATE METHODS ===

    def _calculate_insight_priority(self, insight: Insight) -> float:
        """
        Calculate priority score (0-100).
        
        Formula:
        priority = weight * impact_multiplier * confidence * 10
        """
        # Base weight for insight type
        base_weight = self.TYPE_WEIGHTS.get(insight.type, 1.0)
        
        # Impact multiplier (how much money is affected)
        # ₹0 = 1.0, ₹1000 = 2.0, ₹10000 = 3.0 (capped)
        impact_multiplier = min(3.0, 1.0 + (insight.affected_amount / 5000))
        
        # Confidence factor (0-1)
        confidence_factor = insight.confidence
        
        # Calculate score
        score = base_weight * impact_multiplier * confidence_factor * 10
        
        # Normalize to 0-100
        return min(100, score)

    def _get_impact_label(self, affected_amount: float) -> str:
        """Determine impact label based on amount"""
        if affected_amount >= self.IMPACT_THRESHOLDS["critical"]:
            return "Critical"
        elif affected_amount >= self.IMPACT_THRESHOLDS["high"]:
            return "High"
        elif affected_amount >= self.IMPACT_THRESHOLDS["medium"]:
            return "Medium"
        else:
            return "Low"

    def _generate_ranking_reasoning(
        self,
        insight: Insight,
        score: float,
        impact_label: str
    ) -> str:
        """Generate human-readable explanation for ranking"""
        
        parts = []
        
        # Type reason
        type_reasons = {
            InsightType.CRITICAL_RISK: "Critical risk detected",
            InsightType.OVERSPENDING: "Overspending alert",
            InsightType.ANOMALY: "Unusual transaction pattern",
            InsightType.TREND: "Spending trend identified",
            InsightType.OPPORTUNITY: "Optimization opportunity",
        }
        parts.append(type_reasons[insight.type])
        
        # Impact reason
        if insight.affected_amount > 0:
            parts.append(f"₹{insight.affected_amount:,.0f} affected")
        
        # Confidence reason
        if insight.confidence < 0.7:
            parts.append("needs verification")
        
        return " • ".join(parts)

    def _calculate_similarity(self, insight1: Insight, insight2: Insight) -> float:
        """
        Calculate similarity between two insights (0-1).
        Two insights are similar if they're about same category and type.
        """
        similarity = 0.0
        
        # Same type = 40% similarity
        if insight1.type == insight2.type:
            similarity += 0.4
        
        # Same category = 40% similarity
        if insight1.category == insight2.category and insight1.category:
            similarity += 0.4
        
        # Similar titles = 20% similarity
        if self._titles_similar(insight1.title, insight2.title):
            similarity += 0.2
        
        return similarity

    def _titles_similar(self, title1: str, title2: str) -> bool:
        """Check if titles are similar"""
        # Simple check: share 50% of words
        words1 = set(title1.lower().split())
        words2 = set(title2.lower().split())
        
        if not words1 or not words2:
            return False
        
        overlap = len(words1 & words2)
        max_words = max(len(words1), len(words2))
        
        return overlap / max_words >= 0.5

    def _merge_insights(self, insights: List[Insight]) -> Insight:
        """
        Merge multiple similar insights into one.
        
        Strategy:
        - Use highest-confidence insight as base
        - Sum affected amounts
        - Combine action items
        """
        # Sort by confidence
        sorted_insights = sorted(insights, key=lambda x: x.confidence, reverse=True)
        base = sorted_insights[0]
        
        # Sum amounts
        total_amount = sum(i.affected_amount for i in insights)
        
        # Combine actions (dedup)
        all_actions = []
        for insight in insights:
            all_actions.extend(insight.action_items)
        unique_actions = list(dict.fromkeys(all_actions))  # Preserve order, remove dups
        
        # Create merged insight
        merged = Insight(
            type=base.type,
            title=base.title,
            description=base.description + f" [merged from {len(insights)} similar insights]",
            category=base.category,
            affected_amount=total_amount,
            confidence=min(1.0, statistics.mean([i.confidence for i in insights])),
            metric_name=base.metric_name,
            action_items=unique_actions[:3]  # Limit to 3 actions
        )
        
        return merged

