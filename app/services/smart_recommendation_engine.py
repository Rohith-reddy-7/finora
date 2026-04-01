"""
Smart Recommendations Engine - Quantified Financial Recommendations
Generates specific, actionable recommendations with calculated savings.
Production-grade recommendations without ML.
"""

from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import statistics


class RecommendationPriority(Enum):
    """Priority levels for recommendations"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class QuantifiedRecommendation:
    """A specific, actionable recommendation with calculated impact"""
    title: str  # e.g., "Reduce Food spending by 12%"
    description: str  # Why this matters
    category: str  # The category being addressed
    current_monthly: float  # Current ₹/month in category
    recommended_amount: float  # Target ₹/month
    monthly_savings: float  # Calculated ₹/month saved
    percentage_reduction: float  # How much to reduce (0-100)
    yearly_savings: float  # Annual impact
    difficulty: str  # "easy", "medium", "hard"
    priority: RecommendationPriority
    implementation_steps: List[str] = field(default_factory=list)
    rationale: str = ""  # Why we recommend this specific amount


@dataclass
class RecommendationPlan:
    """Multi-recommendation plan for user"""
    total_monthly_savings: float  # ₹/month if all adopted
    total_yearly_savings: float
    recommendations: List[QuantifiedRecommendation]
    effort_level: str  # "minimal", "moderate", "significant"
    payoff_timeline: str  # "immediate", "1-3 months", "3+ months"


class SmartRecommendationEngine:
    """
    Generates specific, quantified recommendations.
    NOT generic tips - always includes: category, current amount, target amount,
    savings amount, and why that specific target.
    """

    # Spending benchmarks (as % of income, approximate)
    CATEGORY_BENCHMARKS = {
        "Food": 0.15,  # 15% of income
        "Transport": 0.10,
        "Entertainment": 0.05,
        "Shopping": 0.10,
        "Utilities": 0.08,
        "Health": 0.05,
        "Other": 0.05,
    }

    # Difficulty factors for each category
    CHANGE_DIFFICULTY = {
        "Food": "medium",  # Necessary but flexible
        "Transport": "hard",  # May have fixed costs
        "Entertainment": "easy",  # Discretionary
        "Shopping": "easy",  # Discretionary
        "Utilities": "hard",  # Mostly fixed
        "Health": "hard",  # Essential
        "Other": "medium",
    }

    def __init__(self, monthly_income: Optional[float] = None):
        """
        Initialize recommendation engine.
        
        Args:
            monthly_income: User's monthly income (used for benchmarking)
        """
        self.monthly_income = monthly_income

    def generate_quantified_recommendations(
        self,
        category_analysis: Dict[str, float],  # category -> avg monthly spending
        overspending_threshold: float = 1.3,  # 30% above benchmark
        min_savings_target: float = 500  # Only recommend if saves ₹500+
    ) -> RecommendationPlan:
        """
        Generate recommendations based on current spending patterns.
        
        Strategy:
        1. Identify overspending categories (vs. benchmarks)
        2. Calculate realistic reduction targets
        3. Compute monthly/yearly savings
        4. Prioritize by impact
        
        Args:
            category_analysis: Current monthly spending by category
            overspending_threshold: Multiplier for "overspending"
            min_savings_target: Minimum ₹ saved to recommend
        
        Returns:
            RecommendationPlan with specific recommendations
        """
        recommendations = []
        
        for category, current_monthly in category_analysis.items():
            if current_monthly <= 0:
                continue
            
            # Get benchmark for this category
            benchmark = self.CATEGORY_BENCHMARKS.get(category)
            if benchmark:
                # Use benchmark if available
                benchmark_amount = benchmark * (self.monthly_income or 10000)
            elif self.monthly_income:
                # Default 15% of income if no benchmark
                benchmark_amount = self.monthly_income * 0.15
            else:
                # Fallback if no income data
                benchmark_amount = 10000 * 0.15
            
            # Check if overspending
            if current_monthly > benchmark_amount * overspending_threshold:
                # Generate recommendation for this category
                recommendation = self._generate_category_recommendation(
                    category=category,
                    current_monthly=current_monthly,
                    benchmark_amount=benchmark_amount,
                    min_savings_target=min_savings_target
                )
                
                if recommendation:
                    recommendations.append(recommendation)
        
        # Sort by monthly savings (highest first)
        recommendations.sort(key=lambda x: x.monthly_savings, reverse=True)
        
        # Calculate totals
        total_monthly = sum(r.monthly_savings for r in recommendations)
        total_yearly = total_monthly * 12
        
        # Determine effort level
        avg_difficulty = self._calculate_avg_difficulty(recommendations)
        
        return RecommendationPlan(
            total_monthly_savings=round(total_monthly, 2),
            total_yearly_savings=round(total_yearly, 2),
            recommendations=recommendations,
            effort_level=avg_difficulty,
            payoff_timeline=self._estimate_payoff(recommendations)
        )

    def generate_smart_targets(
        self,
        current_spending: Dict[str, float],
        savings_goal_percent: float = 0.15  # Reduce by 15% overall
    ) -> RecommendationPlan:
        """
        Generate recommendations to reach a specific savings goal.
        
        Example: "To save 15% overall, reduce Food by 12%, Transport by 18%"
        
        Args:
            current_spending: Current spending by category
            savings_goal_percent: Target savings (0.15 = 15%)
        
        Returns:
            Recommendations to reach goal
        """
        total_current = sum(current_spending.values())
        target_total = total_current * (1 - savings_goal_percent)
        
        # Allocate savings proportionally by category
        recommendations = []
        
        for category, current in current_spending.items():
            if current <= 0:
                continue
            
            # Category's share of total
            category_share = current / total_current
            
            # This category's savings target
            category_savings = total_current * savings_goal_percent * category_share
            target_amount = current - category_savings
            
            if category_savings >= 500:  # Only if saves ₹500+
                recommendation = QuantifiedRecommendation(
                    title=f"Reduce {category} by {int((category_savings/current)*100)}%",
                    description=f"{category} spending is at ₹{current:,.0f}/month. Reducing to ₹{target_amount:,.0f} helps reach your overall savings goal.",
                    category=category,
                    current_monthly=current,
                    recommended_amount=target_amount,
                    monthly_savings=round(category_savings, 2),
                    yearly_savings=round(category_savings * 12, 2),
                    percentage_reduction=round((category_savings / current) * 100, 1),
                    difficulty=self.CHANGE_DIFFICULTY.get(category, "medium"),
                    priority=self._determine_priority_smart_target(category_savings),
                    implementation_steps=self._generate_implementation_steps(category, target_amount),
                    rationale=f"To achieve {int(savings_goal_percent*100)}% overall savings"
                )
                recommendations.append(recommendation)
        
        # Sort by impact
        recommendations.sort(key=lambda x: x.monthly_savings, reverse=True)
        
        total_monthly = sum(r.monthly_savings for r in recommendations)
        
        return RecommendationPlan(
            total_monthly_savings=round(total_monthly, 2),
            total_yearly_savings=round(total_monthly * 12, 2),
            recommendations=recommendations,
            effort_level=self._calculate_avg_difficulty(recommendations),
            payoff_timeline=self._estimate_payoff(recommendations)
        )

    def identify_quick_wins(
        self,
        current_spending: Dict[str, float],
        effort_threshold: str = "easy"  # Only "easy" recommendations
    ) -> List[QuantifiedRecommendation]:
        """
        Identify easy wins - quick changes with good savings.
        
        Args:
            current_spending: Current spending by category
            effort_threshold: Difficulty level (easy, medium, hard)
        
        Returns:
            List of easy recommendations
        """
        all_recommendations = self.generate_quantified_recommendations(current_spending)
        
        effort_levels = {"easy": 0, "medium": 1, "hard": 2}
        threshold_level = effort_levels.get(effort_threshold, 0)
        
        quick_wins = [
            r for r in all_recommendations.recommendations
            if effort_levels.get(r.difficulty, 1) <= threshold_level
            and r.monthly_savings >= 300  # Minimum impact
        ]
        
        return quick_wins[:3]  # Return top 3

    # === PRIVATE METHODS ===

    def _generate_category_recommendation(
        self,
        category: str,
        current_monthly: float,
        benchmark_amount: float,
        min_savings_target: float
    ) -> Optional[QuantifiedRecommendation]:
        """
        Generate specific recommendation for a category.
        """
        # Calculate reduction target
        # Don't go below 80% of benchmark (keep buffer for variable expenses)
        target_minimum = benchmark_amount * 0.9
        target_amount = max(target_minimum, benchmark_amount)
        
        # If target is still too high, reduce it
        if target_amount > current_monthly * 0.7:
            target_amount = current_monthly * 0.8  # Reduce by 20%
        
        monthly_savings = current_monthly - target_amount
        
        # Only recommend if savings exceed minimum
        if monthly_savings < min_savings_target:
            return None
        
        percentage_reduction = (monthly_savings / current_monthly) * 100
        
        recommendation = QuantifiedRecommendation(
            title=f"Reduce {category} by {int(percentage_reduction)}%",
            description=f"Your {category} spending (₹{current_monthly:,.0f}/month) is above optimal levels. Targeting ₹{target_amount:,.0f}/month would save ₹{monthly_savings:,.0f} monthly.",
            category=category,
            current_monthly=round(current_monthly, 2),
            recommended_amount=round(target_amount, 2),
            monthly_savings=round(monthly_savings, 2),
            yearly_savings=round(monthly_savings * 12, 2),
            percentage_reduction=round(percentage_reduction, 1),
            difficulty=self.CHANGE_DIFFICULTY.get(category, "medium"),
            priority=self._determine_priority(monthly_savings),
            implementation_steps=self._generate_implementation_steps(category, target_amount),
            rationale=f"Benchmark for {category} is ₹{benchmark_amount:,.0f}/month"
        )
        
        return recommendation

    def _determine_priority(self, monthly_savings: float) -> RecommendationPriority:
        """Determine priority based on savings amount"""
        if monthly_savings >= 3000:
            return RecommendationPriority.CRITICAL
        elif monthly_savings >= 1500:
            return RecommendationPriority.HIGH
        elif monthly_savings >= 500:
            return RecommendationPriority.MEDIUM
        else:
            return RecommendationPriority.LOW

    def _determine_priority_smart_target(self, savings: float) -> RecommendationPriority:
        """Determine priority for smart target recommendations"""
        if savings >= 2000:
            return RecommendationPriority.HIGH
        elif savings >= 1000:
            return RecommendationPriority.MEDIUM
        else:
            return RecommendationPriority.LOW

    def _generate_implementation_steps(self, category: str, target_amount: float) -> List[str]:
        """Generate specific implementation steps"""
        
        steps = {
            "Food": [
                "Set weekly grocery budget limit",
                "Plan meals in advance to reduce impulse purchases",
                "Buy from discount stores or use coupons"
            ],
            "Transport": [
                "Consolidate trips to reduce fuel costs",
                "Use public transport for regular commutes",
                "Carpool with colleagues"
            ],
            "Entertainment": [
                "Set monthly entertainment budget",
                "Use free/low-cost activities",
                "Cancel unused subscriptions"
            ],
            "Shopping": [
                "Remove shopping apps from phone",
                "Use 30-day rule for purchases over ₹500",
                "Unsubscribe from retail promotional emails"
            ],
            "Utilities": [
                "Use energy-efficient appliances",
                "Switch to lower-cost plans",
                "Reduce usage during peak hours"
            ],
        }
        
        return steps.get(category, [
            f"Analyze current spending patterns in {category}",
            f"Identify and eliminate unnecessary expenses",
            f"Set monthly budget limit of ₹{target_amount:,.0f}"
        ])

    def _calculate_avg_difficulty(self, recommendations: List[QuantifiedRecommendation]) -> str:
        """Calculate average difficulty of recommendations"""
        if not recommendations:
            return "minimal"
        
        difficulty_values = {"easy": 1, "medium": 2, "hard": 3}
        avg_diff = statistics.mean([
            difficulty_values.get(r.difficulty, 2) for r in recommendations
        ])
        
        if avg_diff < 1.5:
            return "minimal"
        elif avg_diff < 2.5:
            return "moderate"
        else:
            return "significant"

    def _estimate_payoff(self, recommendations: List[QuantifiedRecommendation]) -> str:
        """Estimate time to see payoff"""
        if not recommendations:
            return "1-3 months"
        
        total_savings = sum(r.monthly_savings for r in recommendations)
        
        # Payoff timeline based on total savings
        if total_savings >= 5000:
            return "immediate"  # Large savings visible immediately
        elif total_savings >= 2000:
            return "1-3 months"  # Moderate savings, need a few months to accumulate
        else:
            return "3+ months"  # Smaller savings take longer to notice

