"""Audit logging service for tracking user access and API activity"""
import logging
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.audit import AuditLog

logger = logging.getLogger(__name__)


def log_access(
    db: Session,
    user_id: int = None,
    email: str = None,
    method: str = None,
    endpoint: str = None,
    path: str = None,
    status_code: int = None,
    client_ip: str = None,
    user_agent: str = None,
    response_time_ms: float = None,
    event_type: str = "api_call",
    description: str = None
) -> AuditLog:
    """Log user access to the application"""
    try:
        audit = AuditLog(
            user_id=user_id,
            email=email,
            method=method,
            endpoint=endpoint,
            path=path,
            status_code=status_code,
            client_ip=client_ip,
            user_agent=user_agent,
            response_time_ms=response_time_ms,
            event_type=event_type,
            description=description
        )
        db.add(audit)
        db.commit()
        db.refresh(audit)
        return audit
    except Exception as e:
        logger.error(f"Failed to log access: {str(e)}")
        return None


def log_login(db: Session, user_id: int, email: str, client_ip: str = None, user_agent: str = None):
    """Log user login"""
    return log_access(
        db=db,
        user_id=user_id,
        email=email,
        method="POST",
        endpoint="/auth/login",
        path="/auth/login",
        status_code=200,
        client_ip=client_ip,
        user_agent=user_agent,
        event_type="login",
        description=f"User logged in from {client_ip}"
    )


def log_logout(db: Session, user_id: int, email: str, client_ip: str = None):
    """Log user logout"""
    return log_access(
        db=db,
        user_id=user_id,
        email=email,
        method="POST",
        endpoint="/auth/logout",
        path="/auth/logout",
        status_code=200,
        client_ip=client_ip,
        event_type="logout",
        description=f"User logged out from {client_ip}"
    )


def log_registration(db: Session, email: str, client_ip: str = None, user_agent: str = None):
    """Log user registration"""
    return log_access(
        db=db,
        email=email,
        method="POST",
        endpoint="/auth/register",
        path="/auth/register",
        status_code=201,
        client_ip=client_ip,
        user_agent=user_agent,
        event_type="registration",
        description=f"New user registered from {client_ip}"
    )


def log_error(db: Session, user_id: int = None, email: str = None, method: str = None, 
              endpoint: str = None, status_code: int = None, error_msg: str = None, 
              client_ip: str = None):
    """Log error events"""
    return log_access(
        db=db,
        user_id=user_id,
        email=email,
        method=method,
        endpoint=endpoint,
        status_code=status_code,
        client_ip=client_ip,
        event_type="error",
        description=error_msg
    )


def get_user_access_logs(db: Session, user_id: int, limit: int = 50) -> list:
    """Get access logs for a specific user"""
    return db.query(AuditLog).filter(
        AuditLog.user_id == user_id
    ).order_by(AuditLog.created_at.desc()).limit(limit).all()


def get_all_access_logs(db: Session, limit: int = 100) -> list:
    """Get all access logs (admin only)"""
    return db.query(AuditLog).order_by(
        AuditLog.created_at.desc()
    ).limit(limit).all()


def get_login_logs(db: Session, user_id: int = None, limit: int = 50) -> list:
    """Get login events"""
    query = db.query(AuditLog).filter(AuditLog.event_type == "login")
    if user_id:
        query = query.filter(AuditLog.user_id == user_id)
    return query.order_by(AuditLog.created_at.desc()).limit(limit).all()
