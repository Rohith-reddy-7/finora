from pydantic import BaseModel, Field
from datetime import date

class ExpenseCreate(BaseModel):
    title: str
    amount: float = Field(..., gt=0)
    category: str
    expense_date: date = date.today()

class ExpenseResponse(BaseModel):
    id: int
    title: str
    amount: float
    category: str
    date: date

    class Config:
        from_attributes = True
