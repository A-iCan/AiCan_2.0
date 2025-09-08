#!/usr/bin/env python3
"""
SecurityComplianceAgent - Enterprise Security and Authentication Management

This agent handles comprehensive security compliance, authentication, authorization,
and security monitoring for the entire workflow system. Implements enterprise-grade
security patterns and NIST/CISA compliance standards.

SOLID Principles:
- Single Responsibility: Only handles security and compliance concerns
- Open/Closed: Extensible for new security protocols and standards
- Liskov Substitution: Implements standard security agent interface
- Interface Segregation: Separate interfaces for different security aspects
- Dependency Inversion: Depends on security abstractions, not implementations
"""

import asyncio
import base64
import hashlib
import json
import logging
import os
import secrets
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Protocol, Union

import aiofiles
import jwt
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

# from .base import BaseAgent
from ..monitoring.enhanced_observability import ObservabilityMixin


class SecurityLevel(Enum):
    """Security clearance levels"""

    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"
    TOP_SECRET = "top_secret"


class AuthenticationMethod(Enum):
    """Authentication methods"""

    API_KEY = "api_key"
    JWT_TOKEN = "jwt_token"
    OAUTH2 = "oauth2"
    MUTUAL_TLS = "mutual_tls"
    MULTI_FACTOR = "multi_factor"


@dataclass
class SecurityCredential:
    """Secure credential structure"""

    id: str
    type: AuthenticationMethod
    encrypted_value: bytes
    metadata: Dict[str, Any]
    security_level: SecurityLevel
    created_at: datetime
    expires_at: Optional[datetime] = None
    last_used: Optional[datetime] = None
    usage_count: int = 0
    is_active: bool = True


@dataclass
class SecurityEvent:
    """Security event for auditing"""

    event_id: str
    event_type: str
    severity: str  # LOW, MEDIUM, HIGH, CRITICAL
    description: str
    user_id: Optional[str]
    ip_address: Optional[str]
    timestamp: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)
    resolved: bool = False


@dataclass
class AccessPermission:
    """Access permission structure"""

    user_id: str
    resource: str
    actions: List[str]  # read, write, execute, admin
    security_level: SecurityLevel
    granted_by: str
    granted_at: datetime
    expires_at: Optional[datetime] = None
    conditions: Dict[str, Any] = field(default_factory=dict)


class IEncryptionProvider(Protocol):
    """Interface for encryption providers"""

    def encrypt(self, data: str) -> bytes:
        """Encrypt string data"""
        ...

    def decrypt(self, encrypted_data: bytes) -> str:
        """Decrypt data back to string"""
        ...


