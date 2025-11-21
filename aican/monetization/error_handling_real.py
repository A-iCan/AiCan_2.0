#!/usr/bin/env python3
"""
Real error handling - replaces demo mode with fail-fast execution.
Ensures failures are visible and actionable, not masked.
"""

import logging
import traceback
from typing import Optional, Callable, Dict, Any
from functools import wraps
from enum import Enum


class ErrorSeverity(Enum):
    """Error severity levels."""
    CRITICAL = "critical"  # System cannot continue
    HIGH = "high"           # Feature broken
    MEDIUM = "medium"       # Partial functionality
    LOW = "low"             # Non-critical issue


class MergeProofError(Exception):
    """Base exception for MergeProof errors."""
    
    def __init__(
        self, 
        message: str,
        severity: ErrorSeverity = ErrorSeverity.HIGH,
        error_code: Optional[str] = None,
        details: Optional[Dict] = None
    ):
        self.message = message
        self.severity = severity
        self.error_code = error_code or f"MP-{severity.name[0]}"
        self.details = details or {}
        super().__init__(self.message)
    
    def to_dict(self) -> Dict:
        """Convert error to dictionary."""
        return {
            "error": self.__class__.__name__,
            "message": self.message,
            "severity": self.severity.value,
            "code": self.error_code,
            "details": self.details
        }


class EvaluationError(MergeProofError):
    """Raised when evaluation fails."""
    pass


class ApiDeploymentError(MergeProofError):
    """Raised when API deployment fails."""
    pass


class ConfigurationError(MergeProofError):
    """Raised when configuration is invalid."""
    pass


class OfferGenerationError(MergeProofError):
    """Raised when offer generation fails."""
    pass


class ErrorHandler:
    """Centralized error handling and recovery."""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        self.logger = logger or self._setup_logger()
        self.error_log = []
    
    def _setup_logger(self) -> logging.Logger:
        """Setup structured logging."""
        logger = logging.getLogger("mergeproof")
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        return logger
    
    def log_error(self, error: MergeProofError) -> None:
        """Log error with context."""
        self.error_log.append(error.to_dict())
        
        level_map = {
            ErrorSeverity.CRITICAL: logging.CRITICAL,
            ErrorSeverity.HIGH: logging.ERROR,
            ErrorSeverity.MEDIUM: logging.WARNING,
            ErrorSeverity.LOW: logging.INFO
        }
        
        self.logger.log(
            level_map[error.severity],
            f"[{error.error_code}] {error.message}",
            extra={"details": error.details}
        )
    
    def handle_error(self, error: MergeProofError) -> Dict:
        """Handle error and determine recovery action."""
        self.log_error(error)
        
        recovery_action = self._determine_recovery(error)
        
        return {
            "error_code": error.error_code,
            "message": error.message,
            "severity": error.severity.value,
            "recovery_action": recovery_action,
            "retry_allowed": error.severity != ErrorSeverity.CRITICAL
        }
    
    def _determine_recovery(self, error: MergeProofError) -> str:
        """Determine recovery action based on error type."""
        
        recovery_map = {
            EvaluationError: "Review input data and retry evaluation",
            ApiDeploymentError: "Check API credentials and network connectivity",
            ConfigurationError: "Verify configuration settings and environment variables",
            OfferGenerationError: "Check evaluation results and retry offer generation"
        }
        
        for error_type, action in recovery_map.items():
            if isinstance(error, error_type):
                return action
        
        return "Manual investigation required"
    
    def fail_fast_decorator(self, func: Callable) -> Callable:
        """Decorator that ensures failures are caught and exposed."""
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except MergeProofError as e:
                # Log and re-raise custom errors
                self.log_error(e)
                raise
            except Exception as e:
                # Wrap unexpected errors
                error = MergeProofError(
                    message=f"Unexpected error in {func.__name__}: {str(e)}",
                    severity=ErrorSeverity.HIGH,
                    error_code=f"MP-UNEXPECTED-{func.__name__.upper()}"
                )
                self.log_error(error)
                raise error from e
        
        return wrapper
    
    def get_error_report(self) -> Dict:
        """Get comprehensive error report."""
        
        critical_count = sum(
            1 for e in self.error_log 
            if e.get("severity") == "critical"
        )
        high_count = sum(
            1 for e in self.error_log 
            if e.get("severity") == "high"
        )
        
        return {
            "total_errors": len(self.error_log),
            "critical": critical_count,
            "high": high_count,
            "errors": self.error_log,
            "health_status": "healthy" if critical_count == 0 else "degraded"
        }


# Module-level error handler
_error_handler = ErrorHandler()


def fail_fast(func):
    """Convenience decorator for fail-fast behavior."""
    return _error_handler.fail_fast_decorator(func)


def get_error_handler() -> ErrorHandler:
    """Get global error handler instance."""
    return _error_handler


if __name__ == "__main__":
    # Test error handling
    handler = ErrorHandler()
    
    # Test 1: Log evaluation error
    error1 = EvaluationError(
        "Failed to parse Lighthouse data",
        severity=ErrorSeverity.HIGH,
        details={"field": "lh_scores", "issue": "missing performance metric"}
    )
    handler.log_error(error1)
    
    # Test 2: Log configuration error
    error2 = ConfigurationError(
        "Missing API credentials",
        severity=ErrorSeverity.CRITICAL,
        details={"env_var": "STRIPE_API_KEY"}
    )
    handler.log_error(error2)
    
    # Test 3: Get report
    report = handler.get_error_report()
    
    import json
    print("ERROR HANDLER REPORT:")
    print(json.dumps(report, indent=2))
