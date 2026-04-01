import logging
from typing import Optional, Dict, List
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.expense import Expense

logger = logging.getLogger(__name__)


class CategoryFeedback:
    """
    Self-learning system that improves categorization based on user corrections.
    Stores user feedback and learns from categorization mistakes.
    """
    
    def __init__(self):
        self.feedback_count = 0
        self.correction_patterns: Dict[str, Dict[str, int]] = {}
    
    def record_feedback(
        self,
        user_id: int,
        transaction_id: int,
        original_category: str,
        corrected_category: str,
        description: str,
        db: Session
    ) -> bool:
        """
        Record user correction for a miscategorized transaction.
        
        Args:
            user_id: User ID
            transaction_id: Expense ID
            original_category: AI's suggested category
            corrected_category: User's correct category
            description: Transaction description
            db: Database session
            
        Returns:
            True if feedback recorded successfully
        """
        try:
            # Update the expense with correct category
            expense = db.query(Expense).filter(
                Expense.id == transaction_id,
                Expense.user_id == user_id
            ).first()
            
            if not expense:
                logger.warning(f"Expense {transaction_id} not found for user {user_id}")
                return False
            
            expense.category = corrected_category
            db.commit()
            
            # Learn from correction
            self._learn_pattern(original_category, corrected_category, description)
            self.feedback_count += 1
            
            logger.info(
                f"Feedback recorded: {original_category} -> {corrected_category} "
                f"for '{description}' (User {user_id})"
            )
            return True
            
        except Exception as e:
            logger.error(f"Error recording feedback: {str(e)}")
            db.rollback()
            return False
    
    def _learn_pattern(
        self,
        original_category: str,
        corrected_category: str,
        description: str
    ) -> None:
        """Learn correction patterns for future predictions."""
        key = f"{original_category}_to_{corrected_category}"
        
        if key not in self.correction_patterns:
            self.correction_patterns[key] = {}
        
        # Extract keywords from description
        words = description.lower().split()
        for word in words:
            if len(word) > 3:  # Skip short words
                self.correction_patterns[key][word] = \
                    self.correction_patterns[key].get(word, 0) + 1
    
    def get_correction_insights(self) -> Dict:
        """Get insights from collected feedback."""
        if not self.correction_patterns:
            return {"total_corrections": 0, "patterns": []}
        
        insights = []
        for correction_type, keywords in self.correction_patterns.items():
            sorted_keywords = sorted(keywords.items(), key=lambda x: x[1], reverse=True)
            insights.append({
                "correction": correction_type,
                "frequency": sum(keywords.values()),
                "top_keywords": [k[0] for k in sorted_keywords[:5]]
            })
        
        return {
            "total_corrections": self.feedback_count,
            "correction_types": len(self.correction_patterns),
            "patterns": sorted(insights, key=lambda x: x["frequency"], reverse=True)
        }


class TransactionValidator:
    """Validate transaction data before insertion."""
    
    @staticmethod
    def validate_expense(
        user_id: int,
        amount: float,
        category: str,
        date
    ) -> tuple[bool, str]:
        """
        Validate expense data.
        
        Args:
            user_id: User ID
            amount: Transaction amount
            category: Category
            date: Transaction date
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if user_id <= 0:
            return False, "Invalid user ID"
        
        if amount <= 0 or amount > 1_000_000:
            return False, "Invalid amount"
        
        if not category or len(category.strip()) == 0:
            return False, "Category is required"
        
        if category == "Uncategorized" or len(category) > 50:
            return False, "Invalid category"
        
        return True, ""
    
    @staticmethod
    def flag_unusual_transaction(
        amount: float,
        user_avg: float,
        user_std: float
    ) -> Dict:
        """
        Flag potentially unusual transactions for review.
        
        Args:
            amount: Transaction amount
            user_avg: User's average transaction amount
            user_std: Standard deviation of user's transactions
            
        Returns:
            Dictionary with anomaly flags
        """
        flags = {
            "is_unusual": False,
            "reasons": [],
            "confidence": 0.0
        }
        
        if user_avg == 0:
            return flags
        
        z_score = abs((amount - user_avg) / max(user_std, 1))
        
        if z_score > 3:
            flags["is_unusual"] = True
            flags["reasons"].append("Extreme outlier (3+ std devs)")
            flags["confidence"] = 0.95
        elif z_score > 2:
            flags["is_unusual"] = True
            flags["reasons"].append("Significant outlier (2+ std devs)")
            flags["confidence"] = 0.8
        elif amount > user_avg * 2:
            flags["is_unusual"] = True
            flags["reasons"].append("Double average transaction")
            flags["confidence"] = 0.6
        
        return flags


# Global feedback engine instance
_feedback_engine = CategoryFeedback()


def record_user_correction(
    user_id: int,
    transaction_id: int,
    original_category: str,
    corrected_category: str,
    description: str,
    db: Session
) -> bool:
    """Record user correction for learning."""
    return _feedback_engine.record_feedback(
        user_id, transaction_id, original_category, corrected_category, description, db
    )


def get_feedback_insights() -> Dict:
    """Get learning insights from collected feedback."""
    return _feedback_engine.get_correction_insights()


def flag_anomaly(amount: float, user_avg: float, user_std: float) -> Dict:
    """Flag unusual transactions."""
    return TransactionValidator.flag_unusual_transaction(amount, user_avg, user_std)


def validate_expense(user_id: int, amount: float, category: str, date) -> tuple[bool, str]:
    """Validate expense data."""
    return TransactionValidator.validate_expense(user_id, amount, category, date)
