from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean
from datetime import datetime
from app.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    
    # OAuth
    google_id = Column(String, nullable=True, unique=True, index=True)
    
    # Financial Profile
    monthly_income = Column(Float, nullable=True, default=0)
    monthly_budget = Column(Float, nullable=True, default=0)
    preferred_currency = Column(String, nullable=True, default="INR")
    
    # User Settings
    enable_ai_categorization = Column(Boolean, nullable=False, default=True)
    enable_notifications = Column(Boolean, nullable=False, default=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

