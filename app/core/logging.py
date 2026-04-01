"""
Finora Structured Logging Module
Provides production-grade logging with context tracking
"""

import logging
import json
import time
from typing import Any, Dict, Optional
from contextvars import ContextVar
from datetime import datetime

# Context variables for request tracking
request_id: ContextVar[Optional[str]] = ContextVar('request_id', default=None)
user_id: ContextVar[Optional[int]] = ContextVar('user_id', default=None)
account_id: ContextVar[Optional[int]] = ContextVar('account_id', default=None)


class ContextFilter(logging.Filter):
    """Add context information to log records"""
    
    def filter(self, record):
        record.request_id = request_id.get() or "N/A"
        record.user_id = user_id.get() or "N/A"
        record.account_id = account_id.get() or "N/A"
        return True


class StructuredFormatter(logging.Formatter):
    """Format logs as structured JSON for easy parsing"""
    
    def format(self, record):
        log_obj = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": record.request_id,
            "user_id": record.user_id,
            "account_id": record.account_id,
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        
        # Add exception info if present
        if record.exc_info:
            log_obj["exception"] = self.formatException(record.exc_info)
        
        # Add custom fields
        if hasattr(record, 'extra_fields'):
            log_obj.update(record.extra_fields)
        
        return json.dumps(log_obj)


def get_logger(name: str) -> logging.Logger:
    """
    Get a structured logger instance
    
    Args:
        name: Logger name (typically __name__)
    
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(StructuredFormatter())
        handler.addFilter(ContextFilter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    
    return logger


class Logger:
    """High-level logger wrapper with context management"""
    
    def __init__(self, name: str):
        self.logger = get_logger(name)
    
    def _log(self, level: int, message: str, extra_fields: Optional[Dict[str, Any]] = None):
        """Internal logging method"""
        record = self.logger.makeRecord(
            self.logger.name,
            level,
            "(unknown file)",
            0,
            message,
            (),
            None
        )
        if extra_fields:
            record.extra_fields = extra_fields
        self.logger.handle(record)
    
    def info(self, message: str, **kwargs):
        """Log info message"""
        self._log(logging.INFO, message, kwargs or None)
    
    def error(self, message: str, **kwargs):
        """Log error message"""
        self._log(logging.ERROR, message, kwargs or None)
    
    def warning(self, message: str, **kwargs):
        """Log warning message"""
        self._log(logging.WARNING, message, kwargs or None)
    
    def debug(self, message: str, **kwargs):
        """Log debug message"""
        self._log(logging.DEBUG, message, kwargs or None)
    
    def critical(self, message: str, **kwargs):
        """Log critical message"""
        self._log(logging.CRITICAL, message, kwargs or None)


# Performance monitoring
class PerformanceTimer:
    """Context manager for performance logging"""
    
    def __init__(self, logger: Logger, operation: str):
        self.logger = logger
        self.operation = operation
        self.start_time = None
    
    def __enter__(self):
        self.start_time = time.time()
        self.logger.debug(f"Starting: {self.operation}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        duration = time.time() - self.start_time
        
        if exc_type:
            self.logger.error(
                f"Failed: {self.operation}",
                duration_ms=round(duration * 1000),
                error=str(exc_val)
            )
        else:
            self.logger.info(
                f"Completed: {self.operation}",
                duration_ms=round(duration * 1000)
            )
        
        return False