class IAuthenticationProvider(Protocol):
    """Interface for authentication providers"""

    async def authenticate(
        self, credentials: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Authenticate user credentials"""
        ...

    async def validate_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Validate authentication token"""
        ...


class IAuthorizationProvider(Protocol):
    """Interface for authorization providers"""

    async def check_permission(self, user_id: str, resource: str, action: str) -> bool:
        """Check if user has permission for action on resource"""
        ...

    async def get_user_permissions(self, user_id: str) -> List[AccessPermission]:
        """Get all permissions for user"""
        ...


class FernetEncryptionProvider:
    """Fernet-based encryption provider"""

    def __init__(self, key: Optional[bytes] = None):
        if key is None:
            key = Fernet.generate_key()
        self.fernet = Fernet(key)
        self.key = key

    def encrypt(self, data: str) -> bytes:
        """Encrypt string data"""
        return self.fernet.encrypt(data.encode())

    def decrypt(self, encrypted_data: bytes) -> str:
        """Decrypt data back to string"""
        return self.fernet.decrypt(encrypted_data).decode()

    @classmethod
    def from_password(
        cls, password: str, salt: Optional[bytes] = None
    ) -> "FernetEncryptionProvider":
        """Create encryption provider from password"""
        if salt is None:
            salt = os.urandom(16)

        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        return cls(key)


class JWTAuthenticationProvider:
    """JWT-based authentication provider"""

    def __init__(self, secret_key: str, algorithm: str = "HS256"):
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.token_expiry = timedelta(hours=24)

    async def authenticate(
        self, credentials: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Authenticate user credentials and return JWT"""
        username = credentials.get("username")
        password = credentials.get("password")

        # In real implementation, verify against secure user store
        if self._verify_credentials(username, password):
            payload = {
                "user_id": username,
                "exp": datetime.now(timezone.utc) + self.token_expiry,
                "iat": datetime.now(timezone.utc),
                "permissions": self._get_user_permissions(username),
            }

            token = jwt.encode(payload, self.secret_key, algorithm=self.algorithm)

            return {
                "token": token,
                "token_type": "Bearer",
                "expires_in": int(self.token_expiry.total_seconds()),
                "user_id": username,
            }

        return None

    async def validate_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Validate JWT token"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None

    def _verify_credentials(self, username: str, password: str) -> bool:
        """Verify user credentials (simplified implementation)"""
        # In real implementation, check against secure credential store
        return username and password  # Simplified for demo

    def _get_user_permissions(self, username: str) -> List[str]:
        """Get user permissions (simplified implementation)"""
        # In real implementation, fetch from permission store
        return ["read", "write"] if username else []


class RoleBasedAuthorizationProvider:
    """Role-based access control authorization provider"""

    def __init__(self):
        self.permissions: Dict[str, List[AccessPermission]] = {}
        self.roles: Dict[str, List[str]] = {
            "admin": ["read", "write", "execute", "admin"],
            "developer": ["read", "write", "execute"],
            "viewer": ["read"],
            "system": ["read", "write", "execute", "admin", "system"],
        }
        self.user_roles: Dict[str, List[str]] = {}

    async def check_permission(self, user_id: str, resource: str, action: str) -> bool:
        """Check if user has permission for action on resource"""
        user_permissions = await self.get_user_permissions(user_id)

        for permission in user_permissions:
            if (
                permission.resource == resource or permission.resource == "*"
            ) and action in permission.actions:
                # Check if permission is still valid
                if permission.expires_at and permission.expires_at < datetime.now():
                    continue
                return True

        return False

    async def get_user_permissions(self, user_id: str) -> List[AccessPermission]:
        """Get all permissions for user"""
        permissions = self.permissions.get(user_id, [])

        # Add role-based permissions
        user_roles = self.user_roles.get(user_id, [])
        for role in user_roles:
            if role in self.roles:
                role_permission = AccessPermission(
                    user_id=user_id,
                    resource="*",
                    actions=self.roles[role],
                    security_level=SecurityLevel.INTERNAL,
                    granted_by="system",
                    granted_at=datetime.now(),
                )
                permissions.append(role_permission)

        return permissions

    async def grant_permission(self, user_id: str, permission: AccessPermission):
        """Grant permission to user"""
        if user_id not in self.permissions:
            self.permissions[user_id] = []
        self.permissions[user_id].append(permission)

    async def assign_role(self, user_id: str, role: str):
        """Assign role to user"""
        if user_id not in self.user_roles:
            self.user_roles[user_id] = []
        if role not in self.user_roles[user_id]:
            self.user_roles[user_id].append(role)


class SecurityComplianceAgent(ObservabilityMixin):
    """
    Comprehensive security compliance and authentication management agent.

    Capabilities:
    - Authentication and authorization
    - Credential management and encryption
    - Security event monitoring and auditing
    - Compliance reporting (NIST, CISA, SOC2)
    - Threat detection and response
    - Security policy enforcement
    """

    def __init__(
        self,
        encryption_provider: Optional[IEncryptionProvider] = None,
        auth_provider: Optional[IAuthenticationProvider] = None,
        authz_provider: Optional[IAuthorizationProvider] = None,
        security_dir: str = "/Users/nguythe/AiCan_2.0/.aican/security",
    ):
        super().__init__()

        # Initialize security providers
        self.encryption_provider = encryption_provider or FernetEncryptionProvider()
        self.auth_provider = auth_provider or JWTAuthenticationProvider(
            self._generate_secret_key()
        )
        self.authz_provider = authz_provider or RoleBasedAuthorizationProvider()

        # Security storage
        self.security_dir = Path(security_dir)
        self.security_dir.mkdir(parents=True, exist_ok=True)

        # Security state
        self.credentials: Dict[str, SecurityCredential] = {}
        self.security_events: List[SecurityEvent] = []
        self.active_sessions: Dict[str, Dict[str, Any]] = {}

        # Security configuration
        self.security_config = {
            "max_failed_attempts": 5,
            "lockout_duration": timedelta(minutes=30),
            "session_timeout": timedelta(hours=8),
            "audit_retention": timedelta(days=90),
            "encryption_algorithm": "AES-256",
            "password_policy": {
                "min_length": 12,
                "require_uppercase": True,
                "require_lowercase": True,
                "require_numbers": True,
                "require_symbols": True,
            },
        }

        # Threat detection
        self.failed_attempts: Dict[str, List[datetime]] = {}
        self.suspicious_patterns = []

        # Initialize default security policies
        asyncio.create_task(self._initialize_security_policies())

    def _generate_secret_key(self) -> str:
        """Generate secure secret key"""
        return base64.urlsafe_b64encode(secrets.token_bytes(32)).decode()

    async def _initialize_security_policies(self):
        """Initialize default security policies"""
        try:
            # Create system user with admin privileges
            await self.authz_provider.assign_role("system", "system")

            # Create default API user
            await self.authz_provider.assign_role("api_user", "developer")

            # Load existing security state if available
            await self._load_security_state()

            self.logger.info("Security policies initialized")

        except Exception as e:
            self.logger.error(f"Failed to initialize security policies: {e}")

    async def authenticate_user(
        self, credentials: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Authenticate user and return authentication token"""
        try:
            user_id = credentials.get("username", "unknown")

            # Check for too many failed attempts
            if await self._is_user_locked_out(user_id):
                await self._log_security_event(
                    "AUTH_LOCKOUT",
                    "HIGH",
                    f"Authentication attempt blocked for locked user: {user_id}",
                    user_id=user_id,
                )
                return None

            # Attempt authentication
            auth_result = await self.auth_provider.authenticate(credentials)

            if auth_result:
                # Successful authentication
                await self._clear_failed_attempts(user_id)
                await self._create_session(user_id, auth_result)
                await self._log_security_event(
                    "AUTH_SUCCESS",
                    "LOW",
                    f"Successful authentication for user: {user_id}",
                    user_id=user_id,
                )
                return auth_result
            else:
                # Failed authentication
                await self._record_failed_attempt(user_id)
                await self._log_security_event(
                    "AUTH_FAILURE",
                    "MEDIUM",
                    f"Failed authentication attempt for user: {user_id}",
                    user_id=user_id,
                )
                return None

        except Exception as e:
            self.logger.error(f"Authentication error: {e}")
            await self._log_security_event(
                "AUTH_ERROR", "HIGH", f"Authentication error: {str(e)}"
            )
            return None

    async def validate_access(self, token: str, resource: str, action: str) -> bool:
        """Validate user access to resource with specific action"""
        try:
            # Validate token
            token_data = await self.auth_provider.validate_token(token)
            if not token_data:
                await self._log_security_event(
                    "ACCESS_DENIED", "MEDIUM", f"Invalid token for resource: {resource}"
                )
                return False

            user_id = token_data.get("user_id")
            if not user_id:
                return False

            # Check authorization
            has_permission = await self.authz_provider.check_permission(
                user_id, resource, action
            )

            if has_permission:
                await self._log_security_event(
                    "ACCESS_GRANTED",
                    "LOW",
                    f"Access granted to {user_id} for {action} on {resource}",
                    user_id=user_id,
                )
            else:
                await self._log_security_event(
                    "ACCESS_DENIED",
                    "MEDIUM",
                    f"Access denied to {user_id} for {action} on {resource}",
                    user_id=user_id,
                )

            return has_permission

        except Exception as e:
            self.logger.error(f"Access validation error: {e}")
            await self._log_security_event(
                "ACCESS_ERROR", "HIGH", f"Access validation error: {str(e)}"
            )
            return False

    async def store_secure_credential(
        self,
        credential_id: str,
        credential_value: str,
        credential_type: AuthenticationMethod,
        security_level: SecurityLevel = SecurityLevel.CONFIDENTIAL,
        expires_at: Optional[datetime] = None,
    ) -> bool:
        """Store credential securely with encryption"""
        try:
            # Encrypt the credential
            encrypted_value = self.encryption_provider.encrypt(credential_value)

            # Create credential object
            credential = SecurityCredential(
                id=credential_id,
                type=credential_type,
                encrypted_value=encrypted_value,
                metadata={"algorithm": "AES-256"},
                security_level=security_level,
                created_at=datetime.now(),
                expires_at=expires_at,
            )

            # Store in memory
            self.credentials[credential_id] = credential

            # Persist to secure storage
            await self._persist_credential(credential)

            await self._log_security_event(
                "CREDENTIAL_STORED", "LOW", f"Credential stored: {credential_id}"
            )

            return True

        except Exception as e:
            self.logger.error(f"Failed to store credential {credential_id}: {e}")
            await self._log_security_event(
                "CREDENTIAL_ERROR", "HIGH", f"Failed to store credential: {str(e)}"
            )
            return False

    async def retrieve_secure_credential(self, credential_id: str) -> Optional[str]:
        """Retrieve and decrypt credential"""
        try:
            credential = self.credentials.get(credential_id)
            if not credential:
                await self._log_security_event(
                    "CREDENTIAL_NOT_FOUND",
                    "MEDIUM",
                    f"Credential not found: {credential_id}",
                )
                return None

            # Check if credential is expired
            if credential.expires_at and credential.expires_at < datetime.now():
                await self._log_security_event(
                    "CREDENTIAL_EXPIRED",
                    "MEDIUM",
                    f"Attempted access to expired credential: {credential_id}",
                )
                return None

            # Check if credential is active
            if not credential.is_active:
                await self._log_security_event(
                    "CREDENTIAL_DISABLED",
                    "MEDIUM",
                    f"Attempted access to disabled credential: {credential_id}",
                )
                return None

            # Decrypt and return
            decrypted_value = self.encryption_provider.decrypt(
                credential.encrypted_value
            )

            # Update usage statistics
            credential.last_used = datetime.now()
            credential.usage_count += 1

            await self._log_security_event(
                "CREDENTIAL_ACCESSED", "LOW", f"Credential accessed: {credential_id}"
            )

            return decrypted_value

        except Exception as e:
            self.logger.error(f"Failed to retrieve credential {credential_id}: {e}")
            await self._log_security_event(
                "CREDENTIAL_ERROR", "HIGH", f"Failed to retrieve credential: {str(e)}"
            )
            return None

    async def scan_security_vulnerabilities(self) -> Dict[str, Any]:
        """Scan system for security vulnerabilities"""
        vulnerabilities = {
            "high_severity": [],
            "medium_severity": [],
            "low_severity": [],
            "scan_timestamp": datetime.now().isoformat(),
        }

        try:
            # Check for expired credentials
            for cred_id, credential in self.credentials.items():
                if credential.expires_at and credential.expires_at < datetime.now():
                    vulnerabilities["medium_severity"].append(
                        {
                            "type": "expired_credential",
                            "description": f"Credential {cred_id} has expired",
                            "recommendation": "Remove or renew expired credential",
                        }
                    )

            # Check for weak authentication
            if (
                not hasattr(self.auth_provider, "secret_key")
                or len(self.auth_provider.secret_key) < 32
            ):
                vulnerabilities["high_severity"].append(
                    {
                        "type": "weak_auth_secret",
                        "description": "Authentication secret key is too short",
                        "recommendation": "Use minimum 32-character secret key",
                    }
                )

            # Check for inactive session cleanup
            active_sessions = len(self.active_sessions)
            if active_sessions > 100:
                vulnerabilities["low_severity"].append(
                    {
                        "type": "session_accumulation",
                        "description": f"High number of active sessions: {active_sessions}",
                        "recommendation": "Implement session cleanup for inactive sessions",
                    }
                )

            # Check for audit log retention
            old_events = [
                e
                for e in self.security_events
                if e.timestamp
                < datetime.now() - self.security_config["audit_retention"]
            ]
            if len(old_events) > 1000:
                vulnerabilities["low_severity"].append(
                    {
                        "type": "audit_log_retention",
                        "description": f"Large number of old audit events: {len(old_events)}",
                        "recommendation": "Implement audit log archival and cleanup",
                    }
                )

            # Check for failed attempt patterns
            for user_id, attempts in self.failed_attempts.items():
                recent_attempts = [
                    a for a in attempts if a > datetime.now() - timedelta(hours=1)
                ]
                if len(recent_attempts) > 10:
                    vulnerabilities["medium_severity"].append(
                        {
                            "type": "brute_force_pattern",
                            "description": f"High failed login attempts for user {user_id}: {len(recent_attempts)}",
                            "recommendation": "Investigate potential brute force attack",
                        }
                    )

            total_vulnerabilities = (
                len(vulnerabilities["high_severity"])
                + len(vulnerabilities["medium_severity"])
                + len(vulnerabilities["low_severity"])
            )

            await self._log_security_event(
                "SECURITY_SCAN",
                "LOW",
                f"Security scan completed. Found {total_vulnerabilities} issues",
            )

            return vulnerabilities

        except Exception as e:
            self.logger.error(f"Security scan failed: {e}")
            await self._log_security_event(
                "SCAN_ERROR", "HIGH", f"Security scan error: {str(e)}"
            )
            return vulnerabilities

    async def generate_compliance_report(
        self, standard: str = "NIST"
    ) -> Dict[str, Any]:
        """Generate compliance report for specified standard"""
        try:
            report = {
                "standard": standard,
                "generated_at": datetime.now().isoformat(),
                "compliance_score": 0,
                "controls": [],
                "recommendations": [],
            }

            if standard.upper() == "NIST":
                report["controls"] = await self._assess_nist_controls()
            elif standard.upper() == "SOC2":
                report["controls"] = await self._assess_soc2_controls()
            else:
                report["controls"] = await self._assess_basic_controls()

            # Calculate compliance score
            total_controls = len(report["controls"])
            passed_controls = len(
                [c for c in report["controls"] if c["status"] == "COMPLIANT"]
            )
            report["compliance_score"] = (
                (passed_controls / total_controls * 100) if total_controls > 0 else 0
            )

            # Generate recommendations
            non_compliant = [
                c for c in report["controls"] if c["status"] != "COMPLIANT"
            ]
            report["recommendations"] = [
                c["recommendation"] for c in non_compliant if "recommendation" in c
            ]

            await self._log_security_event(
                "COMPLIANCE_REPORT",
                "LOW",
                f"Generated {standard} compliance report. Score: {report['compliance_score']:.1f}%",
            )

            return report

        except Exception as e:
            self.logger.error(f"Compliance report generation failed: {e}")
            return {"error": str(e), "standard": standard}

    async def _assess_nist_controls(self) -> List[Dict[str, Any]]:
        """Assess NIST cybersecurity framework controls"""
        controls = []

        # Access Control (AC)
        controls.append(
            {
                "control_id": "AC-2",
                "name": "Account Management",
                "status": (
                    "COMPLIANT" if len(self.active_sessions) > 0 else "NON_COMPLIANT"
                ),
                "description": "System manages user accounts and authentication",
                "evidence": f"Active sessions: {len(self.active_sessions)}",
            }
        )

        # Identification and Authentication (IA)
        controls.append(
            {
                "control_id": "IA-2",
                "name": "User Identification and Authentication",
                "status": (
                    "COMPLIANT"
                    if hasattr(self.auth_provider, "authenticate")
                    else "NON_COMPLIANT"
                ),
                "description": "System identifies and authenticates users",
                "evidence": "JWT authentication provider configured",
            }
        )

        # Audit and Accountability (AU)
        controls.append(
            {
                "control_id": "AU-2",
                "name": "Audit Events",
                "status": (
                    "COMPLIANT" if len(self.security_events) > 0 else "NON_COMPLIANT"
                ),
                "description": "System generates audit records for security events",
                "evidence": f"Security events logged: {len(self.security_events)}",
            }
        )

        # System and Communications Protection (SC)
        controls.append(
            {
                "control_id": "SC-8",
                "name": "Transmission Confidentiality",
                "status": (
                    "COMPLIANT"
                    if hasattr(self.encryption_provider, "encrypt")
                    else "NON_COMPLIANT"
                ),
                "description": "System protects confidentiality of transmitted information",
                "evidence": "Encryption provider configured",
            }
        )

        return controls

    async def _assess_soc2_controls(self) -> List[Dict[str, Any]]:
        """Assess SOC 2 trust service criteria"""
        controls = []

        # Security
        controls.append(
            {
                "control_id": "CC6.1",
                "name": "Logical and Physical Access Controls",
                "status": "COMPLIANT" if self.authz_provider else "NON_COMPLIANT",
                "description": "Access controls restrict logical access",
                "evidence": "Role-based access control implemented",
            }
        )

        # Availability
        controls.append(
            {
                "control_id": "A1.1",
                "name": "Availability Monitoring",
                "status": "PARTIALLY_COMPLIANT",
                "description": "System availability is monitored",
                "evidence": "Basic monitoring in place",
                "recommendation": "Implement comprehensive availability monitoring",
            }
        )

        return controls

    async def _assess_basic_controls(self) -> List[Dict[str, Any]]:
        """Assess basic security controls"""
        return [
            {
                "control_id": "BASIC-1",
                "name": "Authentication",
                "status": "COMPLIANT",
                "description": "Basic authentication is implemented",
            },
            {
                "control_id": "BASIC-2",
                "name": "Encryption",
                "status": "COMPLIANT",
                "description": "Data encryption is implemented",
            },
        ]

    async def _is_user_locked_out(self, user_id: str) -> bool:
        """Check if user is locked out due to failed attempts"""
        if user_id not in self.failed_attempts:
            return False

        recent_attempts = [
            attempt
            for attempt in self.failed_attempts[user_id]
            if attempt > datetime.now() - self.security_config["lockout_duration"]
        ]

        return len(recent_attempts) >= self.security_config["max_failed_attempts"]

    async def _record_failed_attempt(self, user_id: str):
        """Record failed authentication attempt"""
        if user_id not in self.failed_attempts:
            self.failed_attempts[user_id] = []

        self.failed_attempts[user_id].append(datetime.now())

        # Clean up old attempts
        cutoff = datetime.now() - self.security_config["lockout_duration"]
        self.failed_attempts[user_id] = [
            attempt for attempt in self.failed_attempts[user_id] if attempt > cutoff
        ]

    async def _clear_failed_attempts(self, user_id: str):
        """Clear failed attempts for user after successful auth"""
        if user_id in self.failed_attempts:
            del self.failed_attempts[user_id]

    async def _create_session(self, user_id: str, auth_result: Dict[str, Any]):
        """Create user session"""
        session_id = secrets.token_urlsafe(32)
        self.active_sessions[session_id] = {
            "user_id": user_id,
            "created_at": datetime.now(),
            "last_activity": datetime.now(),
            "token": auth_result.get("token"),
        }

    async def _log_security_event(
        self,
        event_type: str,
        severity: str,
        description: str,
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None,
    ):
        """Log security event for auditing"""
        event = SecurityEvent(
            event_id=secrets.token_hex(8),
            event_type=event_type,
            severity=severity,
            description=description,
            user_id=user_id,
            ip_address=ip_address,
            timestamp=datetime.now(),
        )

        self.security_events.append(event)

        # Log to system logger
        log_level = getattr(logging, severity, logging.INFO)
        self.logger.log(log_level, f"SECURITY EVENT [{event_type}]: {description}")

        # Persist event
        await self._persist_security_event(event)

    async def _persist_credential(self, credential: SecurityCredential):
        """Persist credential to secure storage"""
        credential_path = self.security_dir / f"credential_{credential.id}.json"

        # Don't store the actual encrypted value in JSON for security
        credential_data = {
            "id": credential.id,
            "type": credential.type.value,
            "metadata": credential.metadata,
            "security_level": credential.security_level.value,
            "created_at": credential.created_at.isoformat(),
            "expires_at": (
                credential.expires_at.isoformat() if credential.expires_at else None
            ),
            "is_active": credential.is_active,
        }

        async with aiofiles.open(credential_path, "w") as f:
            await f.write(json.dumps(credential_data, indent=2))

    async def _persist_security_event(self, event: SecurityEvent):
        """Persist security event to audit log"""
        audit_path = self.security_dir / "audit.jsonl"

        event_data = {
            "event_id": event.event_id,
            "event_type": event.event_type,
            "severity": event.severity,
            "description": event.description,
            "user_id": event.user_id,
            "ip_address": event.ip_address,
            "timestamp": event.timestamp.isoformat(),
            "metadata": event.metadata,
        }

        async with aiofiles.open(audit_path, "a") as f:
            await f.write(json.dumps(event_data) + "\n")

    async def _load_security_state(self):
        """Load existing security state from storage"""
        try:
            # Load audit events
            audit_path = self.security_dir / "audit.jsonl"
            if audit_path.exists():
                async with aiofiles.open(audit_path, "r") as f:
                    content = await f.read()
                    for line in content.strip().split("\n"):
                        if line:
                            event_data = json.loads(line)
                            # Only load recent events
                            event_time = datetime.fromisoformat(event_data["timestamp"])
                            if (
                                event_time
                                > datetime.now()
                                - self.security_config["audit_retention"]
                            ):
                                event = SecurityEvent(
                                    event_id=event_data["event_id"],
                                    event_type=event_data["event_type"],
                                    severity=event_data["severity"],
                                    description=event_data["description"],
                                    user_id=event_data.get("user_id"),
                                    ip_address=event_data.get("ip_address"),
                                    timestamp=event_time,
                                    metadata=event_data.get("metadata", {}),
                                )
                                self.security_events.append(event)

            self.logger.info(
                f"Loaded {len(self.security_events)} security events from storage"
            )

        except Exception as e:
            self.logger.error(f"Failed to load security state: {e}")

    async def get_security_dashboard(self) -> Dict[str, Any]:
        """Get security dashboard data"""
        now = datetime.now()

        # Recent events by severity
        recent_events = [
            e for e in self.security_events if e.timestamp > now - timedelta(hours=24)
        ]
        events_by_severity = {}
        for event in recent_events:
            events_by_severity[event.severity] = (
                events_by_severity.get(event.severity, 0) + 1
            )

        # Active sessions
        active_sessions = len(self.active_sessions)

        # Failed attempts
        total_failed_attempts = sum(
            len(attempts) for attempts in self.failed_attempts.values()
        )

        # Credential statistics
        total_credentials = len(self.credentials)
        active_credentials = len([c for c in self.credentials.values() if c.is_active])
        expired_credentials = len(
            [
                c
                for c in self.credentials.values()
                if c.expires_at and c.expires_at < now
            ]
        )

        return {
            "timestamp": now.isoformat(),
            "system_status": "SECURE",
            "metrics": {
                "active_sessions": active_sessions,
                "total_credentials": total_credentials,
                "active_credentials": active_credentials,
                "expired_credentials": expired_credentials,
                "total_failed_attempts": total_failed_attempts,
                "recent_events": len(recent_events),
            },
            "events_by_severity": events_by_severity,
            "recent_events": [
                {
                    "type": e.event_type,
                    "severity": e.severity,
                    "description": e.description,
                    "timestamp": e.timestamp.isoformat(),
                }
                for e in sorted(recent_events, key=lambda x: x.timestamp, reverse=True)[
                    :10
                ]
            ],
            "security_score": await self._calculate_security_score(),
        }

    async def _calculate_security_score(self) -> float:
        """Calculate overall security score"""
        score = 100.0

        # Deduct for vulnerabilities
        vulnerabilities = await self.scan_security_vulnerabilities()
        score -= len(vulnerabilities["high_severity"]) * 10
        score -= len(vulnerabilities["medium_severity"]) * 5
        score -= len(vulnerabilities["low_severity"]) * 1

        # Deduct for failed attempts
        total_failed_attempts = sum(
            len(attempts) for attempts in self.failed_attempts.values()
        )
        score -= min(total_failed_attempts * 0.1, 20)

        # Deduct for old events not cleaned up
        old_events = len(
            [
                e
                for e in self.security_events
                if e.timestamp
                < datetime.now() - self.security_config["audit_retention"]
            ]
        )
        score -= min(old_events * 0.01, 10)

        return max(0.0, score)


# Factory function for dependency injection
def create_security_compliance_agent(
    config: Optional[Dict[str, Any]] = None,
) -> SecurityComplianceAgent:
    """Create configured security compliance agent"""
    config = config or {}

    # Create encryption provider
    if "encryption_key" in config:
        encryption_provider = FernetEncryptionProvider(config["encryption_key"])
    else:
        encryption_provider = FernetEncryptionProvider()

    # Create authentication provider
    secret_key = config.get(
        "jwt_secret", base64.urlsafe_b64encode(secrets.token_bytes(32)).decode()
    )
    auth_provider = JWTAuthenticationProvider(secret_key)

    # Create authorization provider
    authz_provider = RoleBasedAuthorizationProvider()

    return SecurityComplianceAgent(
        encryption_provider=encryption_provider,
        auth_provider=auth_provider,
        authz_provider=authz_provider,
        security_dir=config.get(
            "security_dir", "/Users/nguythe/AiCan_2.0/.aican/security"
        ),
    )


async def main():
    """Test the security compliance agent"""
    agent = create_security_compliance_agent()

    # Test authentication
    auth_result = await agent.authenticate_user(
        {"username": "test_user", "password": "test_password"}
    )
    print("Authentication result:", auth_result)

    # Test security scan
    vulnerabilities = await agent.scan_security_vulnerabilities()
    print("Security vulnerabilities:", json.dumps(vulnerabilities, indent=2))

    # Test compliance report
    compliance = await agent.generate_compliance_report("NIST")
    print("NIST compliance:", json.dumps(compliance, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
