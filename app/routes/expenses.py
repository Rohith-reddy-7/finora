from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, ConfigDict
from datetime import date
from typing import List, Optional
import logging

from app.database import get_db
from app.models.expense import Expense
from app.services.auth_service import get_current_user
from app.services.ai_advisor import categorize_transaction
from app.schemas.expenses_schema import ExpenseCreate, ExpenseRead

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/expenses", tags=["Expenses"])


class ExpenseCreate(BaseModel):
    amount: float
    category: str = "Uncategorized"
    description: Optional[str] = None
    date: Optional[date] = None
    type: str = "expense"
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "amount": 50.0,
                "category": "Food & Dining",
                "description": "Lunch",
                "type": "expense",
                "date": None
            }
        }
    )


# ➤ Add Expense / Income
@router.post("/")
def add_expense(
    expense: ExpenseCreate,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
):
    try:
        logger.info(f"📥 Received expense request: {expense.dict()}")
        logger.info(f"   User ID: {current_user}")
        
        # Validate amount
        if expense.amount <= 0:
            raise ValueError("Amount must be greater than 0")
        
        # Validate type
        if expense.type not in ["expense", "income"]:
            raise ValueError('Type must be "expense" or "income"')
        
        # Get category via AI if needed
        category = expense.category
        if not category or category == "Uncategorized":
            category = categorize_transaction(expense.description or "")
            logger.info(f"   AI categorized as: {category}")

        # Use provided date or today's date
        expense_date = expense.date if expense.date else date.today()
        
        expense_obj = Expense(
            user_id=current_user,
            amount=expense.amount,
            category=category,
            type=expense.type,
            description=expense.description,
            date=expense_date,
            source="manual"
        )

        db.add(expense_obj)
        db.commit()
        db.refresh(expense_obj)
        
        logger.info(f"✅ Expense created: ID={expense_obj.id}, Amount={expense_obj.amount}, Category={category}")

        return {
            "id": expense_obj.id,
            "message": "Transaction added",
            "category_used": category,
            "amount": expense_obj.amount,
            "description": expense_obj.description,
            "date": expense_obj.date.isoformat() if expense_obj.date else None
        }
    except ValueError as e:
        logger.error(f"❌ Validation error: {str(e)}")
        raise HTTPException(400, f"Validation error: {str(e)}")
    except Exception as e:
        logger.error(f"❌ Error adding expense: {str(e)}", exc_info=True)
        raise HTTPException(500, f"Failed to add expense: {str(e)}")


# ➤ Get All Transactions
@router.get("/", response_model=List[ExpenseRead])
def list_expenses(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
):
    logger.info(f"📥 Fetching expenses for user {current_user} (skip={skip}, limit={limit})")
    expenses = db.query(Expense).filter(
        Expense.user_id == current_user
    ).order_by(Expense.date.desc()).offset(skip).limit(limit).all()
    logger.info(f"✅ Found {len(expenses)} expenses")
    return expenses


# ➤ Delete transaction
@router.delete("/{expense_id}")
def delete_expense(
    expense_id: int,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
):
    expense = db.query(Expense).filter(
        Expense.id == expense_id,
        Expense.user_id == current_user
    ).first()

    if not expense:
        raise HTTPException(404, "Transaction not found")

    db.delete(expense)
    db.commit()

    return {"message": "Deleted successfully"}
