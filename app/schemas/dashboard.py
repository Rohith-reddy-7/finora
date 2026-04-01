from pydantic import BaseModel
from typing import Dict

class DashboardResponse(BaseModel):
    total_spent: float
    total_budget: float
    monthly_income: float
    risk_score: float
    category_breakdown: Dict[str, float]
    trend: float
