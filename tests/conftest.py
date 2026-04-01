"""
Pytest Configuration
Shared fixtures and configuration for test suite
"""

import pytest
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture
def sample_monthly_spend():
    """Sample monthly spending data"""
    return [5000, 5100, 5200, 5300, 5400, 5500]


@pytest.fixture
def sample_category_spend():
    """Sample category spending distribution"""
    return {
        "Food & Dining": 2000,
        "Transport": 1500,
        "Entertainment": 800,
        "Utilities": 500
    }


@pytest.fixture
def sample_transactions():
    """Sample transaction data"""
    from datetime import date
    return [
        {
            "amount": 500,
            "description": "Starbucks Coffee",
            "category": "Food & Dining",
            "date": date.today(),
            "type": "expense"
        },
        {
            "amount": 2000,
            "description": "Amazon Purchase",
            "category": "Shopping",
            "date": date.today(),
            "type": "expense"
        },
        {
            "amount": 1500,
            "description": "Uber Ride",
            "category": "Transport",
            "date": date.today(),
            "type": "expense"
        }
    ]


@pytest.fixture
def healthy_user_profile():
    """Profile for healthy spending user"""
    return {
        "income": 10000,
        "total_spent": 3000,
        "category_spend": {"Food": 1500, "Transport": 1500},
        "monthly_spend": [3000, 3100, 3000, 3200]
    }


@pytest.fixture
def risky_user_profile():
    """Profile for risky spending user"""
    return {
        "income": 10000,
        "total_spent": 8000,
        "category_spend": {"Food": 8000},
        "monthly_spend": [8000, 8500, 7800, 8300]
    }


def pytest_configure(config):
    """Configure pytest"""
    config.addinivalue_line("markers", "unit: mark test as unit test")
    config.addinivalue_line("markers", "integration: mark test as integration test")
    config.addinivalue_line("markers", "performance: mark test as performance test")
