from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.auth_service import get_current_user
from app.services.audit_service import get_user_access_logs, get_login_logs
from app.models.audit import AuditLog

router = APIRouter(prefix="/admin", tags=["Admin & Audit"])


@router.get("/audit/my-activity")
def get_my_activity(
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user)
):
    """Get current user's activity logs"""
    logs = get_user_access_logs(db, user_id=current_user, limit=limit)
    return {
        "user_id": current_user,
        "total_logs": len(logs),
        "logs": [
            {
                "id": log.id,
                "event_type": log.event_type,
                "method": log.method,
                "endpoint": log.endpoint,
                "status_code": log.status_code,
                "client_ip": log.client_ip,
                "response_time_ms": log.response_time_ms,
                "created_at": log.created_at.isoformat() if log.created_at else None,
                "description": log.description
            }
            for log in logs
        ]
    }


@router.get("/audit/my-logins")
def get_my_logins(
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user)
):
    """Get current user's login history"""
    logs = db.query(AuditLog).filter(
        AuditLog.user_id == current_user,
        AuditLog.event_type == "login"
    ).order_by(AuditLog.created_at.desc()).limit(limit).all()
    
    return {
        "user_id": current_user,
        "total_logins": len(logs),
        "logins": [
            {
                "id": log.id,
                "client_ip": log.client_ip,
                "user_agent": log.user_agent,
                "created_at": log.created_at.isoformat() if log.created_at else None
            }
            for log in logs
        ]
    }
