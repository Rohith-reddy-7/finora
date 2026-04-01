"""
Utility functions for Finora
Includes validators, formatters, and helpers
"""

import logging
from typing import Dict, List, Tuple
from datetime import datetime, date

logger = logging.getLogger(__name__)


class ValidationError(Exception):
    """Custom validation error"""
    pass


class EmailValidator:
    """Email validation utilities"""
    
    @staticmethod
    def is_valid(email: str) -> bool:
        """Basic email validation"""
        import re
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None


class AmountValidator:
    """Amount/currency validation utilities"""
    
    @staticmethod
    def is_valid_amount(amount: float, max_amount: float = 1_000_000) -> bool:
        """Validate transaction amount"""
        try:
            amount = float(amount)
            return 0 < amount <= max_amount
        except (ValueError, TypeError):
            return False
    
    @staticmethod
    def format_amount(amount: float, currency: str = "₹") -> str:
        """Format amount with currency symbol"""
        return f"{currency} {amount:,.2f}"


class DateValidator:
    """Date validation utilities"""
    
    @staticmethod
    def is_valid_date(date_obj) -> bool:
        """Check if valid date"""
        return isinstance(date_obj, (date, datetime))
    
    @staticmethod
    def is_future_date(date_obj) -> bool:
        """Check if date is in future"""
        if not DateValidator.is_valid_date(date_obj):
            return False
        return date_obj.date() if isinstance(date_obj, datetime) else date_obj > date.today()


class CategoryValidator:
    """Category validation utilities"""
    
    VALID_CATEGORIES = [
        "Food & Dining",
        "Transport",
        "Entertainment",
        "Utilities",
        "Healthcare",
        "Shopping",
        "Subscriptions",
        "Travel",
        "Education",
        "Finance & Insurance",
        "Uncategorized"
    ]
    
    @staticmethod
    def is_valid(category: str) -> bool:
        """Check if category is valid"""
        return category in CategoryValidator.VALID_CATEGORIES
    
    @staticmethod
    def get_closest_match(category: str) -> str:
        """Get closest matching category"""
        category_lower = category.lower()
        
        for valid_cat in CategoryValidator.VALID_CATEGORIES:
            if valid_cat.lower() == category_lower:
                return valid_cat
        
        return "Uncategorized"


class TransactionValidator:
    """Transaction validation utilities"""
    
    @staticmethod
    def validate_all_fields(
        user_id: int,
        amount: float,
        category: str,
        transaction_date,
        description: str = ""
    ) -> Tuple[bool, str]:
        """Validate all transaction fields"""
        
        # Validate user ID
        if not isinstance(user_id, int) or user_id <= 0:
            return False, "Invalid user ID"
        
        # Validate amount
        if not AmountValidator.is_valid_amount(amount):
            return False, "Invalid amount"
        
        # Validate category
        if not category or len(category.strip()) == 0:
            return False, "Category is required"
        
        if not CategoryValidator.is_valid(category):
            return False, f"Invalid category. Valid categories: {', '.join(CategoryValidator.VALID_CATEGORIES)}"
        
        # Validate date
        if not DateValidator.is_valid_date(transaction_date):
            return False, "Invalid transaction date"
        
        if DateValidator.is_future_date(transaction_date):
            return False, "Transaction date cannot be in the future"
        
        # Validate description
        if description and len(description) > 500:
            return False, "Description too long (max 500 characters)"
        
        return True, ""


class StatisticsHelper:
    """Statistical helper functions"""
    
    @staticmethod
    def calculate_mean(values: List[float]) -> float:
        """Calculate mean"""
        if not values:
            return 0.0
        return sum(values) / len(values)
    
    @staticmethod
    def calculate_std_dev(values: List[float]) -> float:
        """Calculate standard deviation"""
        if len(values) < 2:
            return 0.0
        
        mean = StatisticsHelper.calculate_mean(values)
        variance = sum((x - mean) ** 2 for x in values) / len(values)
        return variance ** 0.5
    
    @staticmethod
    def calculate_z_score(value: float, mean: float, std_dev: float) -> float:
        """Calculate Z-score"""
        if std_dev == 0:
            return 0.0
        return abs((value - mean) / std_dev)
    
    @staticmethod
    def get_percentile(values: List[float], percentile: int) -> float:
        """Get value at percentile"""
        if not values or percentile < 0 or percentile > 100:
            return 0.0
        
        sorted_values = sorted(values)
        index = int((percentile / 100) * len(sorted_values))
        return sorted_values[min(index, len(sorted_values) - 1)]


class FormatHelper:
    """Formatting helper functions"""
    
    @staticmethod
    def format_percentage(value: float, decimals: int = 1) -> str:
        """Format as percentage"""
        return f"{value:.{decimals}f}%"
    
    @staticmethod
    def format_currency(amount: float, currency: str = "INR") -> str:
        """Format currency"""
        symbols = {
            "INR": "₹",
            "USD": "$",
            "EUR": "€",
            "GBP": "£"
        }
        symbol = symbols.get(currency, currency)
        return f"{symbol} {amount:,.2f}"
    
    @staticmethod
    def format_date(date_obj) -> str:
        """Format date to string"""
        if isinstance(date_obj, datetime):
            return date_obj.strftime("%Y-%m-%d %H:%M:%S")
        elif isinstance(date_obj, date):
            return date_obj.strftime("%Y-%m-%d")
        return str(date_obj)
    
    @staticmethod
    def shorten_text(text: str, max_length: int = 50) -> str:
        """Shorten text with ellipsis"""
        if len(text) <= max_length:
            return text
        return text[:max_length - 3] + "..."


class ResponseHelper:
    """Response formatting helper"""
    
    @staticmethod
    def success(message: str, data: Dict = None, **kwargs) -> Dict:
        """Format success response"""
        response = {
            "status": "success",
            "message": message,
            "data": data or {}
        }
        response.update(kwargs)
        return response
    
    @staticmethod
    def error(message: str, code: str = "ERROR", **kwargs) -> Dict:
        """Format error response"""
        response = {
            "status": "error",
            "message": message,
            "code": code
        }
        response.update(kwargs)
        return response
    
    @staticmethod
    def paginated(items: List, total: int, page: int, page_size: int) -> Dict:
        """Format paginated response"""
        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size
        }
