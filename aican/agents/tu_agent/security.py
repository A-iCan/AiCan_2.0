"""
Security and credential management for Tu Agent.

This module provides secure credential management, environment variable handling,
and security utilities following enterprise security best practices.
"""

import logging
import os
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from .config import Config, LoggerMixin, TuAgentError, ValidationError


@dataclass
class CredentialInfo:
    """Information about a credential without exposing the actual value."""

    key: str
    source: str  # 'environment', 'file', 'vault', etc.
    is_valid: bool
    last_accessed: Optional[datetime] = None
    access_count: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)


class SecureCredentialManager(LoggerMixin):
    """
    Secure credential management with environment variable support and access tracking.

    Features:
    - Environment variable support
    - Access logging and tracking
    - Credential validation
    - Security best practices
    """

    def __init__(self, enable_access_logging: bool = True):
        """
        Initialize credential manager.

        Args:
            enable_access_logging: Whether to log credential access
        """
        self.enable_access_logging = enable_access_logging
        self.credential_info: Dict[str, CredentialInfo] = {}
        self._setup_security_defaults()

    def _setup_security_defaults(self):
        """Setup default security configuration."""
        # Define sensitive credential patterns
        self.sensitive_patterns = [
            "token",
            "key",
            "secret",
            "password",
            "auth",
            "credential",
            "api_key",
            "access_token",
            "private_key",
        ]

        # Define demo/test credential indicators
        self.demo_indicators = ["demo", "test", "mock", "fake", "sample", "example"]

    def get_credential(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """
        Get credential from environment variables with secure handling.

        Args:
            key: Credential key/name
            default: Default value if credential not found

        Returns:
            Credential value or default
        """
        try:
            # Get credential from environment
            value = os.getenv(key, default)

            # Track access if enabled
            if self.enable_access_logging:
                self._track_access(key, value is not None)

            # Log access without exposing value
            if value:
                self.logger.info(f"Credential retrieved: {key}")
            else:
                self.logger.warning(f"Credential not found: {key}")

            return value

        except Exception as e:
            self.logger.error(f"Error retrieving credential {key}: {e}")
            raise TuAgentError(
                f"Failed to retrieve credential: {key}", "CREDENTIAL_ACCESS_ERROR"
            )

    def validate_credential(self, credential: Optional[str], name: str) -> str:
        """
        Validate credential format and security requirements.

        Args:
            credential: Credential value to validate
            name: Human-readable name for the credential

        Returns:
            Validated credential value

        Raises:
            ValidationError: If credential is invalid
        """
        if not credential:
            self.logger.warning(f"Missing credential for {name}")
            raise ValidationError(
                f"Credential required for {name}", "MISSING_CREDENTIAL"
            )

        # Check for demo/test credentials
        if self._is_demo_credential(credential):
            self.logger.warning(f"Using demo credential for {name}")
            return credential

        # Validate credential format
        if len(credential) < Config.MIN_CREDENTIAL_LENGTH:
            raise ValidationError(
                f"Invalid credential format for {name} (too short)",
                "INVALID_CREDENTIAL_FORMAT",
                {"minimum_length": Config.MIN_CREDENTIAL_LENGTH},
            )

        # Additional validation for known credential types
        self._validate_credential_type(credential, name)

        self.logger.info(f"Credential validated for {name}")
        return credential

    def _is_demo_credential(self, credential: str) -> bool:
        """Check if credential appears to be a demo/test credential."""
        credential_lower = credential.lower()
        return any(indicator in credential_lower for indicator in self.demo_indicators)

    def _validate_credential_type(self, credential: str, name: str):
        """Perform type-specific credential validation."""
        name_lower = name.lower()

        # Notion API token validation
        if "notion" in name_lower and "token" in name_lower:
            if not credential.startswith(("secret_", "ntn_")):
                self.logger.warning(
                    f"Notion token for {name} may have incorrect format"
                )

        # Webhook URL validation
        elif "webhook" in name_lower or "url" in name_lower:
            if not credential.startswith(("http://", "https://")):
                raise ValidationError(
                    f"Webhook URL for {name} must start with http:// or https://",
                    "INVALID_URL_FORMAT",
                )

    def _track_access(self, key: str, found: bool):
        """Track credential access for auditing."""
        now = datetime.now()

        if key not in self.credential_info:
            self.credential_info[key] = CredentialInfo(
                key=key,
                source="environment",
                is_valid=found,
                last_accessed=now,
                access_count=1,
            )
        else:
            info = self.credential_info[key]
            info.last_accessed = now
            info.access_count += 1
            info.is_valid = found

    def get_credential_info(self, key: str) -> Optional[CredentialInfo]:
        """Get information about a credential without exposing its value."""
        return self.credential_info.get(key)

    def get_access_summary(self) -> Dict[str, Any]:
        """Get summary of credential access for security auditing."""
        return {
            "total_credentials_accessed": len(self.credential_info),
            "valid_credentials": sum(
                1 for info in self.credential_info.values() if info.is_valid
            ),
            "invalid_credentials": sum(
                1 for info in self.credential_info.values() if not info.is_valid
            ),
            "most_accessed": max(
                self.credential_info.values(),
                key=lambda x: x.access_count,
                default=None,
            ),
            "summary_generated": datetime.now().isoformat(),
        }

    def mask_sensitive_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Mask sensitive data in dictionaries for safe logging.

        Args:
            data: Dictionary that may contain sensitive information

        Returns:
            Dictionary with sensitive values masked
        """
        masked_data = {}

        for key, value in data.items():
            key_lower = key.lower()

            # Check if key indicates sensitive data
            if any(pattern in key_lower for pattern in self.sensitive_patterns):
                if isinstance(value, str) and len(value) > 4:
                    masked_data[key] = f"{value[:2]}***{value[-2:]}"
                else:
                    masked_data[key] = "***"
            elif isinstance(value, dict):
                # Recursively mask nested dictionaries
                masked_data[key] = self.mask_sensitive_data(value)
            else:
                masked_data[key] = value

        return masked_data


class SecurityValidator(LoggerMixin):
    """Security validation utilities for Tu Agent operations."""

    def __init__(self):
        """Initialize security validator."""
        self.blocked_patterns = [
            # Common injection patterns
            "<script",
            "javascript:",
            "eval(",
            "exec(",
            # File system access patterns
            "../",
            "..\\",
            "/etc/",
            "C:\\",
            # Command injection patterns
            "$(",
            "`",
            ";rm ",
            "&rm ",
            "|rm ",
        ]

    def validate_input_safety(self, input_data: str, context: str = "general") -> bool:
        """
        Validate input for security issues.

        Args:
            input_data: Input string to validate
            context: Context of the validation (e.g., 'notion_content', 'workflow_name')

        Returns:
            True if input is safe, False otherwise

        Raises:
            ValidationError: If input contains security issues
        """
        if not isinstance(input_data, str):
            input_data = str(input_data)

        input_lower = input_data.lower()

        # Check for blocked patterns
        for pattern in self.blocked_patterns:
            if pattern in input_lower:
                self.logger.warning(
                    f"Security violation detected in {context}: blocked pattern '{pattern}'"
                )
                raise ValidationError(
                    f"Input contains potentially dangerous content: {pattern}",
                    "SECURITY_VIOLATION",
                    {"context": context, "pattern": pattern},
                )

        # Context-specific validation
        if context == "notion_content":
            self._validate_notion_content(input_data)
        elif context == "workflow_name":
            self._validate_workflow_name(input_data)

        return True

    def _validate_notion_content(self, content: str):
        """Validate content specifically for Notion API."""
        # Check for excessive length
        if len(content) > Config.MAX_CONTENT_LENGTH * 2:
            raise ValidationError(
                f"Content too long for Notion API: {len(content)} characters",
                "CONTENT_TOO_LONG",
            )

    def _validate_workflow_name(self, name: str):
        """Validate workflow name for safety."""
        # Check for reasonable length
        if len(name) > 200:
            raise ValidationError("Workflow name too long", "NAME_TOO_LONG")

        # Check for valid characters
        import re

        if not re.match(r"^[a-zA-Z0-9\s\-_\.]+$", name):
            raise ValidationError(
                "Workflow name contains invalid characters", "INVALID_CHARACTERS"
            )


# Factory function for creating credential manager
def create_credential_manager(enable_logging: bool = True) -> SecureCredentialManager:
    """
    Create and configure a secure credential manager.

    Args:
        enable_logging: Whether to enable access logging

    Returns:
        Configured credential manager instance
    """
    return SecureCredentialManager(enable_access_logging=enable_logging)


# Factory function for creating security validator
def create_security_validator() -> SecurityValidator:
    """
    Create and configure a security validator.

    Returns:
        Configured security validator instance
    """
    return SecurityValidator()
