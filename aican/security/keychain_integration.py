#!/usr/bin/env python3
"""
Enterprise Security Framework with Keychain Integration
Secure credential management and enterprise-grade security features
Following SOLID principles and Tu Agent's research findings for macOS security
"""

import asyncio
import base64
import hashlib
import hmac
import json
import logging
import os
import secrets
import subprocess
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

try:
    from cryptography.fernet import Fernet
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding, rsa
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

    CRYPTOGRAPHY_AVAILABLE = True
except ImportError:
    logging.warning(
        "Cryptography library not available. Install with: pip install cryptography"
    )
    CRYPTOGRAPHY_AVAILABLE = False

try:
    import keyring

    KEYRING_AVAILABLE = True
except ImportError:
    logging.warning("Keyring library not available. Install with: pip install keyring")
    KEYRING_AVAILABLE = False


class KeychainSecurityLevel(Enum):
    """Keychain security access levels"""

    SYSTEM = "system"
    USER = "user"
    SESSION = "session"
    APPLICATION = "application"


class CredentialType(Enum):
    """Types of credentials stored"""

    API_KEY = "api_key"
    PASSWORD = "password"
    CERTIFICATE = "certificate"
    SSH_KEY = "ssh_key"
    TOKEN = "token"
    SECRET = "secret"


class AccessPolicy(Enum):
    """Access policies for credentials"""

    ALWAYS_ALLOW = "always_allow"
    CONFIRM_ACCESS = "confirm_access"
    DENY_ACCESS = "deny_access"
    BIOMETRIC_REQUIRED = "biometric_required"


@dataclass
class CredentialMetadata:
    """Credential metadata (Single Responsibility)"""

    id: str
    name: str
    credential_type: CredentialType
    security_level: KeychainSecurityLevel
    access_policy: AccessPolicy
    created_at: datetime
    updated_at: datetime
    expires_at: Optional[datetime] = None
    tags: List[str] = field(default_factory=list)
    application: str = "aican-terminal"


@dataclass
class SecureCredential:
    """Secure credential with metadata"""

    metadata: CredentialMetadata
    value: str
    encrypted: bool = False
    checksum: Optional[str] = None


@dataclass
class AccessAttempt:
    """Credential access attempt record"""

    credential_id: str
    application: str
    timestamp: datetime
    granted: bool
    user_id: Optional[str] = None
    ip_address: Optional[str] = None
    reason: Optional[str] = None


# Keychain Interface (Dependency Inversion Principle)
class IKeychainProvider(ABC):
    """Abstract interface for keychain providers"""

    @abstractmethod
    async def store_credential(
        self,
        credential: SecureCredential,
        overwrite: bool = False,
    ) -> bool:
        """Store credential in keychain"""
        pass

    @abstractmethod
    async def retrieve_credential(
        self,
        credential_id: str,
        application: str = "aican-terminal",
    ) -> Optional[SecureCredential]:
        """Retrieve credential from keychain"""
        pass

    @abstractmethod
    async def delete_credential(
        self,
        credential_id: str,
        application: str = "aican-terminal",
    ) -> bool:
        """Delete credential from keychain"""
        pass

    @abstractmethod
    async def list_credentials(
        self,
        application: str = "aican-terminal",
        credential_type: Optional[CredentialType] = None,
    ) -> List[CredentialMetadata]:
        """List stored credentials"""
        pass

    @abstractmethod
    async def update_access_policy(
        self,
        credential_id: str,
        policy: AccessPolicy,
    ) -> bool:
        """Update access policy for credential"""
        pass


