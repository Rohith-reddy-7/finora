from datetime import date, datetime, time
from typing import Optional
from pydantic import BaseModel, ConfigDict


class ExpenseCreate(BaseModel):
    amount: float
    category: str = "Uncategorized"
    description: Optional[str] = None
    type: str = "expense"
    date: Optional[date] = None
    transaction_time: Optional[time] = None
    transaction_id: Optional[str] = None
    utr: Optional[str] = None
    merchant: Optional[str] = None
    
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


class ExpenseRead(BaseModel):
    id: int
    amount: float
    category: str
    description: Optional[str] = None
    type: str
    date: date
    source: str = "manual"
    transaction_time: Optional[time] = None
    transaction_id: Optional[str] = None
    utr: Optional[str] = None
    merchant: Optional[str] = None
    ai_suggested_category: Optional[str] = None
    ai_confidence: float = 0.0
    user_confirmed: bool = False
    is_flagged: bool = False
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    model_config = ConfigDict(from_attributes=True)
