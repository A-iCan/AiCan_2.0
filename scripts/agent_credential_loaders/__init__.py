#!/usr/bin/env python3
"""
Agent Credential Loader - Single Entry Point for All Agents

Provides automatic credential loading from standard locations.
Agents import this module at startup to automatically load credentials.

Usage:
    # In agent startup code:
    from scripts.agent_credential_loaders import load_credentials
    load_credentials()  # Loads all available credentials

    # Or import specific helpers:
    from scripts.agent_credential_loaders import (
        load_credentials,
        get_credential,
        list_available_credentials,
        verify_credentials
    )
"""

import os
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Setup logging
logger = logging.getLogger(__name__)

# Standard locations agents will check
CREDENTIAL_LOCATIONS = [
    Path.home() / ".aican_credentials.json",      # JSON format
    Path.home() / ".aican_credentials",           # Shell exports
    Path.home() / ".env.local",                   # Dotenv format
    Path(".env.local"),                           # Project root
    Path.home() / ".credentials/mergeproof_oauth.json",  # Google OAuth
]

# Required credential keys for email sending
EMAIL_CREDENTIALS = [
    "GMAIL_SMTP_PASSWORD",
    "SENDGRID_API_KEY",
    "MAILGUN_API_KEY",
    "AWS_ACCESS_KEY_ID",
    "AWS_SECRET_ACCESS_KEY",
    "GOOGLE_APPLICATION_CREDENTIALS",
]


def load_credentials() -> bool:
    """Load credentials from standard locations into environment.

    This is the primary entry point for agents. Call this in your agent's
    __init__ or startup code to automatically load all available credentials.

    Returns:
        bool: True if at least one credential location found and loaded, False otherwise.

    Example:
        >>> from scripts.agent_credential_loaders import load_credentials
        >>> if load_credentials():
        ...     print("✅ Credentials loaded successfully")
        ... else:
        ...     print("❌ No credentials found - run setup script")
    """
    credentials_found = False

    for location in CREDENTIAL_LOCATIONS:
        if location.exists():
            try:
                if location.suffix == '.json':
                    # Load JSON credentials
                    with open(location, 'r') as f:
                        data = json.load(f)
                        creds = data.get('credentials', {})
                        for key, value in creds.items():
                            os.environ[key] = str(value)
                            credentials_found = True
                        logger.info(f"✅ Loaded {len(creds)} credentials from {location}")
                else:
                    # Load shell exports or dotenv format
                    with open(location, 'r') as f:
                        for line in f:
                            line = line.strip()
                            if line and not line.startswith('#') and '=' in line:
                                key, value = line.split('=', 1)
                                key = key.strip().replace('export ', '')
                                value = value.strip().strip('\'"')
                                os.environ[key] = value
                                credentials_found = True
                        logger.info(f"✅ Loaded credentials from {location}")
            except Exception as e:
                logger.warning(f"⚠️ Failed to load credentials from {location}: {e}")
                continue

    return credentials_found


def get_credential(key: str, default: Optional[str] = None) -> Optional[str]:
    """Get a specific credential value.

    First checks environment variables, then checks credential files.

    Args:
        key: Credential key name (e.g., 'GMAIL_SMTP_PASSWORD')
        default: Default value if credential not found

    Returns:
        Credential value or default if not found

    Example:
        >>> password = get_credential('GMAIL_SMTP_PASSWORD')
        >>> if password:
        ...     print("✅ Gmail password available")
    """
    # Check environment first
    if key in os.environ:
        return os.environ[key]

    # Check credential files
    for location in CREDENTIAL_LOCATIONS:
        if location.exists():
            try:
                if location.suffix == '.json':
                    with open(location, 'r') as f:
                        data = json.load(f)
                        creds = data.get('credentials', {})
                        if key in creds:
                            return str(creds[key])
                else:
                    with open(location, 'r') as f:
                        for line in f:
                            if line.startswith(f'{key}='):
                                _, value = line.split('=', 1)
                                return value.strip().strip('\'"')
            except Exception:
                continue

    return default


def list_available_credentials() -> Dict[str, str]:
    """List all available credentials from standard locations.

    Returns:
        Dictionary of available credentials {key: value}

    Example:
        >>> creds = list_available_credentials()
        >>> for key in creds.keys():
        ...     print(f"Available: {key}")
    """
    credentials = {}

    # Load from environment first
    for key in EMAIL_CREDENTIALS:
        if key in os.environ:
            credentials[key] = "✅ (from environment)"

    # Check credential files
    for location in CREDENTIAL_LOCATIONS:
        if location.exists():
            try:
                if location.suffix == '.json':
                    with open(location, 'r') as f:
                        data = json.load(f)
                        for key in data.get('credentials', {}).keys():
                            if key not in credentials:
                                credentials[key] = f"✅ (from {location.name})"
                else:
                    with open(location, 'r') as f:
                        for line in f:
                            if '=' in line and not line.startswith('#'):
                                key = line.split('=')[0].strip().replace('export ', '')
                                if key not in credentials:
                                    credentials[key] = f"✅ (from {location.name})"
            except Exception:
                continue

    return credentials


