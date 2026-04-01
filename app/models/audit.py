from sqlalchemy import Column, Integer, String, DateTime, Text, Float
from datetime import datetime
from app.database import Base


class AuditLog(Base):
    """Audit log for tracking user access and API activity"""
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True, nullable=True)  # None if anonymous
    email = Column(String, index=True, nullable=True)
    
    # Request details
    method = Column(String, nullable=False)  # GET, POST, DELETE, etc.
    endpoint = Column(String, nullable=False)  # /dashboard, /expenses, etc.
    path = Column(String, nullable=False)  # Full path with query params
    
    # Status and response
    status_code = Column(Integer)
    
    # Client details
    client_ip = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)
    
    # Performance
    response_time_ms = Column(Float, nullable=True)
    
    # Event type
    event_type = Column(String, nullable=False)  # login, logout, api_call, error, etc.
    description = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    def __repr__(self):
        return f"<AuditLog {self.event_type} - {self.email} - {self.endpoint} - {self.created_at}>"
