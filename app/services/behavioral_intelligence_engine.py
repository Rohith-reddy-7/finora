"""
Behavioral Intelligence Engine - Learn and Understand User Spending Patterns
Identifies paydays, spending cycles, recurring expenses, and user habits.
Production-grade pattern recognition without ML.
"""

from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from datetime import date, timedelta
from enum import Enum
import statistics
from collections import Counter


class SpendingConsistency(Enum):
    """How consistent is user spending"""
    VERY_STABLE = "very_stable"  # CV < 0.3
    STABLE = "stable"  # CV 0.3-0.6
    VARIABLE = "variable"  # CV 0.6-1.0
    UNPREDICTABLE = "unpredictable"  # CV > 1.0


class TransactionFrequency(Enum):
    """How often user makes transactions"""
    FREQUENT = "frequent"  # 3+ per day
    REGULAR = "regular"  # 1-3 per day
    OCCASIONAL = "occasional"  # 3-6 per week
    SPARSE = "sparse"  # Less than 3 per week


@dataclass
class RecurringExpense:
    """Identified recurring expense"""
    category: str
    frequency: str  # "daily", "weekly", "monthly"
    average_amount: float
    last_occurrence: date
    confidence: float  # 0-1


@dataclass
class SpendingPattern:
    """Identified user behavior pattern"""
    pattern_name: str  # e.g., "Weekend spender", "Mid-month surge"
    pattern_type: str  # "payday_effect", "weekly_cycle", "variance_pattern"
    days_of_month: Optional[List[int]]  # e.g., [1, 15] for payday
    days_of_week: Optional[List[int]]  # 0=Monday, 6=Sunday
    average_increase: float  # How much above baseline
    confidence: float  # 0-1 how sure we are
    description: str


@dataclass
class BehavioralProfile:
    """User's complete behavioral profile"""
    user_id: str
    analysis_period_days: int
    consistency_level: SpendingConsistency
    transaction_frequency: TransactionFrequency
    dominant_categories: List[Tuple[str, float]]  # (category, % of total)
    payday_estimated: Optional[int]  # Day of month (1-31)
    recurring_expenses: List[RecurringExpense]
    identified_patterns: List[SpendingPattern]
    concentration_level: float  # 0-1, how concentrated spending is
    predictability_score: float  # 0-1 how predictable is user