def verify_credentials() -> Tuple[bool, List[str]]:
    """Verify credentials are loaded and email methods are available.

    This is useful for pre-execution validation before attempting email sends.

    Returns:
        Tuple of (all_required_found: bool, available_methods: List[str])

    Example:
        >>> is_ready, methods = verify_credentials()
        >>> if is_ready:
        ...     print(f"✅ Ready to send emails via: {', '.join(methods)}")
        ... else:
        ...     print("❌ Missing credentials - run setup script")
    """
    available_methods = []
    missing_credentials = []

    # Check for SMTP method
    if get_credential('GMAIL_SMTP_PASSWORD'):
        available_methods.append('Gmail SMTP')
    else:
        missing_credentials.append('GMAIL_SMTP_PASSWORD')

    # Check for SendGrid
    if get_credential('SENDGRID_API_KEY'):
        available_methods.append('SendGrid API')
    else:
        missing_credentials.append('SENDGRID_API_KEY')

    # Check for Mailgun
    if get_credential('MAILGUN_API_KEY'):
        available_methods.append('Mailgun API')
    else:
        missing_credentials.append('MAILGUN_API_KEY')

    # Check for AWS SES
    if get_credential('AWS_ACCESS_KEY_ID') and get_credential('AWS_SECRET_ACCESS_KEY'):
        available_methods.append('AWS SES')
    else:
        missing_credentials.append('AWS_ACCESS_KEY_ID or AWS_SECRET_ACCESS_KEY')

    # Check for Google OAuth
    oauth_file = get_credential('GOOGLE_APPLICATION_CREDENTIALS')
    if oauth_file and Path(oauth_file).exists():
        available_methods.append('Google OAuth')
    else:
        missing_credentials.append('GOOGLE_APPLICATION_CREDENTIALS')

    all_found = len(missing_credentials) == 0

    return all_found, available_methods


def print_credential_status() -> None:
    """Print credential loading status (for debugging).

    Useful for agents to diagnose credential loading issues.

    Example:
        >>> print_credential_status()
        === CREDENTIAL STATUS ===
        ✅ Available methods: Gmail SMTP, SendGrid API
        ✅ Credentials loaded from: ~/.aican_credentials.json
        ...
    """
    print("\n" + "=" * 70)
    print("CREDENTIAL STATUS")
    print("=" * 70 + "\n")

    # Check what's available
    available = list_available_credentials()
    is_ready, methods = verify_credentials()

    if methods:
        print(f"✅ AVAILABLE EMAIL METHODS ({len(methods)}):")
        for method in methods:
            print(f"   • {method}")
    else:
        print("❌ NO EMAIL METHODS AVAILABLE")

    print()

    if available:
        print(f"✅ LOADED CREDENTIALS ({len(available)}):")
        for key, source in available.items():
            print(f"   • {key} {source}")
    else:
        print("❌ NO CREDENTIALS LOADED")

    print()

    # Check credential file locations
    print("CREDENTIAL FILE LOCATIONS:")
    for location in CREDENTIAL_LOCATIONS:
        status = "✅ EXISTS" if location.exists() else "❌ not found"
        print(f"   • {location} [{status}]")

    print("\n" + "=" * 70 + "\n")


# Auto-load credentials when module is imported (optional, can be disabled)
def enable_auto_load() -> None:
    """Enable automatic credential loading on import.

    By default, agents must call load_credentials() explicitly.
    This function enables auto-loading when the module is imported.

    Example:
        >>> from scripts.agent_credential_loaders import enable_auto_load
        >>> enable_auto_load()  # Now credentials load automatically on import
    """
    load_credentials()
    logger.info("✅ Automatic credential loading enabled")


if __name__ == "__main__":
    # When run directly, print credential status
    print("\nAgent Credential Loader Module")
    print("Location: scripts/agent_credential_loaders/__init__.py")
    print("Usage: from scripts.agent_credential_loaders import load_credentials\n")

    print_credential_status()

    # Try to load
    print("Attempting to load credentials...")
    if load_credentials():
        print("✅ Credentials loaded successfully\n")
        is_ready, methods = verify_credentials()
        if is_ready:
            print(f"✅ Ready for email operations via: {', '.join(methods)}")
        else:
            print(f"⚠️ Partial: Available methods: {', '.join(methods) if methods else 'None'}")
    else:
        print("❌ No credentials found in standard locations")
        print("Run: python3 scripts/setup_email_credentials.sh\n")
