#!/usr/bin/env python3
"""
Secure Logging and Monitoring for Vietnamese Karaoke System
Comprehensive logging with security and privacy considerations
"""

import hashlib
import json
import logging
import logging.handlers
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


class SecureFormatter(logging.Formatter):
    """Secure log formatter that sanitizes sensitive information"""

    def __init__(self):
        super().__init__(
            fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s - [%(pathname)s:%(lineno)d]",
            datefmt="%Y-%m-%d %H:%M:%S UTC",
        )

        # Patterns for sensitive data to redact
        self.sensitive_patterns = [
            (
                re.compile(
                    r'(password["\']?\s*[:=]\s*["\']?)([^"\'&\s]+)', re.IGNORECASE
                ),
                r"\1[REDACTED]",
            ),
            (
                re.compile(r'(token["\']?\s*[:=]\s*["\']?)([^"\'&\s]+)', re.IGNORECASE),
                r"\1[REDACTED]",
            ),
            (
                re.compile(r'(key["\']?\s*[:=]\s*["\']?)([^"\'&\s]+)', re.IGNORECASE),
                r"\1[REDACTED]",
            ),
            (
                re.compile(
                    r'(secret["\']?\s*[:=]\s*["\']?)([^"\'&\s]+)', re.IGNORECASE
                ),
                r"\1[REDACTED]",
            ),
            (
                re.compile(
                    r'(authorization["\']?\s*[:=]\s*["\']?bearer\s+)([^"\'&\s]+)',
                    re.IGNORECASE,
                ),
                r"\1[REDACTED]",
            ),
            (
                re.compile(r"(\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b)"),
                "[CREDIT_CARD_REDACTED]",
            ),  # Credit cards
            (re.compile(r"(\b\d{3}-\d{2}-\d{4}\b)"), "[SSN_REDACTED]"),  # SSN
        ]

    def format(self, record):
        # Format the record normally first
        formatted = super().format(record)

        # Apply sanitization
        for pattern, replacement in self.sensitive_patterns:
            formatted = pattern.sub(replacement, formatted)

        return formatted

    def formatTime(self, record, datefmt=None):
        """Format time in UTC"""
        dt = datetime.fromtimestamp(record.created, tz=timezone.utc)
        return dt.strftime(self.datefmt)


