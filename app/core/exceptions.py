"""
Finora Core Exceptions Module
Centralized exception hierarchy for the application
"""

from typing import Any, Dict, Optional


class FinoraException(Exception):
    """Base exception for all Finora errors"""
    
    def __init__(
        self,
        message: str,
        error_code: str = "UNKNOWN_ERROR",
        status_code: int = 500,
        details: Optional[Dict[str, Any]] = None
    ):
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert exception to API response format"""
        return {
            "error": self.error_code,
            "message": self.message,
            "status_code": self.status_code,
            "details": self.details
        }


# AUTHENTICATION ERRORS
class AuthenticationError(FinoraException):
    """User authentication failed"""
    def __init__(self, message: str = "Authentication failed", details: Optional[Dict] = None):
        super().__init__(message, "AUTH_ERROR", 401, details)


class TokenExpiredError(AuthenticationError):
    """JWT token has expired"""
    def __init__(self):
        super().__init__("Token has expired", {"error_type": "token_expired"})


class InvalidCredentialsError(AuthenticationError):
    """Invalid email or password"""
    def __init__(self):
        super().__init__("Invalid email or password", {"error_type": "invalid_credentials"})


# AUTHORIZATION ERRORS
class AuthorizationError(FinoraException):
    """User lacks required permissions"""
    def __init__(self, message: str = "Insufficient permissions", details: Optional[Dict] = None):
        super().__init__(message, "AUTHZ_ERROR", 403, details)


class UserAccessDeniedError(AuthorizationError):
    """User cannot access this resource"""
    def __init__(self, resource_type: str = "resource"):
        super().__init__(
            f"You do not have access to this {resource_type}",
            details={"resource_type": resource_type}
        )


# ACCOUNT ERRORS
class AccountError(FinoraException):
    """Base account-related error"""
    def __init__(self, message: str, error_code: str = "ACCOUNT_ERROR", details: Optional[Dict] = None):
        super().__init__(message, error_code, 400, details)


class AccountNotFoundError(AccountError):
    """Account does not exist"""
    def __init__(self, account_id: int):
        super().__init__(
            f"Account {account_id} not found",
            "ACCOUNT_NOT_FOUND",
            {"account_id": account_id}
        )


class AccountLimitExceededError(AccountError):
    """User has exceeded maximum number of accounts"""
    def __init__(self, max_accounts: int):
        super().__init__(
            f"Cannot create more than {max_accounts} accounts",
            "ACCOUNT_LIMIT_EXCEEDED",
            {"max_accounts": max_accounts}
        )


class InvalidAccountTypeError(AccountError):
    """Invalid account type specified"""
    def __init__(self, account_type: str):
        super().__init__(
            f"Invalid account type: {account_type}",
            "INVALID_ACCOUNT_TYPE",
            {"account_type": account_type}
        )


# TRANSACTION ERRORS
class TransactionError(FinoraException):
    """Base transaction-related error"""
    def __init__(self, message: str, error_code: str = "TRANSACTION_ERROR", details: Optional[Dict] = None):
        super().__init__(message, error_code, 400, details)


class TransactionNotFoundError(TransactionError):
    """Transaction does not exist"""
    def __init__(self, transaction_id: int):
        super().__init__(
            f"Transaction {transaction_id} not found",
            "TRANSACTION_NOT_FOUND",
            {"transaction_id": transaction_id}
        )


class InvalidTransactionError(TransactionError):
    """Transaction data is invalid"""
    def __init__(self, message: str, invalid_fields: Optional[Dict] = None):
        super().__init__(
            message,
            "INVALID_TRANSACTION",
            {"invalid_fields": invalid_fields or {}}
        )


# VALIDATION ERRORS
class ValidationError(FinoraException):
    """Data validation failed"""
    def __init__(self, message: str, invalid_fields: Optional[Dict[str, str]] = None):
        super().__init__(
            message,
            "VALIDATION_ERROR",
            422,
            {"invalid_fields": invalid_fields or {}}
        )


class DuplicateResourceError(FinoraException):
    """Resource already exists"""
    def __init__(self, resource_type: str, identifier: str):
        super().__init__(
            f"{resource_type} '{identifier}' already exists",
            "DUPLICATE_RESOURCE",
            409,
            {"resource_type": resource_type, "identifier": identifier}
        )


# BUSINESS LOGIC ERRORS
class BusinessLogicError(FinoraException):
    """Business rule violation"""
    def __init__(self, message: str, error_code: str = "BUSINESS_ERROR", details: Optional[Dict] = None):
        super().__init__(message, error_code, 400, details)


class BudgetExceededError(BusinessLogicError):
    """Spending has exceeded budget"""
    def __init__(self, amount_over: float, budget_amount: float):
        super().__init__(
            f"Spending exceeds budget by ₹{amount_over:,.2f}",
            "BUDGET_EXCEEDED",
            {"amount_over": amount_over, "budget_amount": budget_amount}
        )


class InsufficientBalanceError(BusinessLogicError):
    """Insufficient account balance"""
    def __init__(self, current_balance: float, required_amount: float):
        super().__init__(
            f"Insufficient balance. Current: ₹{current_balance:,.2f}, Required: ₹{required_amount:,.2f}",
            "INSUFFICIENT_BALANCE",
            {"current_balance": current_balance, "required_amount": required_amount}
        )


# AI/CATEGORIZATION ERRORS
class AIError(FinoraException):
    """AI/ML processing error"""
    def __init__(self, message: str, error_code: str = "AI_ERROR", details: Optional[Dict] = None):
        super().__init__(message, error_code, 500, details)


class CategorizationFailedError(AIError):
    """Transaction categorization failed"""
    def __init__(self, description: str, reason: str):
        super().__init__(
            f"Failed to categorize transaction: {reason}",
            "CATEGORIZATION_FAILED",
            {"description": description, "reason": reason}
        )


# DATABASE ERRORS
class DatabaseError(FinoraException):
    """Database operation failed"""
    def __init__(self, message: str, error_code: str = "DB_ERROR", details: Optional[Dict] = None):
        super().__init__(message, error_code, 500, details)


class DatabaseIntegrityError(DatabaseError):
    """Database integrity constraint violation"""
    def __init__(self, constraint: str):
        super().__init__(
            f"Database integrity constraint violated: {constraint}",
            "DB_INTEGRITY_ERROR",
            {"constraint": constraint}
        )


# EXTERNAL SERVICE ERRORS
class ExternalServiceError(FinoraException):
    """External API/service call failed"""
    def __init__(self, service_name: str, message: str, details: Optional[Dict] = None):
        super().__init__(
            f"{service_name} error: {message}",
            "EXTERNAL_SERVICE_ERROR",
            503,
            details or {"service": service_name}
        )


# RESOURCE ERRORS
class ResourceNotFoundError(FinoraException):
    """Generic resource not found"""
    def __init__(self, resource_type: str, resource_id: Any):
        super().__init__(
            f"{resource_type} with id {resource_id} not found",
            f"{resource_type.upper()}_NOT_FOUND",
            404,
            {"resource_type": resource_type, "resource_id": str(resource_id)}
        )
