#!/usr/bin/env python3
"""
Strict Environment Variable Validation - Fail-Fast on Boot

Validates required environment variables and provides helpful error messages.
Following F²S² principles: Fast, Safe, Simple, Scalable.

Usage:
    from aican.core.env_validator import validate_environment, get_env_config

    # Validate on boot (raises SystemExit on failure)
    validate_environment()

    # Get validated config
    config = get_env_config()
    bus_file = config['BUS_FILE']
"""

import logging
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Try to use structlog if available, fallback to standard logging
try:
    import structlog
    logger = structlog.get_logger()
except ImportError:
    logger = logging.getLogger(__name__)


class EnvValidationError(Exception):
    """Environment validation error"""
    pass


class EnvConfig:
    """
    Environment configuration with strict validation.

    Required variables:
    - BUS_FILE: Path to message bus JSONL file
    - TEAM_BUS_ISSUE: GitHub issue number for team coordination
    - TEAM_BUS_REPO: GitHub repository (format: owner/repo)

    Optional variables with sane defaults:
    - APP_ENV: Application environment (dev, staging, production)
    - LOG_LEVEL: Logging level (DEBUG, INFO, WARNING, ERROR)
    """

    # Required environment variables
    REQUIRED_VARS = [
        'BUS_FILE',
        'TEAM_BUS_ISSUE',
        'TEAM_BUS_REPO',
    ]

    # Optional environment variables with defaults
    OPTIONAL_VARS = {
        'APP_ENV': 'dev',
        'LOG_LEVEL': 'INFO',
    }

    # Validation rules
    VALIDATION_RULES = {
        'BUS_FILE': lambda v: v.endswith('.jsonl'),
        'TEAM_BUS_ISSUE': lambda v: v.isdigit(),
        'TEAM_BUS_REPO': lambda v: '/' in v and len(v.split('/')) == 2,
        'APP_ENV': lambda v: v in ['dev', 'staging', 'production'],
        'LOG_LEVEL': lambda v: v in ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'],
    }

    # Error messages for validation failures
    ERROR_MESSAGES = {
        'BUS_FILE': 'BUS_FILE must be a path ending with .jsonl',
        'TEAM_BUS_ISSUE': 'TEAM_BUS_ISSUE must be a numeric issue number',
        'TEAM_BUS_REPO': 'TEAM_BUS_REPO must be in format: owner/repo',
        'APP_ENV': 'APP_ENV must be one of: dev, staging, production',
        'LOG_LEVEL': 'LOG_LEVEL must be one of: DEBUG, INFO, WARNING, ERROR, CRITICAL',
    }

    def __init__(self):
        """Initialize environment configuration"""
        self.config: Dict[str, str] = {}
        self.errors: List[str] = []
        self.warnings: List[str] = []

    def validate(self) -> Tuple[bool, List[str]]:
        """
        Validate all environment variables.

        Returns:
            Tuple of (is_valid, error_messages)
        """
        self.errors = []
        self.warnings = []

        # Check required variables
        for var in self.REQUIRED_VARS:
            value = os.getenv(var)

            if value is None or value.strip() == '':
                self.errors.append(
                    f"❌ MISSING: {var} is required but not set\n"
                    f"   Set in .env file or environment: {var}=<value>"
                )
                continue

            # Validate format if rule exists
            if var in self.VALIDATION_RULES:
                if not self.VALIDATION_RULES[var](value):
                    self.errors.append(
                        f"❌ INVALID: {var}={value}\n"
                        f"   {self.ERROR_MESSAGES[var]}"
                    )
                    continue

            self.config[var] = value

        # Check optional variables and apply defaults
        for var, default in self.OPTIONAL_VARS.items():
            value = os.getenv(var, default)

            # Validate format if rule exists
            if var in self.VALIDATION_RULES:
                if not self.VALIDATION_RULES[var](value):
                    self.warnings.append(
                        f"⚠️  INVALID: {var}={value} (using default: {default})\n"
                        f"   {self.ERROR_MESSAGES[var]}"
                    )
                    value = default

            self.config[var] = value

        return len(self.errors) == 0, self.errors

    def get_config(self) -> Dict[str, str]:
        """Get validated configuration dictionary"""
        return self.config.copy()

    def print_validation_report(self) -> None:
        """Print validation report to stderr"""
        print("\n" + "=" * 70, file=sys.stderr)
        print("🔍 Environment Variable Validation Report", file=sys.stderr)
        print("=" * 70, file=sys.stderr)

        if self.errors:
            print("\n❌ VALIDATION FAILED - Missing or Invalid Variables:", file=sys.stderr)
            for error in self.errors:
                print(f"\n{error}", file=sys.stderr)

        if self.warnings:
            print("\n⚠️  Warnings:", file=sys.stderr)
            for warning in self.warnings:
                print(f"\n{warning}", file=sys.stderr)

        if not self.errors and not self.warnings:
            print("\n✅ All environment variables validated successfully!", file=sys.stderr)

        print("\n" + "=" * 70, file=sys.stderr)

        if self.errors:
            print("\n💡 Quick Fix:", file=sys.stderr)
            print("   1. Copy .env.sample to .env:", file=sys.stderr)
            print("      cp .env.sample .env", file=sys.stderr)
            print("\n   2. Edit .env and set required values:", file=sys.stderr)
            print("      vim .env", file=sys.stderr)
            print("\n   3. Source .env (or restart your application):", file=sys.stderr)
            print("      export $(cat .env | xargs)", file=sys.stderr)
            print("\n" + "=" * 70 + "\n", file=sys.stderr)


# Global instance
_env_config: Optional[EnvConfig] = None


def validate_environment(strict: bool = True) -> bool:
    """
    Validate environment variables on application boot.

    Args:
        strict: If True, exit with code 1 on validation failure (default: True)

    Returns:
        True if validation passed, False otherwise

    Raises:
        SystemExit: If strict=True and validation fails
    """
    global _env_config

    _env_config = EnvConfig()
    is_valid, errors = _env_config.validate()

    # Always print report
    _env_config.print_validation_report()

    if not is_valid:
        if strict:
            logger.error(
                "env_validation_failed",
                errors=errors,
                required_vars=EnvConfig.REQUIRED_VARS
            )
            sys.exit(1)
        return False

    logger.info(
        "env_validation_passed",
        config=_env_config.get_config()
    )
    return True


def get_env_config() -> Dict[str, str]:
    """
    Get validated environment configuration.

    Returns:
        Dictionary of validated environment variables

    Raises:
        RuntimeError: If validate_environment() was not called first
    """
    global _env_config

    if _env_config is None:
        raise RuntimeError(
            "Environment not validated. Call validate_environment() first."
        )

    return _env_config.get_config()


def get_env_var(name: str, default: Optional[str] = None) -> Optional[str]:
    """
    Get an environment variable.

    If validate_environment() was called, returns validated config.
    Otherwise, reads directly from os.environ.

    Args:
        name: Environment variable name
        default: Default value if not found

    Returns:
        Environment variable value or default
    """
    global _env_config

    # If validation was run, use validated config
    if _env_config is not None:
        return _env_config.get_config().get(name, default)

    # Otherwise, read directly from environment
    return os.getenv(name, default)


if __name__ == "__main__":
    # Self-test mode
    print("Running environment validation self-test...\n")
    validate_environment(strict=False)