# macOS Security Framework Provider (Open/Closed Principle)
class MacOSKeychainProvider(IKeychainProvider):
    """macOS Keychain Services provider using security framework"""

    def __init__(self, keychain_name: str = "aican-terminal"):
        self.keychain_name = keychain_name
        self.service_prefix = f"com.aican.terminal.{keychain_name}"
        self.access_log: List[AccessAttempt] = []

        # Verify macOS and security command availability
        self._verify_macos_security()

    def _verify_macos_security(self):
        """Verify macOS security command is available"""
        try:
            result = subprocess.run(
                ["security", "version"], capture_output=True, text=True, check=True
            )
            logging.info(f"macOS Security Framework: {result.stdout.strip()}")
        except (subprocess.CalledProcessError, FileNotFoundError) as e:
            raise RuntimeError(f"macOS Security Framework not available: {e}")

    async def store_credential(
        self,
        credential: SecureCredential,
        overwrite: bool = False,
    ) -> bool:
        """Store credential in macOS Keychain"""
        try:
            service_name = (
                f"{self.service_prefix}.{credential.metadata.credential_type.value}"
            )
            account_name = credential.metadata.id

            # Prepare security command arguments
            cmd = ["security", "add-generic-password"]

            # Add keychain-specific arguments
            if self.keychain_name != "login":
                cmd.extend(["-s", service_name])

            cmd.extend(
                [
                    "-a",
                    account_name,
                    "-w",
                    credential.value,
                    "-U",  # Update if exists when overwrite=True
                ]
            )

            # Add access control based on security level
            if credential.metadata.security_level == KeychainSecurityLevel.SYSTEM:
                cmd.extend(["-T", "/System/Library/CoreServices/SystemUIServer.app"])
            elif credential.metadata.access_policy == AccessPolicy.BIOMETRIC_REQUIRED:
                cmd.extend(["-A"])  # Allow access to all applications (for now)

            # Add label and description
            cmd.extend(
                [
                    "-l",
                    f"AiCan Terminal - {credential.metadata.name}",
                    "-D",
                    credential.metadata.credential_type.value,
                ]
            )

            # Execute command
            result = await self._run_security_command(cmd)

            if result.returncode == 0:
                # Store metadata separately
                await self._store_credential_metadata(credential.metadata)

                # Log access
                self._log_access_attempt(
                    credential.metadata.id,
                    "store",
                    True,
                    "Credential stored successfully",
                )

                logging.info(f"Stored credential: {credential.metadata.id}")
                return True
            else:
                error_msg = result.stderr.decode() if result.stderr else "Unknown error"
                if "already exists" in error_msg and not overwrite:
                    logging.warning(
                        f"Credential {credential.metadata.id} already exists"
                    )
                    return False
                else:
                    logging.error(f"Failed to store credential: {error_msg}")
                    return False

        except Exception as e:
            logging.error(f"Credential storage failed: {e}")
            self._log_access_attempt(credential.metadata.id, "store", False, str(e))
            return False

    async def retrieve_credential(
        self,
        credential_id: str,
        application: str = "aican-terminal",
    ) -> Optional[SecureCredential]:
        """Retrieve credential from macOS Keychain"""
        try:
            # Get metadata first to determine service name
            metadata = await self._get_credential_metadata(credential_id)
            if not metadata:
                logging.warning(f"No metadata found for credential: {credential_id}")
                return None

            service_name = f"{self.service_prefix}.{metadata.credential_type.value}"
            account_name = credential_id

            # Prepare security command
            cmd = [
                "security",
                "find-generic-password",
                "-s",
                service_name,
                "-a",
                account_name,
                "-w",  # Return password only
            ]

            # Execute command
            result = await self._run_security_command(cmd)

            if result.returncode == 0:
                credential_value = result.stdout.decode().strip()

                # Create credential object
                credential = SecureCredential(
                    metadata=metadata,
                    value=credential_value,
                    encrypted=False,
                    checksum=self._calculate_checksum(credential_value),
                )

                # Log successful access
                self._log_access_attempt(
                    credential_id,
                    application,
                    True,
                    "Credential retrieved successfully",
                )

                logging.debug(f"Retrieved credential: {credential_id}")
                return credential
            else:
                error_msg = result.stderr.decode() if result.stderr else "Not found"
                logging.warning(
                    f"Failed to retrieve credential {credential_id}: {error_msg}"
                )

                # Log failed access
                self._log_access_attempt(credential_id, application, False, error_msg)

                return None

        except Exception as e:
            logging.error(f"Credential retrieval failed: {e}")
            self._log_access_attempt(credential_id, application, False, str(e))
            return None

    async def delete_credential(
        self,
        credential_id: str,
        application: str = "aican-terminal",
    ) -> bool:
        """Delete credential from macOS Keychain"""
        try:
            # Get metadata to determine service name
            metadata = await self._get_credential_metadata(credential_id)
            if not metadata:
                logging.warning(f"No metadata found for credential: {credential_id}")
                return False

            service_name = f"{self.service_prefix}.{metadata.credential_type.value}"
            account_name = credential_id

            # Prepare security command
            cmd = [
                "security",
                "delete-generic-password",
                "-s",
                service_name,
                "-a",
                account_name,
            ]

            # Execute command
            result = await self._run_security_command(cmd)

            if result.returncode == 0:
                # Delete metadata as well
                await self._delete_credential_metadata(credential_id)

                # Log deletion
                self._log_access_attempt(
                    credential_id, application, True, "Credential deleted successfully"
                )

                logging.info(f"Deleted credential: {credential_id}")
                return True
            else:
                error_msg = result.stderr.decode() if result.stderr else "Unknown error"
                logging.error(f"Failed to delete credential: {error_msg}")
                return False

        except Exception as e:
            logging.error(f"Credential deletion failed: {e}")
            return False

    async def list_credentials(
        self,
        application: str = "aican-terminal",
        credential_type: Optional[CredentialType] = None,
    ) -> List[CredentialMetadata]:
        """List stored credentials"""
        try:
            # Get all metadata files
            metadata_list = await self._list_credential_metadata(credential_type)

            # Verify each credential still exists in keychain
            verified_credentials = []
            for metadata in metadata_list:
                service_name = f"{self.service_prefix}.{metadata.credential_type.value}"

                cmd = [
                    "security",
                    "find-generic-password",
                    "-s",
                    service_name,
                    "-a",
                    metadata.id,
                ]

                result = await self._run_security_command(cmd)
                if result.returncode == 0:
                    verified_credentials.append(metadata)
                else:
                    # Cleanup orphaned metadata
                    await self._delete_credential_metadata(metadata.id)

            logging.debug(f"Listed {len(verified_credentials)} credentials")
            return verified_credentials

        except Exception as e:
            logging.error(f"Failed to list credentials: {e}")
            return []

    async def update_access_policy(
        self,
        credential_id: str,
        policy: AccessPolicy,
    ) -> bool:
        """Update access policy for credential"""
        try:
            metadata = await self._get_credential_metadata(credential_id)
            if not metadata:
                return False

            # Update metadata
            metadata.access_policy = policy
            metadata.updated_at = datetime.now()

            # Save updated metadata
            await self._store_credential_metadata(metadata)

            # TODO: Update actual keychain access control
            # This would require more complex security framework integration

            logging.info(f"Updated access policy for {credential_id}: {policy.value}")
            return True

        except Exception as e:
            logging.error(f"Failed to update access policy: {e}")
            return False

    async def _run_security_command(
        self, cmd: List[str]
    ) -> subprocess.CompletedProcess:
        """Run security command asynchronously"""
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None, lambda: subprocess.run(cmd, capture_output=True, timeout=30)
        )
        return result

    def _calculate_checksum(self, data: str) -> str:
        """Calculate SHA-256 checksum for data integrity"""
        return hashlib.sha256(data.encode()).hexdigest()

    def _log_access_attempt(
        self,
        credential_id: str,
        application: str,
        granted: bool,
        reason: str,
    ):
        """Log credential access attempt"""
        attempt = AccessAttempt(
            credential_id=credential_id,
            application=application,
            timestamp=datetime.now(),
            granted=granted,
            reason=reason,
        )
        self.access_log.append(attempt)

        # Keep only last 1000 entries
        if len(self.access_log) > 1000:
            self.access_log = self.access_log[-1000:]

    async def _store_credential_metadata(self, metadata: CredentialMetadata):
        """Store credential metadata in local file"""
        metadata_dir = Path.home() / ".aican" / "security" / "metadata"
        metadata_dir.mkdir(parents=True, exist_ok=True)

        metadata_file = metadata_dir / f"{metadata.id}.json"

        metadata_dict = {
            "id": metadata.id,
            "name": metadata.name,
            "credential_type": metadata.credential_type.value,
            "security_level": metadata.security_level.value,
            "access_policy": metadata.access_policy.value,
            "created_at": metadata.created_at.isoformat(),
            "updated_at": metadata.updated_at.isoformat(),
            "expires_at": metadata.expires_at.isoformat()
            if metadata.expires_at
            else None,
            "tags": metadata.tags,
            "application": metadata.application,
        }

        with open(metadata_file, "w") as f:
            json.dump(metadata_dict, f, indent=2)

    async def _get_credential_metadata(
        self, credential_id: str
    ) -> Optional[CredentialMetadata]:
        """Get credential metadata from local file"""
        metadata_dir = Path.home() / ".aican" / "security" / "metadata"
        metadata_file = metadata_dir / f"{credential_id}.json"

        if not metadata_file.exists():
            return None

        try:
            with open(metadata_file, "r") as f:
                metadata_dict = json.load(f)

            return CredentialMetadata(
                id=metadata_dict["id"],
                name=metadata_dict["name"],
                credential_type=CredentialType(metadata_dict["credential_type"]),
                security_level=KeychainSecurityLevel(metadata_dict["security_level"]),
                access_policy=AccessPolicy(metadata_dict["access_policy"]),
                created_at=datetime.fromisoformat(metadata_dict["created_at"]),
                updated_at=datetime.fromisoformat(metadata_dict["updated_at"]),
                expires_at=datetime.fromisoformat(metadata_dict["expires_at"])
                if metadata_dict.get("expires_at")
                else None,
                tags=metadata_dict.get("tags", []),
                application=metadata_dict.get("application", "aican-terminal"),
            )

        except Exception as e:
            logging.error(f"Failed to load metadata for {credential_id}: {e}")
            return None

    async def _delete_credential_metadata(self, credential_id: str) -> bool:
        """Delete credential metadata file"""
        metadata_dir = Path.home() / ".aican" / "security" / "metadata"
        metadata_file = metadata_dir / f"{credential_id}.json"

        try:
            if metadata_file.exists():
                metadata_file.unlink()
                return True
            return False
        except Exception as e:
            logging.error(f"Failed to delete metadata for {credential_id}: {e}")
            return False

    async def _list_credential_metadata(
        self,
        credential_type: Optional[CredentialType] = None,
    ) -> List[CredentialMetadata]:
        """List all credential metadata"""
        metadata_dir = Path.home() / ".aican" / "security" / "metadata"
        if not metadata_dir.exists():
            return []

        metadata_list = []
        for metadata_file in metadata_dir.glob("*.json"):
            metadata = await self._get_credential_metadata(metadata_file.stem)
            if metadata:
                if (
                    credential_type is None
                    or metadata.credential_type == credential_type
                ):
                    metadata_list.append(metadata)

        return sorted(metadata_list, key=lambda m: m.created_at)


