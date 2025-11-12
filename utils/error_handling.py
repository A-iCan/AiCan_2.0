#!/usr/bin/env python3
"""
Secure Error Handling for Vietnamese Karaoke System
Proper exception handling with logging and user-safe error messages
"""

import logging
import traceback
from typing import Dict, Any, Optional, Type
from enum import Enum
import asyncio
from functools import wraps

class ErrorCode(Enum):
    """Standardized error codes"""
    VALIDATION_ERROR = "VALIDATION_ERROR"
    AUTHENTICATION_ERROR = "AUTHENTICATION_ERROR"
    AUTHORIZATION_ERROR = "AUTHORIZATION_ERROR"
    NOT_FOUND = "NOT_FOUND"
    RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"
    PROCESSING_ERROR = "PROCESSING_ERROR"
    EXTERNAL_SERVICE_ERROR = "EXTERNAL_SERVICE_ERROR"
    INTERNAL_SERVER_ERROR = "INTERNAL_SERVER_ERROR"
    FILE_UPLOAD_ERROR = "FILE_UPLOAD_ERROR"
    YOUTUBE_PROCESSING_ERROR = "YOUTUBE_PROCESSING_ERROR"
    AUDIO_PROCESSING_ERROR = "AUDIO_PROCESSING_ERROR"

class KaraokeException(Exception):
    """Base exception for karaoke system"""
    
    def __init__(self, 
                 message: str, 
                 error_code: ErrorCode, 
                 details: Optional[Dict[str, Any]] = None,
                 user_message: Optional[str] = None):
        super().__init__(message)
        self.error_code = error_code
        self.details = details or {}
        self.user_message = user_message or self._get_user_friendly_message()
    
    def _get_user_friendly_message(self) -> str:
        """Get user-friendly error message"""
        user_messages = {
            ErrorCode.VALIDATION_ERROR: "Invalid input provided. Please check your data and try again.",
            ErrorCode.AUTHENTICATION_ERROR: "Authentication required. Please log in.",
            ErrorCode.AUTHORIZATION_ERROR: "You don't have permission to perform this action.",
            ErrorCode.NOT_FOUND: "The requested resource was not found.",
            ErrorCode.RATE_LIMIT_EXCEEDED: "Too many requests. Please wait and try again later.",
            ErrorCode.PROCESSING_ERROR: "Processing failed. Please try again later.",
            ErrorCode.EXTERNAL_SERVICE_ERROR: "External service is temporarily unavailable.",
            ErrorCode.INTERNAL_SERVER_ERROR: "Internal server error. Please try again later.",
            ErrorCode.FILE_UPLOAD_ERROR: "File upload failed. Please check your file and try again.",
            ErrorCode.YOUTUBE_PROCESSING_ERROR: "YouTube video processing failed. Please check the URL.",
            ErrorCode.AUDIO_PROCESSING_ERROR: "Audio processing failed. Please try a different file."
        }
        return user_messages.get(self.error_code, "An unexpected error occurred.")

class ValidationError(KaraokeException):
    """Validation error"""
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, ErrorCode.VALIDATION_ERROR, details)

class ProcessingError(KaraokeException):
    """Processing error"""
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, ErrorCode.PROCESSING_ERROR, details)

class YouTubeProcessingError(KaraokeException):
    """YouTube processing error"""
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, ErrorCode.YOUTUBE_PROCESSING_ERROR, details)

class AudioProcessingError(KaraokeException):
    """Audio processing error"""
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, ErrorCode.AUDIO_PROCESSING_ERROR, details)

class FileUploadError(KaraokeException):
    """File upload error"""
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, ErrorCode.FILE_UPLOAD_ERROR, details)

class ExternalServiceError(KaraokeException):
    """External service error"""
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, ErrorCode.EXTERNAL_SERVICE_ERROR, details)

# Secure error logger
class SecureErrorLogger:
    """Secure error logging that sanitizes sensitive information"""
    
    def __init__(self, logger_name: str = "vietnamese_karaoke"):
        self.logger = logging.getLogger(logger_name)
        
        # Sensitive patterns to redact
        self.sensitive_patterns = [
            r'password["\']?\s*[:=]\s*["\']?([^"\'&\s]+)',
            r'token["\']?\s*[:=]\s*["\']?([^"\'&\s]+)',
            r'key["\']?\s*[:=]\s*["\']?([^"\'&\s]+)',
            r'secret["\']?\s*[:=]\s*["\']?([^"\'&\s]+)',
        ]
    
    def _sanitize_message(self, message: str) -> str:
        """Remove sensitive information from log messages"""
        import re
        sanitized = message
        
        for pattern in self.sensitive_patterns:
            sanitized = re.sub(pattern, r'\1[REDACTED]', sanitized, flags=re.IGNORECASE)
        
        return sanitized
    
    def log_error(self, error: Exception, context: Optional[Dict[str, Any]] = None):
        """Log error with context and sanitization"""
        context = context or {}
        
        # Sanitize context
        sanitized_context = {k: v for k, v in context.items() 
                           if k not in ['password', 'token', 'secret', 'key']}
        
        if isinstance(error, KaraokeException):
            self.logger.error(
                f"KaraokeException: {error.error_code.value} - {self._sanitize_message(str(error))}",
                extra={
                    'error_code': error.error_code.value,
                    'details': error.details,
                    'context': sanitized_context
                }
            )
        else:
            self.logger.error(
                f"Unexpected error: {type(error).__name__} - {self._sanitize_message(str(error))}",
                extra={
                    'error_type': type(error).__name__,
                    'context': sanitized_context,
                    'traceback': traceback.format_exc()
                }
            )

