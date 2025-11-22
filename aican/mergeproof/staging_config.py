"""
Staging environment configuration for MergeProof SaaS API.

This configuration is used for pre-production validation and extended load testing.
"""

import os
from typing import Dict, Any

# ============================================================================
# STAGING ENVIRONMENT SETTINGS
# ============================================================================

ENVIRONMENT = "staging"
DEBUG = False
LOG_LEVEL = "INFO"

# ============================================================================
# SERVER CONFIGURATION
# ============================================================================

# Staging server runs on port 8889 (distinct from dev port 8888)
STAGING_HOST = os.getenv("STAGING_HOST", "127.0.0.1")
STAGING_PORT = int(os.getenv("STAGING_PORT", "8889"))

# ============================================================================
# DATABASE CONFIGURATION
# ============================================================================

# Staging uses separate SQLite database
DATABASE_PATH = os.getenv(
    "STAGING_DB_PATH",
    "/tmp/mergeproof_staging.db"
)

# ============================================================================
# API CONFIGURATION
# ============================================================================

# Staging API configuration
API_TITLE = "MergeProof SaaS API (Staging)"
API_VERSION = "0.1.0-staging"
DOCS_ENABLED = True  # Enable Swagger UI for testing

# ============================================================================
# CORS CONFIGURATION
# ============================================================================

# Staging allows broader origins for testing
CORS_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:8000",
    "http://localhost:8889",  # Staging server
    "https://github.com",
]

# ============================================================================
# MONITORING & LOGGING
# ============================================================================

ENABLE_METRICS = True
METRICS_PORT = 8890  # Prometheus metrics on separate port

# Structured logging configuration
LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {
            "format": "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        },
        "detailed": {
            "format": "%(asctime)s [%(levelname)s] %(name)s:%(funcName)s:%(lineno)d - %(message)s",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "detailed",
            "level": "INFO",
        },
        "file": {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": "/tmp/mergeproof_staging.log",
            "maxBytes": 10485760,  # 10MB
            "backupCount": 5,
            "formatter": "detailed",
            "level": "DEBUG",
        },
    },
    "root": {
        "level": "INFO",
        "handlers": ["console", "file"],
    },
}

# ============================================================================
# RATE LIMITING & QUOTAS
# ============================================================================

# Staging quota configuration (for extended load testing)
RATE_LIMIT_ENABLED = True
RATE_LIMIT_REQUESTS_PER_MINUTE = 1000  # Allow high throughput for load testing
REQUEST_TIMEOUT_SECONDS = 30

# ============================================================================
# HEALTH CHECK CONFIGURATION
# ============================================================================

HEALTH_CHECK_ENABLED = True
HEALTH_CHECK_INTERVAL_SECONDS = 5

# ============================================================================
# LOAD TEST CONFIGURATION
# ============================================================================

# Configuration specific to load testing phase
LOAD_TEST_MODE = os.getenv("LOAD_TEST_MODE", "false").lower() == "true"
LOAD_TEST_USERS = int(os.getenv("LOAD_TEST_USERS", "100"))
LOAD_TEST_DURATION_MINUTES = int(os.getenv("LOAD_TEST_DURATION", "300"))  # 5 hours

# ============================================================================
# STAGING-SPECIFIC FEATURES
# ============================================================================

FEATURE_FLAGS = {
    "enable_detailed_metrics": True,
    "enable_request_logging": True,
    "enable_profiling": False,  # Can enable for performance analysis
    "collect_extended_telemetry": True,
}

# ============================================================================
# PRODUCTION DEPLOYMENT CHECKLIST (Staging Validation)
# ============================================================================

DEPLOYMENT_CHECKLIST = {
    "ssl_certificate": {
        "status": "pending",
        "description": "SSL/TLS certificate provisioned and configured",
        "validation_command": "openssl s_client -connect staging.mergeproof.io:443",
    },
    "monitoring_dashboards": {
        "status": "pending",
        "description": "Prometheus/Grafana dashboards deployed",
        "validation_command": "curl http://localhost:8890/metrics",
    },
    "alerting_configured": {
        "status": "pending",
        "description": "Alert rules configured for latency, errors, availability",
        "metrics_to_monitor": [
            "p95_latency_ms",
            "error_rate_percent",
            "availability_percent",
            "requests_per_second",
        ],
    },
    "health_check_verified": {
        "status": "pending",
        "description": "Health check endpoint responding correctly",
        "validation_command": "curl http://staging.mergeproof.io/health",
    },
    "load_test_passed": {
        "status": "pending",
        "description": "Extended load test (100 concurrent users) completed successfully",
        "success_criteria": {
            "success_rate": ">=99.5%",
            "p95_latency": "<=5000ms",
            "availability": ">=99.9%",
        },
    },
    "security_scan_passed": {
        "status": "pending",
        "description": "Security scan (SAST, dependency audit) passed",
        "validation_command": "bandit -r aican/mergeproof/saas && pip-audit",
    },
    "database_backup_configured": {
        "status": "pending",
        "description": "Database backup strategy implemented",
        "backup_frequency": "daily",
        "retention_days": 30,
    },
    "rollback_procedure_documented": {
        "status": "pending",
        "description": "Rollback procedure documented and tested",
    },
    "runbooks_created": {
        "status": "pending",
        "description": "Operational runbooks created for common scenarios",
        "runbooks": [
            "emergency_shutdown.md",
            "scaling_procedures.md",
            "disaster_recovery.md",
            "incident_response.md",
        ],
    },
}

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================


def get_staging_config() -> Dict[str, Any]:
    """Get complete staging configuration as dictionary."""
    return {
        "environment": ENVIRONMENT,
        "debug": DEBUG,
        "server": {
            "host": STAGING_HOST,
            "port": STAGING_PORT,
        },
        "database": {
            "path": DATABASE_PATH,
        },
        "api": {
            "title": API_TITLE,
            "version": API_VERSION,
            "docs_enabled": DOCS_ENABLED,
        },
        "cors": {
            "origins": CORS_ORIGINS,
        },
        "monitoring": {
            "enabled": ENABLE_METRICS,
            "metrics_port": METRICS_PORT,
        },
        "load_testing": {
            "mode": LOAD_TEST_MODE,
            "users": LOAD_TEST_USERS,
            "duration_minutes": LOAD_TEST_DURATION_MINUTES,
        },
        "feature_flags": FEATURE_FLAGS,
        "deployment_checklist": DEPLOYMENT_CHECKLIST,
    }


if __name__ == "__main__":
    # Print staging configuration when run directly
    import json
    config = get_staging_config()
    print(json.dumps(config, indent=2))
