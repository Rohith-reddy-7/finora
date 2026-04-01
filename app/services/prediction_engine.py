"""
Predictive Engine - Statistical Financial Forecasting
Production-grade time series prediction without ML libraries.
Forecasts spending, balance trajectory, anomaly probability.
"""

from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, date, timedelta
from collections import deque
import statistics


@dataclass
class SpendingForecast:
    """Spending forecast result"""
    projected_end_of_month: float
    daily_average: float
    trend_direction: str  # "increasing", "decreasing", "stable"
    trend_strength: float  # 0-1, how strong is the trend
    days_until_budget_exhaustion: Optional[int]  # None if won't exhaust
    high_spending_probability: float  # 0-1, likelihood of overspending
    anomaly_probability: float  # 0-1, likelihood of anomaly


@dataclass
class BehavioralPattern:
    """Identified user spending pattern"""
    pattern_type: str  # "payday_effect", "weekly_cycle", "monthly_pattern"
    strength: float  # 0-1
    start_date: date
    recurrence_days: Optional[int] = None  # For weekly patterns


class PredictiveEngine:
    """
    Statistical forecasting engine.
    Predicts spending, cash flow, and risks without ML.
    Uses time-series analysis, moving averages, and trend detection.
    """

    def __init__(self, min_data_points: int = 7):
        """
        Initialize predictor.
        
        Args:
            min_data_points: Minimum data points needed for forecasting
        """
        self.min_data_points = min_data_points

    def forecast_end_of_month_spending(
        self,
        daily_spending: List[Tuple[date, float]],
        today: date = None
    ) -> SpendingForecast:
        """
        Forecast end-of-month spending using trend analysis.
        
        Approach:
        1. Calculate rolling averages (7-day, 14-day)
        2. Detect trend (polynomial fit or slope analysis)
        3. Project to month end
        4. Calculate confidence
        
        Args:
            daily_spending: List of (date, amount) tuples
            today: Current date (default: today)
        
        Returns:
            SpendingForecast with projected spending
        """
        if today is None:
            today = date.today()
        
        if len(daily_spending) < self.min_data_points:
            # Insufficient data - use daily average as fallback
            daily_amounts = [amt for _, amt in daily_spending]
            daily_avg = sum(daily_amounts) / len(daily_amounts) if daily_amounts else 0
            days_left = (today.replace(day=1) + timedelta(days=32)).replace(day=1) - today
            
            return SpendingForecast(
                projected_end_of_month=daily_avg * days_left.days,
                daily_average=daily_avg,
                trend_direction="stable",
                trend_strength=0.0,
                days_until_budget_exhaustion=None,
                high_spending_probability=0.3,
                anomaly_probability=0.2,
            )
        
        # Sort by date
        daily_spending = sorted(daily_spending, key=lambda x: x[0])
        
        # Extract amounts
        amounts = [amt for _, amt in daily_spending[-30:]]  # Last 30 days
        
        # === MOVING AVERAGES ===
        ma_7 = self._moving_average(amounts, 7)
        ma_14 = self._moving_average(amounts, 14)
        
        # Use most recent 7-day average
        current_daily_avg = ma_7[-1] if ma_7 else statistics.mean(amounts[-7:])
        
        # === TREND ANALYSIS ===
        trend_direction, trend_strength = self._detect_trend(amounts)
        
        # === PROJECTION ===
        # Days remaining in month
        days_left_in_month = (today.replace(day=1) + timedelta(days=32)).replace(day=1) - today
        days_left_in_month = days_left_in_month.days
        
        # Project with trend adjustment
        if trend_direction == "increasing":
            # Trend up - accelerate projection by trend strength
            adjustment_factor = 1.0 + (trend_strength * 0.2)
        elif trend_direction == "decreasing":
            # Trend down - decelerate projection
            adjustment_factor = 1.0 - (trend_strength * 0.15)
        else:
            adjustment_factor = 1.0
        
        total_spent_this_month = sum(amt for d, amt in daily_spending if d.month == today.month)
        projected_eom = total_spent_this_month + (current_daily_avg * adjustment_factor * days_left_in_month)
        
        # === RISK SCORING ===
        # High spending probability based on recent increase
        recent_amounts = amounts[-7:]
        high_spending_prob = self._calculate_overspending_probability(recent_amounts)
        
        # Anomaly probability based on variance
        anomaly_prob = self._calculate_anomaly_probability(amounts)
        
        return SpendingForecast(
            projected_end_of_month=round(projected_eom, 2),
            daily_average=round(current_daily_avg, 2),
            trend_direction=trend_direction,
            trend_strength=round(trend_strength, 2),
            days_until_budget_exhaustion=None,
            high_spending_probability=round(high_spending_prob, 2),
            anomaly_probability=round(anomaly_prob, 2),
        )

    def forecast_cash_runway(
        self,
        current_balance: float,
        daily_spending_history: List[Tuple[date, float]],
        risk_threshold: float = 0.7
    ) -> int:
        """
        Forecast days until cash runs out at current spending rate.
        
        Args:
            current_balance: Current available balance
            daily_spending_history: Historical spending
            risk_threshold: At what level to flag (default 70% of balance)
        
        Returns:
            Days until balance runs out
        """
        if not daily_spending_history:
            return 365  # Default to 1 year if no data
        
        # Get recent daily average
        amounts = [amt for _, amt in daily_spending_history[-30:]]
        if not amounts:
            return 365
        
        daily_avg = statistics.mean(amounts)
        
        if daily_avg <= 0:
            return 365
        
        # Use risk threshold
        effective_balance = current_balance * risk_threshold
        
        days_left = int(effective_balance / daily_avg)
        return max(1, days_left)

    def identify_spending_patterns(
        self,
        daily_spending: List[Tuple[date, float]]
    ) -> List[BehavioralPattern]:
        """
        Identify recurring spending patterns.
        
        Patterns:
        - Payday effect (spike on payday)
        - Weekly cycles (e.g., weekend spending)
        - Monthly patterns (e.g., rent, subscriptions)
        
        Args:
            daily_spending: Historical spending
        
        Returns:
            List of identified patterns
        """
        if len(daily_spending) < 14:
            return []
        
        patterns = []
        
        # === WEEKLY PATTERN DETECTION ===
        # Group by day of week and compare spending
        dow_spending = {i: [] for i in range(7)}
        
        for date_obj, amount in daily_spending:
            dow = date_obj.weekday()
            dow_spending[dow].append(amount)
        
        # Check if weekends spend more than weekdays
        weekend_avg = (statistics.mean(dow_spending[5]) + statistics.mean(dow_spending[6])) / 2 if dow_spending[5] and dow_spending[6] else 0
        weekday_avg = statistics.mean([amt for day, amts in dow_spending.items() if day < 5 for amt in amts] or [0])
        
        if weekday_avg > 0 and (weekend_avg / weekday_avg) > 1.2:
            patterns.append(BehavioralPattern(
                pattern_type="weekly_cycle",
                strength=min(1.0, (weekend_avg / weekday_avg - 1.0)),
                start_date=daily_spending[0][0],
                recurrence_days=7
            ))
        
        # === PAYDAY EFFECT ===
        # Look for spikes on specific days (e.g., 1st, 15th)
        payday_candidates = [1, 5, 10, 15, 20, 25]
        
        for payday in payday_candidates:
            payday_spending = [amt for d, amt in daily_spending if d.day == payday]
            if not payday_spending:
                continue
            
            payday_avg = statistics.mean(payday_spending)
            other_days_avg = statistics.mean([amt for d, amt in daily_spending if d.day != payday])
            
            if other_days_avg > 0 and (payday_avg / other_days_avg) > 1.5:
                patterns.append(BehavioralPattern(
                    pattern_type="payday_effect",
                    strength=min(1.0, (payday_avg / other_days_avg - 1.0) / 2),
                    start_date=daily_spending[0][0],
                    recurrence_days=30  # Monthly
                ))
                break
        
        return patterns

    def predict_category_spike(
        self,
        category_history: Dict[str, List[Tuple[date, float]]],
        threshold_multiplier: float = 1.5
    ) -> Dict[str, float]:
        """
        Predict likelihood of spike in each category.
        
        Args:
            category_history: Historical spending by category
            threshold_multiplier: What constitutes a "spike" (1.5 = 50% above average)
        
        Returns:
            Dict: category -> probability of spike
        """
        spike_probs = {}
        
        for category, spending in category_history.items():
            if len(spending) < 5:
                spike_probs[category] = 0.2  # Low confidence
                continue
            
            amounts = [amt for _, amt in spending[-30:]]
            
            if not amounts:
                spike_probs[category] = 0.2
                continue
            
            # Calculate threshold
            avg = statistics.mean(amounts)
            variance = statistics.variance(amounts) if len(amounts) > 1 else 0
            threshold = avg * threshold_multiplier
            
            # Count spikes
            spike_count = sum(1 for amt in amounts if amt >= threshold)
            spike_prob = spike_count / len(amounts)
            
            spike_probs[category] = round(spike_prob, 2)
        
        return spike_probs

    # === PRIVATE METHODS ===

    def _moving_average(self, values: List[float], window: int) -> List[float]:
        """Calculate moving average"""
        if len(values) < window:
            return []
        
        result = []
        for i in range(len(values) - window + 1):
            avg = statistics.mean(values[i:i+window])
            result.append(avg)
        
        return result

    def _detect_trend(self, values: List[float]) -> Tuple[str, float]:
        """
        Detect trend direction and strength using simple linear regression.
        
        Returns:
            (direction: "increasing"/"decreasing"/"stable", strength: 0-1)
        """
        if len(values) < 3:
            return "stable", 0.0
        
        # Use last half of data for trend (more recent)
        recent = values[len(values)//2:]
        
        if len(recent) < 2:
            return "stable", 0.0
        
        # Simple linear regression
        n = len(recent)
        x_values = list(range(n))
        y_values = recent
        
        x_mean = statistics.mean(x_values)
        y_mean = statistics.mean(y_values)
        
        # Calculate slope
        numerator = sum((x - x_mean) * (y - y_mean) for x, y in zip(x_values, y_values))
        denominator = sum((x - x_mean) ** 2 for x in x_values)
        
        if denominator == 0:
            return "stable", 0.0
        
        slope = numerator / denominator
        
        # Determine direction
        if slope > y_mean * 0.05:  # 5% increase per period
            direction = "increasing"
        elif slope < -y_mean * 0.05:
            direction = "decreasing"
        else:
            direction = "stable"
        
        # Calculate strength (how strong is the trend relative to variation)
        std_dev = statistics.stdev(y_values) if len(y_values) > 1 else 0
        if std_dev > 0:
            strength = min(1.0, abs(slope) / (std_dev + 0.01))
        else:
            strength = 0.0
        
        return direction, strength

    def _calculate_overspending_probability(self, recent_spending: List[float]) -> float:
        """
        Calculate probability of overspending based on recent increase.
        """
        if len(recent_spending) < 3:
            return 0.3
        
        recent_avg = statistics.mean(recent_spending[-3:])
        older_avg = statistics.mean(recent_spending[:-3]) if len(recent_spending) > 3 else recent_spending[0]
        
        if older_avg == 0:
            return 0.3
        
        increase_ratio = (recent_avg / older_avg) - 1.0
        
        if increase_ratio > 0.2:  # 20% increase
            return min(1.0, 0.5 + (increase_ratio * 2))
        elif increase_ratio > 0.05:
            return 0.4
        else:
            return 0.25

    def _calculate_anomaly_probability(self, spending: List[float]) -> float:
        """
        Calculate probability of next transaction being anomalous.
        Based on coefficient of variation.
        """
        if len(spending) < 3:
            return 0.2
        
        mean = statistics.mean(spending)
        variance = statistics.variance(spending)
        
        if mean == 0:
            return 0.2
        
        std_dev = variance ** 0.5
        cv = std_dev / mean  # Coefficient of variation
        
        # Higher CV = more variable = higher anomaly probability
        if cv > 1.0:
            return min(1.0, cv / 3.0)
        else:
            return cv * 0.3