class AuditLogger:
    """Audit logger for security events"""

    def __init__(self, log_file: str = "security_audit.log"):
        self.logger = logging.getLogger("security_audit")
        self.logger.setLevel(logging.INFO)

        # Create secure log directory
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True, mode=0o750)

        # Setup file handler with rotation
        handler = logging.handlers.RotatingFileHandler(
            log_dir / log_file, maxBytes=10 * 1024 * 1024, backupCount=5  # 10MB
        )
        handler.setFormatter(SecureFormatter())

        # Console handler for development
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(SecureFormatter())
        console_handler.setLevel(logging.WARNING)

        self.logger.addHandler(handler)
        self.logger.addHandler(console_handler)

    def log_security_event(
        self,
        event_type: str,
        description: str,
        user_info: Optional[Dict[str, Any]] = None,
        request_info: Optional[Dict[str, Any]] = None,
        severity: str = "INFO",
    ):
        """Log security events"""
        event_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": event_type,
            "description": description,
            "severity": severity,
            "user_info": self._sanitize_user_info(user_info),
            "request_info": self._sanitize_request_info(request_info),
        }

        self.logger.info(f"SECURITY_EVENT: {json.dumps(event_data)}")

    def log_access_attempt(
        self, endpoint: str, method: str, client_ip: str, user_agent: str, success: bool
    ):
        """Log access attempts"""
        self.log_security_event(
            "ACCESS_ATTEMPT",
            f"{method} {endpoint} - {'SUCCESS' if success else 'FAILED'}",
            request_info={
                "endpoint": endpoint,
                "method": method,
                "client_ip": self._hash_ip(client_ip),
                "user_agent": user_agent[:100],  # Truncate user agent
                "success": success,
            },
        )

    def log_validation_error(self, error_type: str, details: Dict[str, Any]):
        """Log validation errors"""
        self.log_security_event(
            "VALIDATION_ERROR",
            f"Input validation failed: {error_type}",
            request_info=self._sanitize_request_info(details),
            severity="WARNING",
        )

    def log_rate_limit_exceeded(self, client_ip: str, endpoint: str):
        """Log rate limiting events"""
        self.log_security_event(
            "RATE_LIMIT_EXCEEDED",
            f"Rate limit exceeded for endpoint {endpoint}",
            request_info={
                "client_ip_hash": self._hash_ip(client_ip),
                "endpoint": endpoint,
            },
            severity="WARNING",
        )

    def _sanitize_user_info(
        self, user_info: Optional[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        """Sanitize user information for logging"""
        if not user_info:
            return None

        sanitized = {}
        for key, value in user_info.items():
            if key.lower() in ["password", "token", "secret", "key"]:
                sanitized[key] = "[REDACTED]"
            else:
                sanitized[key] = str(value)[:100] if isinstance(value, str) else value

        return sanitized

    def _sanitize_request_info(
        self, request_info: Optional[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        """Sanitize request information for logging"""
        if not request_info:
            return None

        sanitized = {}
        for key, value in request_info.items():
            if key.lower() in ["password", "token", "secret", "key", "authorization"]:
                sanitized[key] = "[REDACTED]"
            elif isinstance(value, str) and len(value) > 1000:
                sanitized[key] = value[:1000] + "...[TRUNCATED]"
            else:
                sanitized[key] = value

        return sanitized

    def _hash_ip(self, ip: str) -> str:
        """Hash IP address for privacy"""
        return hashlib.sha256(ip.encode()).hexdigest()[:16]


class PerformanceLogger:
    """Performance monitoring and logging"""

    def __init__(self):
        self.logger = logging.getLogger("performance")
        self.logger.setLevel(logging.INFO)

        # Create performance log directory
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True, mode=0o750)

        # Setup file handler
        handler = logging.handlers.RotatingFileHandler(
            log_dir / "performance.log",
            maxBytes=50 * 1024 * 1024,  # 50MB
            backupCount=3,
        )
        handler.setFormatter(SecureFormatter())
        self.logger.addHandler(handler)

        # Metrics storage
        self.metrics = {}

    def log_request_time(self, endpoint: str, method: str, duration_ms: float):
        """Log request processing time"""
        self.logger.info(f"REQUEST_TIME: {method} {endpoint} - {duration_ms:.2f}ms")

        # Store metrics
        key = f"{method}_{endpoint}"
        if key not in self.metrics:
            self.metrics[key] = []

        self.metrics[key].append(duration_ms)

        # Keep only last 1000 measurements
        if len(self.metrics[key]) > 1000:
            self.metrics[key] = self.metrics[key][-1000:]

    def log_processing_metrics(self, operation: str, metrics: Dict[str, Any]):
        """Log processing metrics"""
        sanitized_metrics = {
            k: v
            for k, v in metrics.items()
            if not k.lower().endswith(("password", "token", "secret", "key"))
        }

        self.logger.info(
            f"PROCESSING_METRICS: {operation} - {json.dumps(sanitized_metrics)}"
        )

    def get_performance_summary(self) -> Dict[str, Any]:
        """Get performance summary statistics"""
        summary = {}

        for endpoint, times in self.metrics.items():
            if times:
                summary[endpoint] = {
                    "count": len(times),
                    "avg_ms": sum(times) / len(times),
                    "min_ms": min(times),
                    "max_ms": max(times),
                    "p95_ms": (
                        sorted(times)[int(len(times) * 0.95)]
                        if len(times) >= 20
                        else max(times)
                    ),
                }

        return summary


class ComplianceLogger:
    """Compliance and regulatory logging"""

    def __init__(self):
        self.logger = logging.getLogger("compliance")
        self.logger.setLevel(logging.INFO)

        # Create compliance log directory
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True, mode=0o750)

        # Setup file handler with strict retention
        handler = logging.handlers.RotatingFileHandler(
            log_dir / "compliance.log",
            maxBytes=100 * 1024 * 1024,  # 100MB
            backupCount=10,  # Keep longer for compliance
        )
        handler.setFormatter(SecureFormatter())
        self.logger.addHandler(handler)

    def log_data_access(
        self, data_type: str, access_type: str, user_id: Optional[str] = None
    ):
        """Log data access for compliance"""
        self.logger.info(
            f"DATA_ACCESS: {data_type} - {access_type} - User: {user_id or 'anonymous'}"
        )

    def log_data_processing(
        self, data_type: str, processing_type: str, legal_basis: str
    ):
        """Log data processing activities"""
        self.logger.info(
            f"DATA_PROCESSING: {data_type} - {processing_type} - Legal basis: {legal_basis}"
        )

    def log_retention_action(self, data_type: str, action: str, reason: str):
        """Log data retention actions"""
        self.logger.info(f"DATA_RETENTION: {data_type} - {action} - Reason: {reason}")


# Initialize global loggers
audit_logger = AuditLogger()
performance_logger = PerformanceLogger()
compliance_logger = ComplianceLogger()


# Setup application logger
def setup_application_logging(
    app_name: str = "vietnamese_karaoke", level: str = "INFO"
):
    """Setup application logging with security considerations"""

    # Create logs directory
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True, mode=0o750)

    # Main application logger
    logger = logging.getLogger(app_name)
    logger.setLevel(getattr(logging, level.upper()))

    # File handler with rotation
    file_handler = logging.handlers.RotatingFileHandler(
        log_dir / f"{app_name}.log", maxBytes=20 * 1024 * 1024, backupCount=5  # 20MB
    )
    file_handler.setFormatter(SecureFormatter())

    # Console handler for development
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(SecureFormatter())
    console_handler.setLevel(logging.WARNING)  # Only warnings and above to console

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    # Prevent duplicate logs
    logger.propagate = False

    return logger


# Middleware for request logging
def create_logging_middleware(app_name: str = "vietnamese_karaoke"):
    """Create logging middleware for aiohttp"""

    import time

    from aiohttp import web

    @web.middleware
    async def logging_middleware(request, handler):
        start_time = time.time()

        # Extract client info
        client_ip = request.remote or "unknown"
        user_agent = request.headers.get("User-Agent", "unknown")
        method = request.method
        path = request.path

        try:
            response = await handler(request)
            success = 200 <= response.status < 400

            # Log access attempt
            audit_logger.log_access_attempt(
                path, method, client_ip, user_agent, success
            )

            # Log performance
            duration_ms = (time.time() - start_time) * 1000
            performance_logger.log_request_time(path, method, duration_ms)

            return response

        except Exception as e:
            # Log failed request
            audit_logger.log_access_attempt(path, method, client_ip, user_agent, False)

            # Log error details
            logger = logging.getLogger(app_name)
            logger.error(f"Request failed: {method} {path} - {str(e)}")

            raise

    return logging_middleware


# Context manager for operation logging
class LoggedOperation:
    """Context manager for logging operations"""

    def __init__(self, operation_name: str, logger_name: str = "vietnamese_karaoke"):
        self.operation_name = operation_name
        self.logger = logging.getLogger(logger_name)
        self.start_time = None

    async def __aenter__(self):
        self.start_time = time.time()
        self.logger.info(f"Starting operation: {self.operation_name}")
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        duration = time.time() - self.start_time

        if exc_type is None:
            self.logger.info(
                f"Completed operation: {self.operation_name} in {duration:.3f}s"
            )
        else:
            self.logger.error(
                f"Failed operation: {self.operation_name} after {duration:.3f}s - {exc_val}"
            )

        # Log performance metrics
        performance_logger.log_processing_metrics(
            self.operation_name,
            {"duration_seconds": duration, "success": exc_type is None},
        )
