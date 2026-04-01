from pydantic import BaseModel, EmailStr, field_validator
import re

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str

    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        """
        Validate password to accept:
        - Letters (a-z, A-Z)
        - Numbers (0-9)
        - Special characters (!@#$%^&*-_+=)
        - Minimum 6 characters
        """
        if not v or len(v) < 6:
            raise ValueError('Password must be at least 6 characters long')
        
        # Allow alphanumeric and special characters
        if not re.match(r'^[a-zA-Z0-9!@#$%^&*\-_+=]{6,}$', v):
            raise ValueError('Password can contain letters, numbers, and special characters (!@#$%^&*-_+=)')
        
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