class BehavioralIntelligenceEngine:
    """
    Learns and analyzes user spending behavior.
    Identifies patterns, habits, cycles, and recurring expenses.
    Used to personalize recommendations and predictions.
    """

    def __init__(self, min_data_days: int = 30):
        """
        Initialize behavioral engine.
        
        Args:
            min_data_days: Minimum data needed for analysis
        """
        self.min_data_days = min_data_days

    def build_behavioral_profile(
        self,
        user_id: str,
        transactions: List[Tuple[date, str, float]]  # (date, category, amount)
    ) -> BehavioralProfile:
        """
        Build complete behavioral profile from transaction history.
        
        Args:
            user_id: User identifier
            transactions: List of (date, category, amount)
        
        Returns:
            BehavioralProfile with comprehensive user analysis
        """
        if not transactions or len(transactions) < 3:
            return self._empty_profile(user_id)
        
        # Sort transactions by date
        transactions = sorted(transactions, key=lambda x: x[0])
        
        # Calculate period
        date_range = (transactions[-1][0] - transactions[0][0]).days
        if date_range < 1:
            date_range = 1
        
        # === CONSISTENCY ANALYSIS ===
        daily_spending = self._aggregate_daily_spending(transactions)
        consistency = self._analyze_consistency(daily_spending)
        
        # === TRANSACTION FREQUENCY ===
        transaction_freq = self._analyze_transaction_frequency(transactions)
        
        # === CATEGORY DOMINANCE ===
        dominant_cats = self._identify_dominant_categories(transactions)
        
        # === PAYDAY DETECTION ===
        payday = self._detect_payday(transactions)
        
        # === RECURRING EXPENSES ===
        recurring = self._identify_recurring_expenses(transactions)
        
        # === PATTERN IDENTIFICATION ===
        patterns = self._identify_patterns(transactions, payday)
        
        # === CONCENTRATION ANALYSIS ===
        concentration = self._calculate_concentration(transactions)
        
        # === PREDICTABILITY SCORE ===
        predictability = self._calculate_predictability(
            consistency, concentration, len(recurring)
        )
        
        profile = BehavioralProfile(
            user_id=user_id,
            analysis_period_days=date_range,
            consistency_level=consistency,
            transaction_frequency=transaction_freq,
            dominant_categories=dominant_cats[:5],
            payday_estimated=payday,
            recurring_expenses=recurring,
            identified_patterns=patterns,
            concentration_level=concentration,
            predictability_score=predictability
        )
        
        return profile

    def predict_next_week_spending(
        self,
        behavioral_profile: BehavioralProfile,
        recent_spending: List[float]  # Last 7 days
    ) -> Dict:
        """
        Predict next week's spending based on behavioral patterns.
        
        Args:
            behavioral_profile: User's behavioral profile
            recent_spending: Last 7 days of spending
        
        Returns:
            Dict with prediction and factors
        """
        if not recent_spending:
            return {"predicted_daily_avg": 0, "confidence": 0.0}
        
        current_avg = statistics.mean(recent_spending)
        baseline_variance = statistics.stdev(recent_spending) if len(recent_spending) > 1 else 0
        
        # Adjust for patterns
        pattern_adjustment = 1.0
        
        for pattern in behavioral_profile.identified_patterns:
            # If payday_effect pattern exists, next week might spike again
            if pattern.pattern_type == "payday_effect":
                pattern_adjustment = 1.0 + (pattern.average_increase / 100)
        
        predicted_daily = current_avg * pattern_adjustment
        
        # Confidence based on consistency
        consistency_scores = {
            SpendingConsistency.VERY_STABLE: 0.9,
            SpendingConsistency.STABLE: 0.7,
            SpendingConsistency.VARIABLE: 0.5,
            SpendingConsistency.UNPREDICTABLE: 0.3,
        }
        
        confidence = consistency_scores.get(behavioral_profile.consistency_level, 0.5)
        
        return {
            "predicted_daily_avg": round(predicted_daily, 2),
            "confidence": round(confidence, 2),
            "pattern_adjustment": round(pattern_adjustment, 2),
            "variance_expected": round(baseline_variance, 2),
        }

    def identify_user_personality(self, behavioral_profile: BehavioralProfile) -> Dict:
        """
        Identify user spending personality.
        
        Examples: "Consistent Saver", "Payday Spender", "Variable Spender"
        
        Args:
            behavioral_profile: User profile
        
        Returns:
            Dict with personality traits and descriptions
        """
        traits = []
        descriptions = []
        
        # Consistency trait
        if behavioral_profile.consistency_level == SpendingConsistency.VERY_STABLE:
            traits.append("Consistent")
            descriptions.append("Your spending is very predictable")
        elif behavioral_profile.consistency_level == SpendingConsistency.STABLE:
            traits.append("Disciplined")
            descriptions.append("You maintain steady spending habits")
        elif behavioral_profile.consistency_level == SpendingConsistency.VARIABLE:
            traits.append("Flexible")
            descriptions.append("Your spending varies significantly")
        else:
            traits.append("Spontaneous")
            descriptions.append("Your spending is highly unpredictable")
        
        # Frequency trait
        if behavioral_profile.transaction_frequency == TransactionFrequency.FREQUENT:
            traits.append("Active spender")
            descriptions.append("You make frequent transactions")
        elif behavioral_profile.transaction_frequency == TransactionFrequency.SPARSE:
            traits.append("Mindful")
            descriptions.append("You make deliberate spending decisions")
        
        # Concentration trait
        if behavioral_profile.concentration_level > 0.7:
            traits.append("Focused")
            descriptions.append("Most spending is concentrated in few categories")
        elif behavioral_profile.concentration_level < 0.3:
            traits.append("Diversified")
            descriptions.append("Your spending is spread across many categories")
        
        # Payday trait
        if behavioral_profile.payday_estimated:
            traits.append("Payday-aware")
            descriptions.append(f"You tend to adjust spending on payday")
        
        # Recurring expenses trait
        if len(behavioral_profile.recurring_expenses) > 3:
            traits.append("Subscription user")
            descriptions.append("You have multiple recurring expenses")
        
        return {
            "personality_traits": traits,
            "descriptions": descriptions,
            "predictability_score": behavioral_profile.predictability_score
        }

    # === PRIVATE METHODS ===

    def _empty_profile(self, user_id: str) -> BehavioralProfile:
        """Return empty profile when insufficient data"""
        return BehavioralProfile(
            user_id=user_id,
            analysis_period_days=0,
            consistency_level=SpendingConsistency.UNPREDICTABLE,
            transaction_frequency=TransactionFrequency.OCCASIONAL,
            dominant_categories=[],
            payday_estimated=None,
            recurring_expenses=[],
            identified_patterns=[],
            concentration_level=0.5,
            predictability_score=0.3
        )

    def _aggregate_daily_spending(self, transactions: List[Tuple[date, str, float]]) -> Dict[date, float]:
        """Aggregate spending by day"""
        daily = {}
        for trans_date, category, amount in transactions:
            daily[trans_date] = daily.get(trans_date, 0) + amount
        return daily

    def _analyze_consistency(self, daily_spending: Dict[date, float]) -> SpendingConsistency:
        """Analyze spending consistency"""
        if not daily_spending:
            return SpendingConsistency.UNPREDICTABLE
        
        amounts = list(daily_spending.values())
        mean = statistics.mean(amounts)
        
        if mean == 0:
            return SpendingConsistency.UNPREDICTABLE
        
        variance = statistics.variance(amounts) if len(amounts) > 1 else 0
        std_dev = variance ** 0.5
        cv = std_dev / mean  # Coefficient of variation
        
        if cv < 0.3:
            return SpendingConsistency.VERY_STABLE
        elif cv < 0.6:
            return SpendingConsistency.STABLE
        elif cv < 1.0:
            return SpendingConsistency.VARIABLE
        else:
            return SpendingConsistency.UNPREDICTABLE

    def _analyze_transaction_frequency(self, transactions: List[Tuple[date, str, float]]) -> TransactionFrequency:
        """Analyze how often user makes transactions"""
        if not transactions:
            return TransactionFrequency.OCCASIONAL
        
        date_range = (transactions[-1][0] - transactions[0][0]).days + 1
        if date_range < 1:
            date_range = 1
        
        daily_average = len(transactions) / date_range
        
        if daily_average >= 3:
            return TransactionFrequency.FREQUENT
        elif daily_average >= 1:
            return TransactionFrequency.REGULAR
        elif daily_average >= 0.5:  # 3+ per week
            return TransactionFrequency.OCCASIONAL
        else:
            return TransactionFrequency.SPARSE

    def _identify_dominant_categories(self, transactions: List[Tuple[date, str, float]]) -> List[Tuple[str, float]]:
        """Identify categories that dominate spending"""
        category_totals = {}
        total = 0
        
        for _, category, amount in transactions:
            category_totals[category] = category_totals.get(category, 0) + amount
            total += amount
        
        if total == 0:
            return []
        
        # Convert to percentages
        percentages = [
            (cat, (amount / total) * 100)
            for cat, amount in category_totals.items()
        ]
        
        # Sort by percentage descending
        percentages.sort(key=lambda x: x[1], reverse=True)
        return percentages

    def _detect_payday(self, transactions: List[Tuple[date, str, float]]) -> Optional[int]:
        """Detect likely payday (day of month with highest spending)"""
        days_of_month = Counter()
        amounts_by_day = {}
        
        for trans_date, _, amount in transactions:
            day_of_month = trans_date.day
            days_of_month[day_of_month] += amount
            amounts_by_day[day_of_month] = amounts_by_day.get(day_of_month, 0) + amount
        
        if not days_of_month:
            return None
        
        # Get most common payday
        most_common = days_of_month.most_common(1)[0]
        payday_candidate = most_common[0]
        
        # Verify it's significantly different
        avg_spending = statistics.mean(amounts_by_day.values())
        payday_spending = amounts_by_day.get(payday_candidate, 0)
        
        if payday_spending > avg_spending * 1.3:  # 30% above average
            return payday_candidate
        
        return None

    def _identify_recurring_expenses(self, transactions: List[Tuple[date, str, float]]) -> List[RecurringExpense]:
        """Identify recurring expenses by category"""
        recurring = []
        category_transactions = {}
        
        # Group by category
        for trans_date, category, amount in transactions:
            if category not in category_transactions:
                category_transactions[category] = []
            category_transactions[category].append((trans_date, amount))
        
        # Analyze each category for patterns
        for category, trans_list in category_transactions.items():
            if len(trans_list) < 2:
                continue
            
            # Sort by date
            trans_list.sort()
            dates = [t[0] for t in trans_list]
            amounts = [t[1] for t in trans_list]
            
            # Check for recurring pattern
            frequency, confidence = self._detect_frequency_pattern(dates)
            
            if confidence >= 0.6:  # High confidence
                avg_amount = statistics.mean(amounts)
                recurring.append(RecurringExpense(
                    category=category,
                    frequency=frequency,
                    average_amount=round(avg_amount, 2),
                    last_occurrence=trans_list[-1][0],
                    confidence=round(confidence, 2)
                ))
        
        return recurring

    def _detect_frequency_pattern(self, dates: List[date]) -> Tuple[str, float]:
        """Detect frequency pattern in dates"""
        if len(dates) < 2:
            return "sparse", 0.0
        
        # Calculate gap between consecutive dates
        gaps = []
        for i in range(len(dates) - 1):
            gap = (dates[i+1] - dates[i]).days
            gaps.append(gap)
        
        avg_gap = statistics.mean(gaps)
        variance = statistics.variance(gaps) if len(gaps) > 1 else 0
        
        # Lower variance = more consistent pattern
        cv = (variance ** 0.5) / avg_gap if avg_gap > 0 else 0
        confidence = max(0.0, 1.0 - cv)
        
        if avg_gap <= 1:
            return "daily", confidence
        elif avg_gap <= 7:
            return "weekly", confidence
        elif avg_gap <= 15:
            return "biweekly", confidence
        elif avg_gap <= 31:
            return "monthly", confidence
        else:
            return "quarterly", confidence

    def _identify_patterns(
        self,
        transactions: List[Tuple[date, str, float]],
        payday: Optional[int]
    ) -> List[SpendingPattern]:
        """Identify spending patterns"""
        patterns = []
        
        # Pattern 1: Payday effect
        if payday:
            patterns.append(SpendingPattern(
                pattern_name="Payday Effect",
                pattern_type="payday_effect",
                days_of_month=[payday],
                days_of_week=None,
                average_increase=15.0,  # Typical 15% increase
                confidence=0.7,
                description=f"Spending increases around day {payday}"
            ))
        
        # Pattern 2: Weekend vs Weekday
        dow_spending = {i: [] for i in range(7)}
        for trans_date, _, amount in transactions:
            dow_spending[trans_date.weekday()].append(amount)
        
        weekend_avg = statistics.mean(
            dow_spending[5] + dow_spending[6]
        ) if (dow_spending[5] or dow_spending[6]) else 0
        weekday_avg = statistics.mean([
            amt for day_amts in [dow_spending[i] for i in range(5)]
            for amt in day_amts
        ])
        
        if weekday_avg > 0 and weekend_avg > weekday_avg * 1.2:
            patterns.append(SpendingPattern(
                pattern_name="Weekend Spender",
                pattern_type="weekly_cycle",
                days_of_month=None,
                days_of_week=[5, 6],  # Sat, Sun
                average_increase=((weekend_avg / weekday_avg - 1.0) * 100),
                confidence=0.8,
                description="You spend more on weekends than weekdays"
            ))
        
        return patterns

    def _calculate_concentration(self, transactions: List[Tuple[date, str, float]]) -> float:
        """
        Calculate Herfindahl index for spending concentration.
        1.0 = all spending in one category
        0.0 = perfectly diversified
        """
        category_totals = {}
        total = 0
        
        for _, category, amount in transactions:
            category_totals[category] = category_totals.get(category, 0) + amount
            total += amount
        
        if total == 0:
            return 0.5
        
        # Calculate HHI
        hhi = sum((amount / total) ** 2 for amount in category_totals.values())
        
        # Normalize to 0-1
        n = len(category_totals)
        normalized = (hhi - (1/n)) / (1 - (1/n)) if n > 1 else 0
        
        return round(max(0.0, min(1.0, normalized)), 2)

    def _calculate_predictability(
        self,
        consistency: SpendingConsistency,
        concentration: float,
        recurring_count: int
    ) -> float:
        """Calculate overall predictability score"""
        
        consistency_scores = {
            SpendingConsistency.VERY_STABLE: 0.9,
            SpendingConsistency.STABLE: 0.7,
            SpendingConsistency.VARIABLE: 0.4,
            SpendingConsistency.UNPREDICTABLE: 0.2,
        }
        
        consistency_score = consistency_scores.get(consistency, 0.5)
        concentration_score = 0.5 + (concentration * 0.5)  # Higher concentration = more predictable
        recurring_score = min(1.0, 0.3 + (recurring_count * 0.1))  # More recurring = more predictable
        
        overall = (consistency_score * 0.4 + concentration_score * 0.3 + recurring_score * 0.3)
        return round(overall, 2)