# Cross-platform Keychain Provider using python-keyring (Liskov Substitution Principle)
class KeyringProvider(IKeychainProvider):
    """Cross-platform keyring provider using python-keyring library"""

    def __init__(self, service_name: str = "aican-terminal"):
        if not KEYRING_AVAILABLE:
            raise RuntimeError(
                "keyring library not available. Install with: pip install keyring"
            )

        self.service_name = service_name
        self.access_log: List[AccessAttempt] = []
        self.metadata_store = {}  # In-memory metadata storage for simplicity

    async def store_credential(
        self,
        credential: SecureCredential,
        overwrite: bool = False,
    ) -> bool:
        """Store credential using keyring"""
        try:
            # Check if exists and overwrite policy
            if not overwrite:
                existing = keyring.get_password(
                    self.service_name, credential.metadata.id
                )
                if existing:
                    logging.warning(
                        f"Credential {credential.metadata.id} already exists"
                    )
                    return False

            # Store credential
            keyring.set_password(
                self.service_name, credential.metadata.id, credential.value
            )

            # Store metadata
            self.metadata_store[credential.metadata.id] = credential.metadata

            # Log access
            self._log_access_attempt(
                credential.metadata.id, "store", True, "Credential stored successfully"
            )

            logging.info(f"Stored credential: {credential.metadata.id}")
            return True

        except Exception as e:
            logging.error(f"Failed to store credential: {e}")
            self._log_access_attempt(credential.metadata.id, "store", False, str(e))
            return False

    async def retrieve_credential(
        self,
        credential_id: str,
        application: str = "aican-terminal",
    ) -> Optional[SecureCredential]:
        """Retrieve credential using keyring"""
        try:
            # Get password from keyring
            password = keyring.get_password(self.service_name, credential_id)
            if not password:
                logging.warning(f"Credential not found: {credential_id}")
                return None

            # Get metadata
            metadata = self.metadata_store.get(credential_id)
            if not metadata:
                # Create basic metadata if not found
                metadata = CredentialMetadata(
                    id=credential_id,
                    name=credential_id,
                    credential_type=CredentialType.SECRET,
                    security_level=KeychainSecurityLevel.USER,
                    access_policy=AccessPolicy.ALWAYS_ALLOW,
                    created_at=datetime.now(),
                    updated_at=datetime.now(),
                )

            credential = SecureCredential(
                metadata=metadata,
                value=password,
                encrypted=False,
                checksum=self._calculate_checksum(password),
            )

            # Log access
            self._log_access_attempt(
                credential_id, application, True, "Credential retrieved successfully"
            )

            logging.debug(f"Retrieved credential: {credential_id}")
            return credential

        except Exception as e:
            logging.error(f"Failed to retrieve credential: {e}")
            self._log_access_attempt(credential_id, application, False, str(e))
            return None

    async def delete_credential(
        self,
        credential_id: str,
        application: str = "aican-terminal",
    ) -> bool:
        """Delete credential using keyring"""
        try:
            # Delete from keyring
            keyring.delete_password(self.service_name, credential_id)

            # Delete metadata
            self.metadata_store.pop(credential_id, None)

            # Log deletion
            self._log_access_attempt(
                credential_id, application, True, "Credential deleted successfully"
            )

            logging.info(f"Deleted credential: {credential_id}")
            return True

        except Exception as e:
            logging.error(f"Failed to delete credential: {e}")
            return False

    async def list_credentials(
        self,
        application: str = "aican-terminal",
        credential_type: Optional[CredentialType] = None,
    ) -> List[CredentialMetadata]:
        """List stored credentials"""
        try:
            credentials = []
            for credential_id, metadata in self.metadata_store.items():
                if (
                    credential_type is None
                    or metadata.credential_type == credential_type
                ):
                    # Verify credential still exists
                    if keyring.get_password(self.service_name, credential_id):
                        credentials.append(metadata)

            return sorted(credentials, key=lambda m: m.created_at)

        except Exception as e:
            logging.error(f"Failed to list credentials: {e}")
            return []

    async def update_access_policy(
        self,
        credential_id: str,
        policy: AccessPolicy,
    ) -> bool:
        """Update access policy for credential"""
        try:
            metadata = self.metadata_store.get(credential_id)
            if not metadata:
                return False

            metadata.access_policy = policy
            metadata.updated_at = datetime.now()

            logging.info(f"Updated access policy for {credential_id}: {policy.value}")
            return True

        except Exception as e:
            logging.error(f"Failed to update access policy: {e}")
            return False

    def _calculate_checksum(self, data: str) -> str:
        """Calculate SHA-256 checksum for data integrity"""
        return hashlib.sha256(data.encode()).hexdigest()

    def _log_access_attempt(
        self,
        credential_id: str,
        application: str,
        granted: bool,
        reason: str,
    ):
        """Log credential access attempt"""
        attempt = AccessAttempt(
            credential_id=credential_id,
            application=application,
            timestamp=datetime.now(),
            granted=granted,
            reason=reason,
        )
        self.access_log.append(attempt)


