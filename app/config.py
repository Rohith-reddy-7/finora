"""
Finora Configuration Module
Manages application settings and constants
"""

import os
from enum import Enum


class Environment(str, Enum):
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class Settings:
    """Application settings"""
    
    # Environment
    ENVIRONMENT = os.getenv("ENVIRONMENT", Environment.DEVELOPMENT)
    DEBUG = ENVIRONMENT == Environment.DEVELOPMENT
    
    # Database
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./finora.db")
    
    # Security
    SECRET_KEY = os.getenv("SECRET_KEY", "SUPER_SECRET_KEY_CHANGE_THIS_IN_PRODUCTION")
    ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES = 60
    
    # Features
    ENABLE_ML_CATEGORIZATION = True
    ENABLE_ANOMALY_DETECTION = True
    ENABLE_RISK_SCORING = True
    ENABLE_FEEDBACK_LEARNING = True
    
    # ML Model settings
    MIN_TRAINING_SAMPLES = 4
    MIN_PREDICTION_SAMPLES = 3
    
    # Risk scoring
    CRITICAL_RISK_THRESHOLD = 75
    HIGH_RISK_THRESHOLD = 60
    MODERATE_RISK_THRESHOLD = 40
    
    # Anomaly detection
    SPENDING_SPIKE_THRESHOLD = 0.30  # 30% increase
    ANOMALY_Z_SCORE_THRESHOLD = 2.0  # 2 std deviations
    
    # API settings
    MAX_FILE_SIZE_MB = 50
    MAX_TRANSACTIONS_PER_BATCH = 10000
    REQUEST_TIMEOUT_SECONDS = 300  # 5 minutes for large file uploads
    UPLOAD_BATCH_SIZE = 50  # Batch commits for upload processing
    
    # Logging
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # CORS
    ALLOWED_ORIGINS = [
        "http://localhost",
        "http://localhost:3000",
        "http://localhost:3001",
        "http://localhost:3002",
        "http://localhost:3003",
        "http://localhost:3004",
        "http://localhost:3005",
        "http://localhost:8000",
        "http://127.0.0.1",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:3001",
        "http://127.0.0.1:3002",
        "http://127.0.0.1:3003",
        "http://127.0.0.1:3004",
        "http://127.0.0.1:3005",
        "http://127.0.0.1:8000",
    ]


# Category defaults
DEFAULT_CATEGORIES = [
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


# Risk level descriptions
RISK_LEVELS = {
    "Healthy": {
        "range": (0, 25),
        "color": "green",
        "action": "Maintain current spending habits"
    },
    "Low": {
        "range": (25, 40),
        "color": "lightgreen",
        "action": "Monitor spending trends"
    },
    "Moderate": {
        "range": (40, 60),
        "color": "yellow",
        "action": "Review spending patterns"
    },
    "High": {
        "range": (60, 75),
        "color": "orange",
        "action": "Implement budget controls"
    },
    "Critical": {
        "range": (75, 100),
        "color": "red",
        "action": "Take immediate action"
    }
}


# Settings instance
settings = Settings()
