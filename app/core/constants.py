"""
Finora Core Constants
Application-wide constants and enums
"""

from enum import Enum
from typing import Set


# ==================== ACCOUNT TYPES ====================
class AccountType(str, Enum):
    """Types of financial accounts"""
    CHECKING = "checking"
    SAVINGS = "savings"
    CREDIT_CARD = "credit_card"
    DEBIT_CARD = "debit_card"
    WALLET = "wallet"
    INVESTMENT = "investment"
    LOAN = "loan"
    OTHER = "other"


# ==================== CURRENCY ====================
class Currency(str, Enum):
    """Supported currencies"""
    INR = "INR"
    USD = "USD"
    EUR = "EUR"
    GBP = "GBP"


# ==================== TRANSACTION TYPES ====================
class TransactionType(str, Enum):
    """Transaction classification"""
    EXPENSE = "expense"
    INCOME = "income"
    TRANSFER = "transfer"
    REFUND = "refund"


# ==================== EXPENSE CATEGORIES ====================
class ExpenseCategory(str, Enum):
    """Standard expense categories"""
    FOOD_DINING = "Food & Dining"
    GROCERIES = "Groceries"
    TRANSPORT = "Transport"
    FUEL = "Fuel"
    ENTERTAINMENT = "Entertainment"
    SHOPPING = "Shopping"
    PERSONAL_CARE = "Personal Care"
    HEALTH = "Health"
    EDUCATION = "Education"
    UTILITIES = "Utilities"
    RENT = "Rent"
    INSURANCE = "Insurance"
    SUBSCRIPTIONS = "Subscriptions"
    TRANSFER = "Transfer"
    INVESTMENT = "Investment"
    SAVINGS = "Savings"
    BUSINESS = "Business"
    TAXES = "Taxes"
    UNCATEGORIZED = "Uncategorized"
    OTHER = "Other"


class IncomeCategory(str, Enum):
    """Standard income categories"""
    SALARY = "Salary"
    FREELANCE = "Freelance"
    BUSINESS = "Business"
    INVESTMENT = "Investment"
    BONUS = "Bonus"
    REFUND = "Refund"
    GIFT = "Gift"
    OTHER_INCOME = "Other Income"


# ==================== SPENDING PATTERNS ====================
class SpendingPattern(str, Enum):
    """Detected spending patterns"""
    RECURRING = "recurring"
    OCCASIONAL = "occasional"
    SEASONAL = "seasonal"
    SPIKE = "spike"
    ANOMALY = "anomaly"


# ==================== RISK LEVELS ====================
class RiskLevel(str, Enum):
    """Financial risk assessment levels"""
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


# ==================== AI CONFIDENCE ====================
class ConfidenceLevel(str, Enum):
    """AI confidence score ranges"""
    VERY_LOW = "very_low"      # 0-20%
    LOW = "low"                # 20-40%
    MODERATE = "moderate"      # 40-60%
    HIGH = "high"              # 60-80%
    VERY_HIGH = "very_high"    # 80-100%


# ==================== NOTIFICATIONS ====================
class NotificationType(str, Enum):
    """Types of notifications"""
    BUDGET_WARNING = "budget_warning"
    BUDGET_EXCEEDED = "budget_exceeded"
    ANOMALY_ALERT = "anomaly_alert"
    SAVINGS_MILESTONE = "savings_milestone"
    RECOMMENDATION = "recommendation"
    ACCOUNT_ACTIVITY = "account_activity"


# ==================== SIMULATION TYPES ====================
class SimulationType(str, Enum):
    """Types of financial simulations"""
    SPENDING_PROJECTION = "spending_projection"
    SAVINGS_GOAL = "savings_goal"
    WHAT_IF_ANALYSIS = "what_if_analysis"
    BUDGET_SCENARIO = "budget_scenario"


# ==================== API LIMITS ====================
class Limits:
    """Application resource limits"""
    MAX_ACCOUNTS_PER_USER = 10
    MAX_BUDGETS_PER_ACCOUNT = 20
    MAX_TRANSACTIONS_PER_PAGE = 100
    MAX_FILE_UPLOAD_SIZE_MB = 50
    MIN_TRANSACTION_AMOUNT = 0.01
    MAX_TRANSACTION_AMOUNT = 9_999_999.99
    
    # JWT
    ACCESS_TOKEN_EXPIRE_MINUTES = 60
    REFRESH_TOKEN_EXPIRE_DAYS = 7
    
    # Rate limiting
    REQUESTS_PER_MINUTE = 60
    REQUESTS_PER_HOUR = 1000
    
    # Data retention
    TRANSACTION_HISTORY_MONTHS = 36  # 3 years
    ANALYTICS_CACHE_TTL_SECONDS = 3600  # 1 hour


# ==================== AI THRESHOLDS ====================
class AIThresholds:
    """Thresholds for AI decision making"""
    MIN_CATEGORIZATION_CONFIDENCE = 0.75  # 75% confidence required
    ANOMALY_Z_SCORE_THRESHOLD = 2.0  # 2 standard deviations
    SPENDING_SPIKE_THRESHOLD = 0.30  # 30% increase
    MIN_SAMPLES_FOR_PATTERN_DETECTION = 5
    MIN_SAMPLES_FOR_ANOMALY_DETECTION = 10


# ==================== RISK THRESHOLDS ====================
class RiskThresholds:
    """Financial risk assessment thresholds"""
    CRITICAL_RISK_SCORE = 75
    HIGH_RISK_SCORE = 60
    MODERATE_RISK_SCORE = 40
    LOW_RISK_SCORE = 0
    
    # Spending ratios
    MAX_FOOD_PERCENTAGE = 0.15  # 15% of income
    MAX_TRANSPORT_PERCENTAGE = 0.10
    MAX_ENTERTAINMENT_PERCENTAGE = 0.08


# ==================== FILTERS ====================
DEFAULT_EXPENSE_CATEGORIES = [cat.value for cat in ExpenseCategory]
DEFAULT_INCOME_CATEGORIES = [cat.value for cat in IncomeCategory]
ALL_CATEGORIES = DEFAULT_EXPENSE_CATEGORIES + DEFAULT_INCOME_CATEGORIES
TRANSACTION_SOURCES = ["manual", "csv_upload", "pdf_upload", "bank_import", "phonepe_statement"]


# ==================== DEFAULTS ====================
class Defaults:
    """Application defaults"""
    CURRENCY = Currency.INR.value
    LANGUAGE = "en"
    TIMEZONE = "Asia/Kolkata"
    DATE_FORMAT = "%Y-%m-%d"
    DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S"
    DECIMAL_PLACES = 2
