from sqlalchemy import Column, Integer, Float, String, Date, Text, DateTime, Boolean, Time
from app.database import Base
from datetime import date, datetime, time


class Expense(Base):
    __tablename__ = "expenses"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True, nullable=False)
    
    amount = Column(Float, nullable=False)
    category = Column(String, default="Uncategorized")
    type = Column(String, default="expense")
    description = Column(Text, nullable=True)
    source = Column(String, default="manual")
    date = Column(Date, default=date.today, nullable=False)
    
    # Transaction details from bank statements
    transaction_time = Column(Time, nullable=True)
    transaction_id = Column(String, nullable=True, index=True)
    utr = Column(String, nullable=True, index=True)
    merchant = Column(String, nullable=True)
    
    # AI feedback tracking
    ai_suggested_category = Column(String, nullable=True)
    ai_confidence = Column(Float, default=0.0)
    user_confirmed = Column(Boolean, default=False)
    is_flagged = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
