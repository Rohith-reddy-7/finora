from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.expense import Expense
from app.models.user import User
from app.schemas.dashboard import DashboardResponse
from app.services.auth_service import get_current_user
from app.services.risk_engine import calculate_risk_score
from app.services.ml_engine import predict_next
from app.services.warning_engine import generate_warning
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/", response_model=DashboardResponse)
def dashboard(db: Session = Depends(get_db), current_user: int = Depends(get_current_user)):
    try:
        expenses = db.query(Expense).filter(
            Expense.user_id == current_user,
            Expense.type == 'expense'  # Only get expenses, not income
        ).all()
        user = db.query(User).filter(User.id == current_user).first()

        # EDGE CASE: no expenses
        if not expenses:
            return {
                "total_spent": 0.0,
                "total_budget": user.monthly_budget if user else 0.0,
                "monthly_income": user.monthly_income if user else 0.0,
                "risk_score": 0.0,
                "category_breakdown": {},
                "trend": 0.0
            }

        total_spent = sum(e.amount for e in expenses if e and e.amount)

        category_breakdown = {}
        monthly_spend = []

        for e in expenses:
            if e and e.amount:
                category_breakdown[e.category] = category_breakdown.get(e.category, 0) + e.amount
                monthly_spend.append(e.amount)

        income = user.monthly_income if user else 10000

        risk_score = calculate_risk_score(income, total_spent, category_breakdown, monthly_spend)
        
        # Safe prediction - handle empty or single item list
        trend = 0.0
        if monthly_spend and len(monthly_spend) > 1:
            try:
                prediction = predict_next(monthly_spend)
                if prediction and monthly_spend[-1] > 0:
                    trend = ((prediction - monthly_spend[-1]) / monthly_spend[-1] * 100)
            except Exception as e:
                logger.warning(f"Prediction failed: {str(e)}")
                trend = 0.0

        return {
            "total_spent": total_spent,
            "total_budget": user.monthly_budget if user else 0.0,
            "monthly_income": income,
            "risk_score": risk_score,
            "category_breakdown": category_breakdown,
            "trend": trend
        }
    except Exception as e:
        logger.error(f"Dashboard error: {str(e)}")
        raise
