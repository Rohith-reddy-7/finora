import logging
from typing import List, Dict, Tuple
from datetime import datetime, timedelta
import statistics

logger = logging.getLogger(__name__)


class AnomalyDetector:
    """
    Detects unusual spending patterns and anomalies in financial data.
    Uses statistical methods to identify outliers and suspicious transactions.
    """
    
    def __init__(self, window_size: int = 30):
        """
        Initialize detector.
        
        Args:
            window_size: Days to consider for baseline calculation
        """
        self.window_size = window_size
        self.anomalies: List[Dict] = []
    
    def detect_spending_spike(
        self,
        monthly_spend: List[float]
    ) -> Tuple[bool, Dict]:
        """
        Detect sudden spike in spending.
        
        Args:
            monthly_spend: List of monthly spending amounts
            
        Returns:
            Tuple of (is_spike, details)
        """
        if len(monthly_spend) < 2:
            return False, {}
        
        try:
            recent = monthly_spend[-1]
            baseline = sum(monthly_spend[:-1]) / len(monthly_spend[:-1])
            
            if baseline == 0:
                return False, {}
            
            spike_percent = ((recent - baseline) / baseline) * 100
            
            if spike_percent > 30:  # 30% increase
                return True, {
                    "type": "spending_spike",
                    "current": recent,
                    "baseline": baseline,
                    "increase_percent": spike_percent,
                    "severity": "high" if spike_percent > 50 else "medium"
                }
        except Exception as e:
            logger.error(f"Error detecting spending spike: {str(e)}")
        
        return False, {}
    
    def detect_category_anomaly(
        self,
        category_amounts: List[float],
        category_name: str
    ) -> Tuple[bool, Dict]:
        """
        Detect anomalies within a specific category.
        
        Args:
            category_amounts: List of amounts for a category
            category_name: Category name
            
        Returns:
            Tuple of (is_anomaly, details)
        """
        if len(category_amounts) < 3:
            return False, {}
        
        try:
            mean = statistics.mean(category_amounts)
            stdev = statistics.stdev(category_amounts) if len(category_amounts) > 1 else 0
            
            if stdev == 0:
                return False, {}
            
            latest = category_amounts[-1]
            z_score = abs((latest - mean) / stdev)
            
            if z_score > 2:
                return True, {
                    "type": "category_anomaly",
                    "category": category_name,
                    "amount": latest,
                    "mean": mean,
                    "z_score": z_score,
                    "severity": "high" if z_score > 3 else "medium"
                }
        except Exception as e:
            logger.error(f"Error detecting category anomaly: {str(e)}")
        
        return False, {}
    
    def detect_irregular_frequency(
        self,
        transaction_dates: List,
        days_lookback: int = 30
    ) -> Tuple[bool, Dict]:
        """
        Detect unusual transaction frequency.
        
        Args:
            transaction_dates: List of transaction dates
            days_lookback: Days to analyze
            
        Returns:
            Tuple of (is_irregular, details)
        """
        if len(transaction_dates) < 5:
            return False, {}
        
        try:
            # Calculate inter-transaction time gaps
            sorted_dates = sorted(transaction_dates)
            gaps = []
            
            for i in range(1, len(sorted_dates)):
                gap = (sorted_dates[i] - sorted_dates[i-1]).days
                gaps.append(gap)
            
            if not gaps:
                return False, {}
            
            mean_gap = statistics.mean(gaps)
            stdev_gap = statistics.stdev(gaps) if len(gaps) > 1 else 0
            
            # Check for unusual clustering or sparsity
            if stdev_gap > mean_gap * 2:
                return True, {
                    "type": "irregular_frequency",
                    "mean_gap_days": mean_gap,
                    "variance": stdev_gap,
                    "severity": "medium",
                    "note": "Unusual transaction frequency pattern detected"
                }
        except Exception as e:
            logger.error(f"Error detecting irregular frequency: {str(e)}")
        
        return False, {}
    
    def detect_duplicate_transaction(
        self,
        amount: float,
        description: str,
        recent_transactions: List[Dict]
    ) -> Tuple[bool, Dict]:
        """
        Detect potential duplicate transactions.
        
        Args:
            amount: Transaction amount
            description: Description
            recent_transactions: List of recent transactions
            
        Returns:
            Tuple of (is_duplicate, details)
        """
        for txn in recent_transactions:
            if abs(txn.get("amount", 0) - amount) < 0.01:
                if self._similar_strings(description, txn.get("description", "")):
                    return True, {
                        "type": "duplicate_transaction",
                        "original_date": txn.get("date"),
                        "amount": amount,
                        "severity": "high"
                    }
        
        return False, {}
    
    @staticmethod
    def _similar_strings(s1: str, s2: str, threshold: float = 0.8) -> bool:
        """Check string similarity (Jaccard index)."""
        words1 = set(s1.lower().split())
        words2 = set(s2.lower().split())
        
        if not words1 or not words2:
            return False
        
        intersection = len(words1 & words2)
        union = len(words1 | words2)
        
        return (intersection / union) > threshold
    
    def detect_budget_breach(
        self,
        total_spent: float,
        budget: float
    ) -> Tuple[bool, Dict]:
        """
        Detect if spending exceeds budget.
        
        Args:
            total_spent: Total spending amount
            budget: Budget limit
            
        Returns:
            Tuple of (is_breach, details)
        """
        if budget <= 0:
            return False, {}
        
        if total_spent > budget:
            percent_over = ((total_spent - budget) / budget) * 100
            return True, {
                "type": "budget_breach",
                "amount_over": total_spent - budget,
                "percent_over": percent_over,
                "severity": "high" if percent_over > 20 else "medium"
            }
        
        return False, {}
    
    def get_all_anomalies(self) -> List[Dict]:
        """Get all detected anomalies."""
        return self.anomalies


# Global detector instance
_detector = AnomalyDetector()


def detect_spike(monthly_spend: List[float]) -> Tuple[bool, Dict]:
    """Detect spending spike."""
    return _detector.detect_spending_spike(monthly_spend)


def detect_category_outlier(category_amounts: List[float], category_name: str) -> Tuple[bool, Dict]:
    """Detect category anomaly."""
    return _detector.detect_category_anomaly(category_amounts, category_name)


def detect_irregular_patterns(transaction_dates: List) -> Tuple[bool, Dict]:
    """Detect irregular transaction patterns."""
    return _detector.detect_irregular_frequency(transaction_dates)


def detect_duplicate(amount: float, description: str, recent_txns: List[Dict]) -> Tuple[bool, Dict]:
    """Detect duplicate transactions."""
    return _detector.detect_duplicate_transaction(amount, description, recent_txns)


def detect_budget_risk(total_spent: float, budget: float) -> Tuple[bool, Dict]:
    """Detect budget breach."""
    return _detector.detect_budget_breach(total_spent, budget)