# Global error logger instance
error_logger = SecureErrorLogger()

def safe_async_operation(operation_name: str = "operation"):
    """Decorator for safe async operations with proper error handling"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            
            except KaraokeException:
                # Re-raise known exceptions
                raise
            
            except asyncio.TimeoutError:
                error_logger.log_error(
                    ProcessingError(f"{operation_name} timed out"),
                    {'operation': operation_name, 'function': func.__name__}
                )
                raise ProcessingError(f"{operation_name} timed out")
            
            except asyncio.CancelledError:
                error_logger.logger.info(f"{operation_name} was cancelled")
                raise
            
            except ConnectionError as e:
                error_logger.log_error(e, {'operation': operation_name})
                raise ExternalServiceError(f"Connection failed during {operation_name}")
            
            except FileNotFoundError as e:
                error_logger.log_error(e, {'operation': operation_name})
                raise ValidationError(f"Required file not found during {operation_name}")
            
            except PermissionError as e:
                error_logger.log_error(e, {'operation': operation_name})
                raise ProcessingError(f"Permission denied during {operation_name}")
            
            except Exception as e:
                error_logger.log_error(e, {'operation': operation_name})
                raise ProcessingError(f"Unexpected error during {operation_name}")
        
        return wrapper
    return decorator

def safe_sync_operation(operation_name: str = "operation"):
    """Decorator for safe sync operations with proper error handling"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            
            except KaraokeException:
                # Re-raise known exceptions
                raise
            
            except ConnectionError as e:
                error_logger.log_error(e, {'operation': operation_name})
                raise ExternalServiceError(f"Connection failed during {operation_name}")
            
            except FileNotFoundError as e:
                error_logger.log_error(e, {'operation': operation_name})
                raise ValidationError(f"Required file not found during {operation_name}")
            
            except PermissionError as e:
                error_logger.log_error(e, {'operation': operation_name})
                raise ProcessingError(f"Permission denied during {operation_name}")
            
            except Exception as e:
                error_logger.log_error(e, {'operation': operation_name})
                raise ProcessingError(f"Unexpected error during {operation_name}")
        
        return wrapper
    return decorator

class ResourceManager:
    """Context manager for safe resource handling"""
    
    def __init__(self, resource_name: str):
        self.resource_name = resource_name
        self.resources = []
    
    def add_resource(self, resource, cleanup_func=None):
        """Add a resource to be cleaned up"""
        self.resources.append((resource, cleanup_func))
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Clean up all resources"""
        for resource, cleanup_func in reversed(self.resources):
            try:
                if cleanup_func:
                    if asyncio.iscoroutinefunction(cleanup_func):
                        await cleanup_func(resource)
                    else:
                        cleanup_func(resource)
                elif hasattr(resource, 'close'):
                    if asyncio.iscoroutinefunction(resource.close):
                        await resource.close()
                    else:
                        resource.close()
            except Exception as e:
                error_logger.log_error(e, {
                    'resource_name': self.resource_name,
                    'cleanup_error': True
                })

def format_error_response(error: Exception) -> Dict[str, Any]:
    """Format error for API response"""
    if isinstance(error, KaraokeException):
        return {
            'success': False,
            'error_code': error.error_code.value,
            'message': error.user_message,
            'details': error.details if error.details else None
        }
    else:
        # Don't expose internal error details to users
        return {
            'success': False,
            'error_code': ErrorCode.INTERNAL_SERVER_ERROR.value,
            'message': "An internal server error occurred. Please try again later."
        }

# Circuit breaker for external services
class CircuitBreaker:
    """Circuit breaker pattern for external service calls"""
    
    def __init__(self, failure_threshold: int = 5, recovery_timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = 'CLOSED'  # CLOSED, OPEN, HALF_OPEN
    
    async def call(self, func, *args, **kwargs):
        """Call function with circuit breaker protection"""
        if self.state == 'OPEN':
            if self._should_attempt_reset():
                self.state = 'HALF_OPEN'
            else:
                raise ExternalServiceError("Service temporarily unavailable (circuit breaker open)")
        
        try:
            result = await func(*args, **kwargs) if asyncio.iscoroutinefunction(func) else func(*args, **kwargs)
            self._on_success()
            return result
        
        except Exception as e:
            self._on_failure()
            raise
    
    def _should_attempt_reset(self) -> bool:
        """Check if we should attempt to reset the circuit breaker"""
        import time
        return (self.last_failure_time and 
                time.time() - self.last_failure_time >= self.recovery_timeout)
    
    def _on_success(self):
        """Handle successful call"""
        self.failure_count = 0
        self.state = 'CLOSED'
    
    def _on_failure(self):
        """Handle failed call"""
        import time
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = 'OPEN'