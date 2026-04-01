from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.auth import RegisterRequest, LoginRequest
from app.services.auth_service import (
    hash_password,
    verify_password,
    create_access_token
)
from app.services.audit_service import log_login, log_registration, log_error as log_audit_error

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register")
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    """Register a new user with email and password"""
    existing_user = db.query(User).filter(User.email == payload.email).first()
    if existing_user:
        log_audit_error(db, email=payload.email, method="POST", endpoint="/auth/register", 
                  status_code=400, error_msg="Email already registered", 
                  client_ip=request.client.host if request.client else None)
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        email=payload.email,
        hashed_password=hash_password(payload.password)
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    # Log registration
    log_registration(db, email=payload.email, 
                    client_ip=request.client.host if request.client else None,
                    user_agent=request.headers.get("user-agent"))

    return {"message": "User registered successfully"}


@router.post("/login")
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """Login with email and password"""
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        log_audit_error(db, email=payload.email, method="POST", endpoint="/auth/login", 
                  status_code=401, error_msg="Invalid credentials", 
                  client_ip=request.client.host if request.client else None)
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token({"sub": str(user.id)})
    
    # Log successful login
    log_login(db, user_id=user.id, email=user.email,
             client_ip=request.client.host if request.client else None,
             user_agent=request.headers.get("user-agent"))
    
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "monthly_income": user.monthly_income or 0,
            "monthly_budget": user.monthly_budget or 0,
            "preferred_currency": user.preferred_currency or "INR"
        }
    }