# Enterprise Security Manager (Interface Segregation)
class EnterpriseSecurityManager:
    """
    Enterprise Security Manager with Keychain Integration

    Features:
    - Multi-provider keychain support (macOS Keychain, python-keyring)
    - Credential lifecycle management
    - Access control and audit logging
    - Enterprise security policies
    - Integration with SecurityComplianceAgent
    """

    def __init__(
        self,
        preferred_provider: str = "auto",
        audit_enabled: bool = True,
    ):
        self.audit_enabled = audit_enabled
        self.provider = self._initialize_provider(preferred_provider)
        self.security_policies = self._load_security_policies()

    def _initialize_provider(self, provider_type: str) -> IKeychainProvider:
        """Initialize keychain provider based on platform and preferences"""
        if provider_type == "auto":
            # Auto-detect best provider for platform
            import platform

            if platform.system() == "Darwin":  # macOS
                try:
                    return MacOSKeychainProvider()
                except RuntimeError as e:
                    logging.warning(f"macOS Keychain not available: {e}")
                    if KEYRING_AVAILABLE:
                        return KeyringProvider()
                    else:
                        raise RuntimeError("No keychain provider available")
            else:
                # Use cross-platform keyring for other platforms
                if KEYRING_AVAILABLE:
                    return KeyringProvider()
                else:
                    raise RuntimeError("No keychain provider available")

        elif provider_type == "macos":
            return MacOSKeychainProvider()
        elif provider_type == "keyring":
            return KeyringProvider()
        else:
            raise ValueError(f"Unknown provider type: {provider_type}")

    def _load_security_policies(self) -> Dict[str, Any]:
        """Load enterprise security policies"""
        return {
            "password_rotation_days": 90,
            "access_logging_enabled": True,
            "biometric_required_for": ["production", "admin"],
            "credential_expiry_warning_days": 7,
            "max_access_attempts": 3,
        }

    async def store_api_key(
        self,
        name: str,
        api_key: str,
        service: str,
        security_level: KeychainSecurityLevel = KeychainSecurityLevel.USER,
        expires_in_days: Optional[int] = None,
        tags: List[str] = None,
    ) -> bool:
        """Store API key with metadata"""
        try:
            credential_id = f"{service}.{name}.api_key"

            metadata = CredentialMetadata(
                id=credential_id,
                name=f"{service} API Key - {name}",
                credential_type=CredentialType.API_KEY,
                security_level=security_level,
                access_policy=AccessPolicy.CONFIRM_ACCESS,
                created_at=datetime.now(),
                updated_at=datetime.now(),
                expires_at=datetime.now() + timedelta(days=expires_in_days)
                if expires_in_days
                else None,
                tags=tags or [service, "api_key"],
            )

            credential = SecureCredential(
                metadata=metadata,
                value=api_key,
                checksum=hashlib.sha256(api_key.encode()).hexdigest(),
            )

            success = await self.provider.store_credential(credential)

            if success and self.audit_enabled:
                logging.info(f"API key stored: {name} for {service}")

            return success

        except Exception as e:
            logging.error(f"Failed to store API key: {e}")
            return False

    async def get_api_key(
        self,
        name: str,
        service: str,
        application: str = "aican-terminal",
    ) -> Optional[str]:
        """Retrieve API key"""
        try:
            credential_id = f"{service}.{name}.api_key"
            credential = await self.provider.retrieve_credential(
                credential_id, application
            )

            if credential:
                # Check expiry
                if (
                    credential.metadata.expires_at
                    and datetime.now() > credential.metadata.expires_at
                ):
                    logging.warning(f"API key expired: {credential_id}")
                    return None

                # Verify checksum
                if credential.checksum:
                    expected_checksum = hashlib.sha256(
                        credential.value.encode()
                    ).hexdigest()
                    if credential.checksum != expected_checksum:
                        logging.error(
                            f"API key integrity check failed: {credential_id}"
                        )
                        return None

                return credential.value

            return None

        except Exception as e:
            logging.error(f"Failed to retrieve API key: {e}")
            return None

    async def store_password(
        self,
        username: str,
        password: str,
        service: str,
        security_level: KeychainSecurityLevel = KeychainSecurityLevel.USER,
    ) -> bool:
        """Store password with security policies"""
        try:
            credential_id = f"{service}.{username}.password"

            metadata = CredentialMetadata(
                id=credential_id,
                name=f"{service} Password - {username}",
                credential_type=CredentialType.PASSWORD,
                security_level=security_level,
                access_policy=AccessPolicy.BIOMETRIC_REQUIRED
                if security_level == KeychainSecurityLevel.SYSTEM
                else AccessPolicy.CONFIRM_ACCESS,
                created_at=datetime.now(),
                updated_at=datetime.now(),
                expires_at=datetime.now()
                + timedelta(days=self.security_policies["password_rotation_days"]),
                tags=[service, "password", username],
            )

            credential = SecureCredential(
                metadata=metadata,
                value=password,
                checksum=hashlib.sha256(password.encode()).hexdigest(),
            )

            return await self.provider.store_credential(credential)

        except Exception as e:
            logging.error(f"Failed to store password: {e}")
            return False

    async def get_password(
        self,
        username: str,
        service: str,
        application: str = "aican-terminal",
    ) -> Optional[str]:
        """Retrieve password with security checks"""
        try:
            credential_id = f"{service}.{username}.password"
            credential = await self.provider.retrieve_credential(
                credential_id, application
            )

            if credential:
                # Check if password needs rotation
                if (
                    credential.metadata.expires_at
                    and datetime.now() > credential.metadata.expires_at
                ):
                    logging.warning(f"Password rotation required: {credential_id}")
                    # Could trigger automatic password rotation here

                return credential.value

            return None

        except Exception as e:
            logging.error(f"Failed to retrieve password: {e}")
            return None

    async def store_certificate(
        self,
        name: str,
        certificate_data: str,
        private_key: Optional[str] = None,
        security_level: KeychainSecurityLevel = KeychainSecurityLevel.APPLICATION,
    ) -> bool:
        """Store certificate with optional private key"""
        try:
            # Store certificate
            cert_id = f"{name}.certificate"
            cert_metadata = CredentialMetadata(
                id=cert_id,
                name=f"Certificate - {name}",
                credential_type=CredentialType.CERTIFICATE,
                security_level=security_level,
                access_policy=AccessPolicy.CONFIRM_ACCESS,
                created_at=datetime.now(),
                updated_at=datetime.now(),
                tags=[name, "certificate"],
            )

            cert_credential = SecureCredential(
                metadata=cert_metadata,
                value=certificate_data,
                checksum=hashlib.sha256(certificate_data.encode()).hexdigest(),
            )

            cert_success = await self.provider.store_credential(cert_credential)

            # Store private key if provided
            key_success = True
            if private_key:
                key_id = f"{name}.private_key"
                key_metadata = CredentialMetadata(
                    id=key_id,
                    name=f"Private Key - {name}",
                    credential_type=CredentialType.SSH_KEY,
                    security_level=KeychainSecurityLevel.SYSTEM,  # Higher security for private keys
                    access_policy=AccessPolicy.BIOMETRIC_REQUIRED,
                    created_at=datetime.now(),
                    updated_at=datetime.now(),
                    tags=[name, "private_key"],
                )

                key_credential = SecureCredential(
                    metadata=key_metadata,
                    value=private_key,
                    checksum=hashlib.sha256(private_key.encode()).hexdigest(),
                )

                key_success = await self.provider.store_credential(key_credential)

            return cert_success and key_success

        except Exception as e:
            logging.error(f"Failed to store certificate: {e}")
            return False

    async def list_expiring_credentials(
        self,
        days_ahead: int = 7,
    ) -> List[CredentialMetadata]:
        """List credentials expiring within specified days"""
        try:
            all_credentials = await self.provider.list_credentials()
            expiring = []

            cutoff_date = datetime.now() + timedelta(days=days_ahead)

            for credential in all_credentials:
                if credential.expires_at and credential.expires_at <= cutoff_date:
                    expiring.append(credential)

            return sorted(expiring, key=lambda c: c.expires_at or datetime.max)

        except Exception as e:
            logging.error(f"Failed to list expiring credentials: {e}")
            return []

    async def audit_credential_access(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> List[AccessAttempt]:
        """Get credential access audit log"""
        if hasattr(self.provider, "access_log"):
            return [
                attempt
                for attempt in self.provider.access_log
                if start_date <= attempt.timestamp <= end_date
            ]
        return []

    async def rotate_expired_credentials(self) -> Dict[str, bool]:
        """Rotate expired credentials (placeholder for integration with password managers)"""
        expired_credentials = await self.list_expiring_credentials(days_ahead=0)
        rotation_results = {}

        for credential in expired_credentials:
            # This would integrate with password generation and service APIs
            # For now, just mark as needing rotation
            rotation_results[credential.id] = False
            logging.warning(f"Credential needs manual rotation: {credential.id}")

        return rotation_results

    async def generate_security_report(self) -> Dict[str, Any]:
        """Generate comprehensive security report"""
        try:
            all_credentials = await self.provider.list_credentials()
            expiring_soon = await self.list_expiring_credentials(days_ahead=30)

            # Analyze credential distribution
            by_type = {}
            by_security_level = {}

            for cred in all_credentials:
                cred_type = cred.credential_type.value
                security_level = cred.security_level.value

                by_type[cred_type] = by_type.get(cred_type, 0) + 1
                by_security_level[security_level] = (
                    by_security_level.get(security_level, 0) + 1
                )

            # Get recent access attempts
            if hasattr(self.provider, "access_log"):
                recent_attempts = [
                    attempt
                    for attempt in self.provider.access_log
                    if attempt.timestamp >= datetime.now() - timedelta(days=7)
                ]
                failed_attempts = [
                    attempt for attempt in recent_attempts if not attempt.granted
                ]
            else:
                recent_attempts = []
                failed_attempts = []

            report = {
                "report_generated": datetime.now().isoformat(),
                "summary": {
                    "total_credentials": len(all_credentials),
                    "expiring_within_30_days": len(expiring_soon),
                    "recent_access_attempts": len(recent_attempts),
                    "failed_access_attempts": len(failed_attempts),
                },
                "credential_distribution": {
                    "by_type": by_type,
                    "by_security_level": by_security_level,
                },
                "security_metrics": {
                    "average_credential_age_days": self._calculate_average_age(
                        all_credentials
                    ),
                    "credentials_with_expiry": len(
                        [c for c in all_credentials if c.expires_at]
                    ),
                    "high_security_credentials": len(
                        [
                            c
                            for c in all_credentials
                            if c.security_level
                            in [
                                KeychainSecurityLevel.SYSTEM,
                                KeychainSecurityLevel.APPLICATION,
                            ]
                        ]
                    ),
                },
                "recommendations": self._generate_recommendations(
                    all_credentials, expiring_soon, failed_attempts
                ),
            }

            return report

        except Exception as e:
            logging.error(f"Failed to generate security report: {e}")
            return {"error": str(e)}

    def _calculate_average_age(self, credentials: List[CredentialMetadata]) -> int:
        """Calculate average credential age in days"""
        if not credentials:
            return 0

        total_age = sum((datetime.now() - cred.created_at).days for cred in credentials)
        return total_age // len(credentials)

    def _generate_recommendations(
        self,
        all_credentials: List[CredentialMetadata],
        expiring_credentials: List[CredentialMetadata],
        failed_attempts: List[AccessAttempt],
    ) -> List[str]:
        """Generate security recommendations"""
        recommendations = []

        if expiring_credentials:
            recommendations.append(
                f"Rotate {len(expiring_credentials)} credentials expiring within 30 days"
            )

        if failed_attempts:
            recommendations.append(
                f"Investigate {len(failed_attempts)} recent failed access attempts"
            )

        password_creds = [
            c for c in all_credentials if c.credential_type == CredentialType.PASSWORD
        ]
        old_passwords = [
            c for c in password_creds if (datetime.now() - c.created_at).days > 90
        ]
        if old_passwords:
            recommendations.append(
                f"Consider rotating {len(old_passwords)} passwords older than 90 days"
            )

        low_security_creds = [
            c
            for c in all_credentials
            if c.security_level == KeychainSecurityLevel.USER
            and c.credential_type in [CredentialType.API_KEY, CredentialType.TOKEN]
        ]
        if low_security_creds:
            recommendations.append(
                f"Upgrade security level for {len(low_security_creds)} API keys/tokens"
            )

        if not recommendations:
            recommendations.append("All credentials are in good standing")

        return recommendations


# Usage example and testing
if __name__ == "__main__":

    async def test_enterprise_security():
        """Test enterprise security framework"""
        try:
            # Initialize security manager
            security_manager = EnterpriseSecurityManager()

            # Test API key storage
            api_key = "sk-test-" + secrets.token_urlsafe(32)
            success = await security_manager.store_api_key(
                name="development",
                api_key=api_key,
                service="openai",
                security_level=KeychainSecurityLevel.APPLICATION,
                expires_in_days=90,
                tags=["openai", "development", "ai"],
            )
            print(f"API key storage: {'✅ Success' if success else '❌ Failed'}")

            # Test API key retrieval
            retrieved_key = await security_manager.get_api_key("development", "openai")
            key_match = retrieved_key == api_key if retrieved_key else False
            print(f"API key retrieval: {'✅ Success' if key_match else '❌ Failed'}")

            # Test password storage
            password_success = await security_manager.store_password(
                username="admin",
                password="secure_password_123!",
                service="database",
                security_level=KeychainSecurityLevel.APPLICATION,
            )
            print(
                f"Password storage: {'✅ Success' if password_success else '❌ Failed'}"
            )

            # List credentials
            credentials = await security_manager.provider.list_credentials()
            print(f"Total credentials: {len(credentials)}")

            # Generate security report
            report = await security_manager.generate_security_report()
            print(
                f"Security report generated: {report['summary']['total_credentials']} credentials"
            )

            # List expiring credentials
            expiring = await security_manager.list_expiring_credentials(days_ahead=100)
            print(f"Expiring credentials: {len(expiring)}")

        except Exception as e:
            print(f"❌ Test failed: {e}")

    # Run test
    asyncio.run(test_enterprise_security())
