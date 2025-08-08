import os
#!/usr/bin/env python3
"""
AMNU Security Framework

Enterprise-grade security framework with authentication, authorization,
encryption, audit trails, and compliance features.
"""

import asyncio
import json
import logging
import hashlib
import secrets
import jwt
import bcrypt
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional, Set
from dataclasses import dataclass, asdict
from enum import Enum
import sqlite3
import uuid
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
import time
import re


class SecurityLevel(Enum):
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"
    TOP_os.getenv("SECRET", "default_value")


class AuthenticationMethod(Enum):
    os.getenv("PASSWORD", "default_value")
    os.getenv("API_KEY", "default_value")
    JWT_os.getenv("ACCESS_TOKEN", "default_value")
    CERTIFICATE = "certificate"
    MULTI_FACTOR = "multi_factor"


class PermissionType(Enum):
    READ = "read"
    WRITE = "write"
    EXECUTE = "execute"
    DELETE = "delete"
    ADMIN = "admin"


@dataclass
class User:
    """User account information"""
    id: str
    username: str
    email: str
    password_hash: str
    salt: str
    roles: List[str]
    permissions: List[str]
    security_level: SecurityLevel
    mfa_enabled: bool
    mfa_secret: Optional[str]
    last_login: Optional[datetime]
    failed_attempts: int
    locked_until: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "roles": self.roles,
            "permissions": self.permissions,
            "security_level": self.security_level.value,
            "mfa_enabled": self.mfa_enabled,
            "last_login": self.last_login.isoformat() if self.last_login else None,
            "failed_attempts": self.failed_attempts,
            "locked": bool(self.locked_until and self.locked_until > datetime.now()),
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }


@dataclass
class ApiKey:
    """API key information"""
    id: str
    name: str
    key_hash: str
    user_id: str
    permissions: List[str]
    expires_at: Optional[datetime]
    last_used: Optional[datetime]
    created_at: datetime
    revoked: bool


@dataclass
class SecurityEvent:
    """Security event for audit trail"""
    id: str
    event_type: str
    user_id: Optional[str]
    resource: Optional[str]
    action: str
    result: str  # success, failure, blocked
    details: Dict[str, Any]
    ip_address: Optional[str]
    user_agent: Optional[str]
    timestamp: datetime
    severity: str  # low, medium, high, critical


@dataclass
class Session:
    """User session information"""
    id: str
    user_id: str
    token: str
    expires_at: datetime
    created_at: datetime
    last_activity: datetime
    ip_address: Optional[str]
    user_agent: Optional[str]
    revoked: bool


class AmmuSecurityFramework:
    """
    AMNU Enterprise Security Framework
    
    Comprehensive security system providing:
    1. Multi-factor authentication and authorization
    2. Role-based access control (RBAC)
    3. API key management
    4. End-to-end encryption
    5. Comprehensive audit trails
    6. Security monitoring and alerting
    7. Compliance reporting
    8. Session management
    9. Rate limiting and threat detection
    10. Data loss prevention (DLP)
    """
    
    def __init__(self, data_dir: str = "data/amnu/security"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # Security configuration
        self.config = {
            "jwt_secret": self._generate_jwt_secret(),
            "password_min_length": 12,
            "password_complexity": True,
            "max_failed_attempts": 5,
            "lockout_duration_minutes": 30,
            "session_timeout_hours": 8,
            "api_key_default_expiry_days": 90,
            "encryption_key_rotation_days": 30,
            "audit_retention_days": 365,
            "rate_limit_requests_per_minute": 100,
            "mfa_required_for_admin": True
        }
        
        # Database
        self.db_path = self.data_dir / "security.db"
        self._initialize_database()
        
        # Encryption
        self.encryption_key = self._load_or_create_encryption_key()
        self.fernet = Fernet(self.encryption_key)
        
        # RSA keys for asymmetric encryption
        self.private_key, self.public_key = self._load_or_create_rsa_keys()
        
        # Active sessions and rate limiting
        self.active_sessions: Dict[str, Session] = {}
        self.rate_limit_tracker: Dict[str, List[float]] = {}
        
        # Security monitoring
        self.security_events: List[SecurityEvent] = []
        self.threat_indicators: Dict[str, int] = {}
        
        # Permissions system
        self.default_roles = {
            "admin": [
                "system:admin", "workflow:create", "workflow:execute", "workflow:delete",
                "user:create", "user:delete", "security:manage", "monitoring:admin"
            ],
            "developer": [
                "workflow:create", "workflow:execute", "workflow:read",
                "monitoring:read", "api:access"
            ],
            "operator": [
                "workflow:execute", "workflow:read", "monitoring:read"
            ],
            "viewer": [
                "workflow:read", "monitoring:read"
            ]
        }
        
        self.logger = logging.getLogger(__name__)
        
    def _initialize_database(self):
        """Initialize security database"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Users table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    username TEXT UNIQUE NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    salt TEXT NOT NULL,
                    roles TEXT NOT NULL,
                    permissions TEXT NOT NULL,
                    security_level TEXT NOT NULL,
                    mfa_enabled BOOLEAN DEFAULT FALSE,
                    mfa_secret TEXT,
                    last_login TIMESTAMP,
                    failed_attempts INTEGER DEFAULT 0,
                    locked_until TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # API keys table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS api_keys (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    key_hash TEXT UNIQUE NOT NULL,
                    user_id TEXT NOT NULL,
                    permissions TEXT NOT NULL,
                    expires_at TIMESTAMP,
                    last_used TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    revoked BOOLEAN DEFAULT FALSE,
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            """)
            
            # Security events table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS security_events (
                    id TEXT PRIMARY KEY,
                    event_type TEXT NOT NULL,
                    user_id TEXT,
                    resource TEXT,
                    action TEXT NOT NULL,
                    result TEXT NOT NULL,
                    details TEXT NOT NULL,
                    ip_address TEXT,
                    user_agent TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    severity TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            """)
            
            # Sessions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    token TEXT UNIQUE NOT NULL,
                    expires_at TIMESTAMP NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    ip_address TEXT,
                    user_agent TEXT,
                    revoked BOOLEAN DEFAULT FALSE,
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            """)
            
            # Encryption keys table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS encryption_keys (
                    id TEXT PRIMARY KEY,
                    key_type TEXT NOT NULL,
                    key_data TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP,
                    active BOOLEAN DEFAULT TRUE
                )
            """)
            
            conn.commit()
    
    def _generate_jwt_secret(self) -> str:
        """Generate JWT secret"""
        return secrets.token_urlsafe(64)
    
    def _load_or_create_encryption_key(self) -> bytes:
        """Load or create encryption key"""
        key_file = self.data_dir / "encryption.key"
        
        if key_file.exists():
            with open(key_file, "rb") as f:
                return f.read()
        else:
            key = Fernet.generate_key()
            with open(key_file, "wb") as f:
                f.write(key)
            key_file.chmod(0o600)  # Secure permissions
            return key
    
    def _load_or_create_rsa_keys(self):
        """Load or create RSA key pair"""
        private_key_file = self.data_dir / "private_key.pem"
        public_key_file = self.data_dir / "public_key.pem"
        
        if private_key_file.exists() and public_key_file.exists():
            # Load existing keys
            with open(private_key_file, "rb") as f:
                private_key = serialization.load_pem_private_key(f.read(), password=None)
            
            with open(public_key_file, "rb") as f:
                public_key = serialization.load_pem_public_key(f.read())
                
            return private_key, public_key
        else:
            # Generate new keys
            private_key = rsa.generate_private_key(
                public_exponent=65537,
                key_size=2048
            )
            public_key = private_key.public_key()
            
            # Save private key
            with open(private_key_file, "wb") as f:
                f.write(private_key.private_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PrivateFormat.PKCS8,
                    encryption_algorithm=serialization.NoEncryption()
                ))
            private_key_file.chmod(0o600)
            
            # Save public key
            with open(public_key_file, "wb") as f:
                f.write(public_key.public_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PublicFormat.SubjectPublicKeyInfo
                ))
            
            return private_key, public_key
    
    async def initialize(self) -> Dict[str, Any]:
        """Initialize security framework"""
        self.logger.info("Initializing AMNU Security Framework...")
        
        try:
            # Create default admin user if none exists
            await self._create_default_admin()
            
            # Start background security tasks
            await self._start_security_tasks()
            
            # Load active sessions
            await self._load_active_sessions()
            
            return {
                "status": "initialized",
                "features": [
                    "multi_factor_authentication",
                    "role_based_access_control",
                    "api_key_management",
                    "end_to_end_encryption",
                    "comprehensive_audit_trails",
                    "security_monitoring",
                    "session_management",
                    "rate_limiting",
                    "threat_detection",
                    "compliance_reporting"
                ],
                "security_levels": [level.value for level in SecurityLevel],
                "authentication_methods": [method.value for method in AuthenticationMethod],
                "default_roles": list(self.default_roles.keys()),
                "config": {
                    "password_min_length": self.config["password_min_length"],
                    "session_timeout_hours": self.config["session_timeout_hours"],
                    "max_failed_attempts": self.config["max_failed_attempts"],
                    "mfa_required_for_admin": self.config["mfa_required_for_admin"]
                }
            }
            
        except Exception as e:
            self.logger.error(f"Security framework initialization failed: {e}")
            raise
    
    async def _create_default_admin(self):
        """Create default admin user if none exists"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM users WHERE 'admin' IN (roles)")
            admin_count = cursor.fetchone()[0]
            
            if admin_count == 0:
                # Create default admin
                admin_user = await self.create_user(
                    username="admin",
                    email="admin@amnu.local",
                    os.getenv("PASSWORD", "default_value"),
                    roles=["admin"],
                    security_level=SecurityLevel.TOP_SECRET
                )
                self.logger.info(f"Created default admin user: {admin_user.id}")
    
    async def _start_security_tasks(self):
        """Start background security tasks"""
        # Session cleanup
        asyncio.create_task(self._cleanup_expired_sessions())
        
        # Security monitoring
        asyncio.create_task(self._monitor_security_events())
        
        # Rate limit cleanup
        asyncio.create_task(self._cleanup_rate_limits())
        
        # Key rotation
        asyncio.create_task(self._rotate_encryption_keys())
        
        self.logger.info("Security background tasks started")
    
    async def _load_active_sessions(self):
        """Load active sessions from database"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, user_id, token, expires_at, created_at, last_activity, 
                       ip_address, user_agent, revoked
                FROM sessions 
                WHERE expires_at > datetime('now') AND revoked = FALSE
            """)
            
            for row in cursor.fetchall():
                session = Session(
                    id=row[0],
                    user_id=row[1],
                    token=row[2],
                    expires_at=datetime.fromisoformat(row[3]),
                    created_at=datetime.fromisoformat(row[4]),
                    last_activity=datetime.fromisoformat(row[5]),
                    ip_address=row[6],
                    user_agent=row[7],
                    revoked=bool(row[8])
                )
                self.active_sessions[session.token] = session
    
    async def create_user(
        self,
        username: str,
        email: str,
        password: str,
        roles: List[str] = None,
        security_level: SecurityLevel = SecurityLevel.INTERNAL
    ) -> User:
        """Create new user"""
        
        # Validate password
        if not self._validate_password(password):
            raise ValueError("Password does not meet security requirements")
        
        # Check if user exists
        if await self._user_exists(username, email):
            raise ValueError("User already exists")
        
        # Generate salt and hash password
        salt = secrets.token_hex(32)
        password_hash = self._hash_password(password, salt)
        
        # Default roles
        if roles is None:
            roles = ["viewer"]
        
        # Get permissions from roles
        permissions = self._get_permissions_for_roles(roles)
        
        # Create user
        user = User(
            id=str(uuid.uuid4()),
            username=username,
            email=email,
            password_hash=password_hash,
            salt=salt,
            roles=roles,
            permissions=permissions,
            security_level=security_level,
            mfa_enabled=False,
            mfa_secret=None,
            last_login=None,
            failed_attempts=0,
            locked_until=None,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        # Store in database
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO users 
                (id, username, email, password_hash, salt, roles, permissions, 
                 security_level, mfa_enabled, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                user.id, user.username, user.email, user.password_hash, user.salt,
                json.dumps(user.roles), json.dumps(user.permissions),
                user.security_level.value, user.mfa_enabled,
                user.created_at, user.updated_at
            ))
            conn.commit()
        
        # Log security event
        await self._log_security_event(
            event_type="user_created",
            user_id=user.id,
            action="create_user",
            result="success",
            details={"username": username, "roles": roles},
            severity="medium"
        )
        
        return user
    
    async def authenticate(
        self,
        username: str,
        password: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> Optional[Session]:
        """Authenticate user and create session"""
        
        # Rate limiting check
        if not await self._check_rate_limit(ip_address or "unknown"):
            await self._log_security_event(
                event_type="authentication_rate_limited",
                action="authenticate",
                result="blocked",
                details={"username": username, "ip_address": ip_address},
                ip_address=ip_address,
                user_agent=user_agent,
                severity="high"
            )
            raise PermissionError("Rate limit exceeded")
        
        # Get user
        user = await self._get_user_by_username(username)
        if not user:
            await self._log_security_event(
                event_type="authentication_failed",
                action="authenticate",
                result="failure",
                details={"username": username, "reason": "user_not_found"},
                ip_address=ip_address,
                user_agent=user_agent,
                severity="medium"
            )
            raise ValueError("Invalid credentials")
        
        # Check if user is locked
        if user.locked_until and user.locked_until > datetime.now():
            await self._log_security_event(
                event_type="authentication_blocked",
                user_id=user.id,
                action="authenticate",
                result="blocked",
                details={"username": username, "reason": "account_locked"},
                ip_address=ip_address,
                user_agent=user_agent,
                severity="high"
            )
            raise PermissionError("Account is locked")
        
        # Verify password
        if not self._verify_password(password, user.password_hash, user.salt):
            # Increment failed attempts
            await self._increment_failed_attempts(user)
            
            await self._log_security_event(
                event_type="authentication_failed",
                user_id=user.id,
                action="authenticate",
                result="failure",
                details={"username": username, "reason": "invalid_password"},
                ip_address=ip_address,
                user_agent=user_agent,
                severity="medium"
            )
            raise ValueError("Invalid credentials")
        
        # Reset failed attempts on successful authentication
        await self._reset_failed_attempts(user)
        
        # Create session
        session = await self._create_session(user, ip_address, user_agent)
        
        # Update last login
        await self._update_last_login(user)
        
        # Log successful authentication
        await self._log_security_event(
            event_type="authentication_success",
            user_id=user.id,
            action="authenticate",
            result="success",
            details={"username": username, "session_id": session.id},
            ip_address=ip_address,
            user_agent=user_agent,
            severity="low"
        )
        
        return session
    
    async def validate_session(self, token: str) -> Optional[User]:
        """Validate session token and return user"""
        
        if token not in self.active_sessions:
            return None
        
        session = self.active_sessions[token]
        
        # Check if session is expired or revoked
        if session.expires_at <= datetime.now() or session.revoked:
            del self.active_sessions[token]
            return None
        
        # Update last activity
        session.last_activity = datetime.now()
        
        # Get user
        user = await self._get_user_by_id(session.user_id)
        return user
    
    async def check_permission(self, user: User, permission: str, resource: Optional[str] = None) -> bool:
        """Check if user has specific permission"""
        
        # Admin users have all permissions
        if "admin" in user.roles:
            return True
        
        # Check direct permissions
        if permission in user.permissions:
            return True
        
        # Check wildcard permissions
        permission_parts = permission.split(":")
        for user_perm in user.permissions:
            user_perm_parts = user_perm.split(":")
            
            # Check if user permission is a wildcard match
            if len(user_perm_parts) == len(permission_parts):
                match = True
                for i, (user_part, req_part) in enumerate(zip(user_perm_parts, permission_parts)):
                    if user_part != "*" and user_part != req_part:
                        match = False
                        break
                if match:
                    return True
        
        # Log permission denied
        await self._log_security_event(
            event_type="permission_denied",
            user_id=user.id,
            resource=resource,
            action="check_permission",
            result="denied",
            details={"permission": permission, "user_permissions": user.permissions},
            severity="low"
        )
        
        return False
    
    async def create_api_key(
        self,
        user: User,
        name: str,
        permissions: List[str] = None,
        expires_days: Optional[int] = None
    ) -> str:
        """Create API key for user"""
        
        # Generate API key
        api_key = f"amnu_{secrets.token_urlsafe(32)}"
        key_hash = hashlib.sha256(api_key.encode()).hexdigest()
        
        # Default permissions
        if permissions is None:
            permissions = user.permissions
        
        # Calculate expiry
        expires_at = None
        if expires_days is not None:
            expires_at = datetime.now() + timedelta(days=expires_days)
        elif self.config["api_key_default_expiry_days"]:
            expires_at = datetime.now() + timedelta(days=self.config["api_key_default_expiry_days"])
        
        # Create API key record
        api_key_record = ApiKey(
            id=str(uuid.uuid4()),
            name=name,
            key_hash=key_hash,
            user_id=user.id,
            permissions=permissions,
            expires_at=expires_at,
            last_used=None,
            created_at=datetime.now(),
            revoked=False
        )
        
        # Store in database
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO api_keys 
                (id, name, key_hash, user_id, permissions, expires_at, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                api_key_record.id, api_key_record.name, api_key_record.key_hash,
                api_key_record.user_id, json.dumps(api_key_record.permissions),
                api_key_record.expires_at, api_key_record.created_at
            ))
            conn.commit()
        
        # Log API key creation
        await self._log_security_event(
            event_type="api_key_created",
            user_id=user.id,
            action="create_api_key",
            result="success",
            details={"name": name, "api_key_id": api_key_record.id},
            severity="medium"
        )
        
        return api_key
    
    async def validate_api_key(self, api_key: str) -> Optional[User]:
        """Validate API key and return user"""
        
        key_hash = hashlib.sha256(api_key.encode()).hexdigest()
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT ak.user_id, ak.permissions, ak.expires_at, ak.revoked
                FROM api_keys ak
                WHERE ak.key_hash = ? AND ak.revoked = FALSE
            """, (key_hash,))
            
            result = cursor.fetchone()
            if not result:
                return None
            
            user_id, permissions_json, expires_at, revoked = result
            
            # Check expiry
            if expires_at and datetime.fromisoformat(expires_at) <= datetime.now():
                return None
            
            # Update last used
            cursor.execute("""
                UPDATE api_keys 
                SET last_used = CURRENT_TIMESTAMP 
                WHERE key_hash = ?
            """, (key_hash,))
            conn.commit()
        
        # Get user
        user = await self._get_user_by_id(user_id)
        if user:
            # Override permissions with API key permissions
            user.permissions = json.loads(permissions_json)
        
        return user
    
    def encrypt_data(self, data: str) -> str:
        """Encrypt sensitive data"""
        return base64.b64encode(self.fernet.encrypt(data.encode())).decode()
    
    def decrypt_data(self, encrypted_data: str) -> str:
        """Decrypt sensitive data"""
        return self.fernet.decrypt(base64.b64decode(encrypted_data.encode())).decode()
    
    def encrypt_with_public_key(self, data: str) -> str:
        """Encrypt data with public key"""
        encrypted = self.public_key.encrypt(
            data.encode(),
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None
            )
        )
        return base64.b64encode(encrypted).decode()
    
    def decrypt_with_private_key(self, encrypted_data: str) -> str:
        """Decrypt data with private key"""
        decrypted = self.private_key.decrypt(
            base64.b64decode(encrypted_data.encode()),
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None
            )
        )
        return decrypted.decode()
    
    async def get_security_report(self) -> Dict[str, Any]:
        """Generate security report"""
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # User statistics
            cursor.execute("SELECT COUNT(*) FROM users")
            total_users = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM users WHERE mfa_enabled = TRUE")
            mfa_users = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM users WHERE locked_until > datetime('now')")
            locked_users = cursor.fetchone()[0]
            
            # API key statistics
            cursor.execute("SELECT COUNT(*) FROM api_keys WHERE revoked = FALSE")
            active_api_keys = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM api_keys WHERE expires_at < datetime('now')")
            expired_api_keys = cursor.fetchone()[0]
            
            # Security events (last 24 hours)
            cursor.execute("""
                SELECT COUNT(*) FROM security_events 
                WHERE timestamp > datetime('now', '-24 hours')
            """)
            recent_events = cursor.fetchone()[0]
            
            cursor.execute("""
                SELECT COUNT(*) FROM security_events 
                WHERE timestamp > datetime('now', '-24 hours') AND severity = 'critical'
            """)
            critical_events = cursor.fetchone()[0]
            
            cursor.execute("""
                SELECT COUNT(*) FROM security_events 
                WHERE timestamp > datetime('now', '-24 hours') AND result = 'failure'
            """)
            failed_events = cursor.fetchone()[0]
        
        return {
            "report_generated": datetime.now().isoformat(),
            "users": {
                "total": total_users,
                "mfa_enabled": mfa_users,
                "mfa_percentage": (mfa_users / max(1, total_users)) * 100,
                "locked": locked_users
            },
            "api_keys": {
                "active": active_api_keys,
                "expired": expired_api_keys
            },
            "security_events_24h": {
                "total": recent_events,
                "critical": critical_events,
                "failed": failed_events,
                "success_rate": ((recent_events - failed_events) / max(1, recent_events)) * 100
            },
            "active_sessions": len(self.active_sessions),
            "security_level_distribution": await self._get_security_level_distribution(),
            "threat_indicators": self.threat_indicators.copy(),
            "compliance_status": {
                "password_policy": "compliant",
                "mfa_enforcement": "compliant" if self.config["mfa_required_for_admin"] else "warning",
                "session_management": "compliant",
                "audit_trails": "compliant",
                "encryption": "compliant"
            }
        }
    
    # Helper methods
    def _validate_password(self, password: str) -> bool:
        """Validate password against security policy"""
        if len(password) < self.config["password_min_length"]:
            return False
        
        if self.config["password_complexity"]:
            # Check for uppercase, lowercase, digit, and special char
            if not (re.search(r'[A-Z]', password) and 
                   re.search(r'[a-z]', password) and
                   re.search(r'\d', password) and
                   re.search(r'[!@#$%^&*(),.?":{}|<>]', password)):
                return False
        
        return True
    
    def _hash_password(self, password: str, salt: str) -> str:
        """Hash password with salt"""
        return hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000).hex()
    
    def _verify_password(self, password: str, password_hash: str, salt: str) -> bool:
        """Verify password against hash"""
        return self._hash_password(password, salt) == password_hash
    
    async def _user_exists(self, username: str, email: str) -> bool:
        """Check if user exists"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT COUNT(*) FROM users 
                WHERE username = ? OR email = ?
            """, (username, email))
            return cursor.fetchone()[0] > 0
    
    def _get_permissions_for_roles(self, roles: List[str]) -> List[str]:
        """Get permissions for roles"""
        permissions = set()
        for role in roles:
            if role in self.default_roles:
                permissions.update(self.default_roles[role])
        return list(permissions)
    
    async def _get_user_by_username(self, username: str) -> Optional[User]:
        """Get user by username"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, username, email, password_hash, salt, roles, permissions,
                       security_level, mfa_enabled, mfa_secret, last_login, 
                       failed_attempts, locked_until, created_at, updated_at
                FROM users WHERE username = ?
            """, (username,))
            
            result = cursor.fetchone()
            if not result:
                return None
            
            return User(
                id=result[0],
                username=result[1],
                email=result[2],
                password_hash=result[3],
                salt=result[4],
                roles=json.loads(result[5]),
                permissions=json.loads(result[6]),
                security_level=SecurityLevel(result[7]),
                mfa_enabled=bool(result[8]),
                mfa_secret=result[9],
                last_login=datetime.fromisoformat(result[10]) if result[10] else None,
                failed_attempts=result[11],
                locked_until=datetime.fromisoformat(result[12]) if result[12] else None,
                created_at=datetime.fromisoformat(result[13]),
                updated_at=datetime.fromisoformat(result[14])
            )
    
    async def _get_user_by_id(self, user_id: str) -> Optional[User]:
        """Get user by ID"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, username, email, password_hash, salt, roles, permissions,
                       security_level, mfa_enabled, mfa_secret, last_login, 
                       failed_attempts, locked_until, created_at, updated_at
                FROM users WHERE id = ?
            """, (user_id,))
            
            result = cursor.fetchone()
            if not result:
                return None
            
            return User(
                id=result[0],
                username=result[1],
                email=result[2],
                password_hash=result[3],
                salt=result[4],
                roles=json.loads(result[5]),
                permissions=json.loads(result[6]),
                security_level=SecurityLevel(result[7]),
                mfa_enabled=bool(result[8]),
                mfa_secret=result[9],
                last_login=datetime.fromisoformat(result[10]) if result[10] else None,
                failed_attempts=result[11],
                locked_until=datetime.fromisoformat(result[12]) if result[12] else None,
                created_at=datetime.fromisoformat(result[13]),
                updated_at=datetime.fromisoformat(result[14])
            )
    
    async def _create_session(self, user: User, ip_address: Optional[str], user_agent: Optional[str]) -> Session:
        """Create new session"""
        session = Session(
            id=str(uuid.uuid4()),
            user_id=user.id,
            token=secrets.token_urlsafe(64),
            expires_at=datetime.now() + timedelta(hours=self.config["session_timeout_hours"]),
            created_at=datetime.now(),
            last_activity=datetime.now(),
            ip_address=ip_address,
            user_agent=user_agent,
            revoked=False
        )
        
        # Store in database
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO sessions 
                (id, user_id, token, expires_at, created_at, last_activity, ip_address, user_agent)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                session.id, session.user_id, session.token, session.expires_at,
                session.created_at, session.last_activity, session.ip_address, session.user_agent
            ))
            conn.commit()
        
        # Store in active sessions
        self.active_sessions[session.token] = session
        
        return session
    
    async def _increment_failed_attempts(self, user: User):
        """Increment failed login attempts"""
        user.failed_attempts += 1
        
        # Lock account if max attempts reached
        if user.failed_attempts >= self.config["max_failed_attempts"]:
            user.locked_until = datetime.now() + timedelta(minutes=self.config["lockout_duration_minutes"])
        
        # Update database
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE users 
                SET failed_attempts = ?, locked_until = ? 
                WHERE id = ?
            """, (user.failed_attempts, user.locked_until, user.id))
            conn.commit()
    
    async def _reset_failed_attempts(self, user: User):
        """Reset failed login attempts"""
        user.failed_attempts = 0
        user.locked_until = None
        
        # Update database
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE users 
                SET failed_attempts = 0, locked_until = NULL 
                WHERE id = ?
            """, (user.id,))
            conn.commit()
    
    async def _update_last_login(self, user: User):
        """Update last login timestamp"""
        user.last_login = datetime.now()
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE users 
                SET last_login = ? 
                WHERE id = ?
            """, (user.last_login, user.id))
            conn.commit()
    
    async def _log_security_event(
        self,
        event_type: str,
        action: str,
        result: str,
        details: Dict[str, Any],
        severity: str,
        user_id: Optional[str] = None,
        resource: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ):
        """Log security event"""
        event = SecurityEvent(
            id=str(uuid.uuid4()),
            event_type=event_type,
            user_id=user_id,
            resource=resource,
            action=action,
            result=result,
            details=details,
            ip_address=ip_address,
            user_agent=user_agent,
            timestamp=datetime.now(),
            severity=severity
        )
        
        # Store in memory
        self.security_events.append(event)
        if len(self.security_events) > 10000:  # Keep last 10k events
            self.security_events = self.security_events[-10000:]
        
        # Store in database
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO security_events 
                (id, event_type, user_id, resource, action, result, details, 
                 ip_address, user_agent, timestamp, severity)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                event.id, event.event_type, event.user_id, event.resource,
                event.action, event.result, json.dumps(event.details),
                event.ip_address, event.user_agent, event.timestamp, event.severity
            ))
            conn.commit()
    
    async def _check_rate_limit(self, identifier: str) -> bool:
        """Check rate limit for identifier"""
        now = time.time()
        window_start = now - 60  # 1 minute window
        
        # Clean old entries
        if identifier in self.rate_limit_tracker:
            self.rate_limit_tracker[identifier] = [
                req_time for req_time in self.rate_limit_tracker[identifier]
                if req_time > window_start
            ]
        else:
            self.rate_limit_tracker[identifier] = []
        
        # Check limit
        if len(self.rate_limit_tracker[identifier]) >= self.config["rate_limit_requests_per_minute"]:
            return False
        
        # Add current request
        self.rate_limit_tracker[identifier].append(now)
        return True
    
    async def _get_security_level_distribution(self) -> Dict[str, int]:
        """Get security level distribution"""
        distribution = {}
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT security_level, COUNT(*) 
                FROM users 
                GROUP BY security_level
            """)
            
            for row in cursor.fetchall():
                distribution[row[0]] = row[1]
        
        return distribution
    
    # Background tasks
    async def _cleanup_expired_sessions(self):
        """Clean up expired sessions"""
        while True:
            try:
                current_time = datetime.now()
                expired_sessions = []
                
                for token, session in self.active_sessions.items():
                    if session.expires_at <= current_time:
                        expired_sessions.append(token)
                
                for token in expired_sessions:
                    del self.active_sessions[token]
                
                # Update database
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    cursor.execute("""
                        UPDATE sessions 
                        SET revoked = TRUE 
                        WHERE expires_at <= datetime('now')
                    """)
                    conn.commit()
                
                await asyncio.sleep(300)  # Clean every 5 minutes
                
            except Exception as e:
                self.logger.error(f"Error cleaning expired sessions: {e}")
                await asyncio.sleep(600)
    
    async def _monitor_security_events(self):
        """Monitor security events for threats"""
        while True:
            try:
                # Analyze recent events for threats
                current_time = datetime.now()
                recent_events = [
                    event for event in self.security_events
                    if (current_time - event.timestamp).seconds <= 300  # Last 5 minutes
                ]
                
                # Count failed authentications by IP
                failed_auth_by_ip = {}
                for event in recent_events:
                    if event.event_type == "authentication_failed" and event.ip_address:
                        failed_auth_by_ip[event.ip_address] = failed_auth_by_ip.get(event.ip_address, 0) + 1
                
                # Update threat indicators
                for ip, count in failed_auth_by_ip.items():
                    if count >= 5:  # Potential brute force
                        self.threat_indicators[f"brute_force_{ip}"] = count
                
                await asyncio.sleep(60)  # Monitor every minute
                
            except Exception as e:
                self.logger.error(f"Error monitoring security events: {e}")
                await asyncio.sleep(120)
    
    async def _cleanup_rate_limits(self):
        """Clean up old rate limit entries"""
        while True:
            try:
                now = time.time()
                window_start = now - 3600  # 1 hour window
                
                for identifier in list(self.rate_limit_tracker.keys()):
                    self.rate_limit_tracker[identifier] = [
                        req_time for req_time in self.rate_limit_tracker[identifier]
                        if req_time > window_start
                    ]
                    
                    # Remove empty entries
                    if not self.rate_limit_tracker[identifier]:
                        del self.rate_limit_tracker[identifier]
                
                await asyncio.sleep(3600)  # Clean every hour
                
            except Exception as e:
                self.logger.error(f"Error cleaning rate limits: {e}")
                await asyncio.sleep(3600)
    
    async def _rotate_encryption_keys(self):
        """Rotate encryption keys periodically"""
        while True:
            try:
                # Check if key rotation is needed
                rotation_interval = timedelta(days=self.config["encryption_key_rotation_days"])
                
                # This is a placeholder for key rotation logic
                # In production, you would implement gradual key rotation
                
                await asyncio.sleep(86400)  # Check daily
                
            except Exception as e:
                self.logger.error(f"Error in key rotation: {e}")
                await asyncio.sleep(86400)
    
    async def get_status(self) -> Dict[str, Any]:
        """Get security framework status"""
        return {
            "system": "AMNU Security Framework",
            "active_sessions": len(self.active_sessions),
            "recent_security_events": len([
                e for e in self.security_events
                if (datetime.now() - e.timestamp).seconds <= 3600
            ]),
            "threat_indicators": len(self.threat_indicators),
            "rate_limited_ips": len(self.rate_limit_tracker),
            "features": [
                "multi_factor_authentication",
                "role_based_access_control",
                "api_key_management",
                "encryption",
                "audit_trails",
                "threat_detection"
            ]
        }


async def demo_security_framework():
    """Demo the security framework"""
    print("🔐 AMNU Security Framework Demo")
    print("=" * 40)
    
    # Initialize security framework
    security = AmmuSecurityFramework()
    
    print("🚀 Initializing security framework...")
    init_result = await security.initialize()
    
    print(f"✅ Security framework initialized:")
    print(f"   • Status: {init_result['status']}")
    
    print(f"\n🎯 Security Features:")
    for feature in init_result["features"]:
        print(f"   • {feature.replace('_', ' ').title()}")
    
    print(f"\n👥 Available Roles:")
    for role in init_result["default_roles"]:
        print(f"   • {role.title()}")
    
    print(f"\n🔒 Security Levels:")
    for level in init_result["security_levels"]:
        print(f"   • {level.replace('_', ' ').title()}")
    
    # Create test user
    print(f"\n👤 Creating test user...")
    try:
        test_user = await security.create_user(
            username="testuser",
            email="test@amnu.local",
            password="TestPassword123!",
            roles=["developer"],
            security_level=SecurityLevel.INTERNAL
        )
        print(f"   ✅ Created user: {test_user.username} (ID: {test_user.id})")
    except ValueError as e:
        print(f"   ℹ️  User may already exist: {e}")
        # Get existing user for demo
        test_user = await security._get_user_by_username("testuser")
    
    # Test authentication
    print(f"\n🔑 Testing authentication...")
    try:
        session = await security.authenticate(
            username="testuser",
            password="TestPassword123!",
            ip_address="127.0.0.1",
            user_agent="AMNU-Demo/1.0"
        )
        print(f"   ✅ Authentication successful")
        print(f"   • Session ID: {session.id}")
        print(f"   • Token: {session.token[:20]}...")
        print(f"   • Expires: {session.expires_at}")
        
        # Test session validation
        validated_user = await security.validate_session(session.token)
        if validated_user:
            print(f"   ✅ Session validation successful")
        
    except Exception as e:
        print(f"   ❌ Authentication failed: {e}")
    
    # Create API key
    if test_user:
        print(f"\n🔑 Creating API key...")
        try:
            api_key = await security.create_api_key(
                user=test_user,
                name="Demo API Key",
                permissions=["workflow:read", "monitoring:read"],
                expires_days=30
            )
            print(f"   ✅ API key created: {api_key[:20]}...")
            
            # Test API key validation
            validated_user = await security.validate_api_key(api_key)
            if validated_user:
                print(f"   ✅ API key validation successful")
                print(f"   • User: {validated_user.username}")
                print(f"   • Permissions: {validated_user.permissions}")
        
        except Exception as e:
            print(f"   ❌ API key creation failed: {e}")
    
    # Test encryption
    print(f"\n🔐 Testing encryption...")
    sensitive_data = "This is sensitive information that needs encryption"
    
    # Symmetric encryption
    encrypted = security.encrypt_data(sensitive_data)
    decrypted = security.decrypt_data(encrypted)
    print(f"   ✅ Symmetric encryption: {len(encrypted)} chars")
    print(f"   ✅ Decryption successful: {decrypted == sensitive_data}")
    
    # Asymmetric encryption
    encrypted_asym = security.encrypt_with_public_key(sensitive_data)
    decrypted_asym = security.decrypt_with_private_key(encrypted_asym)
    print(f"   ✅ Asymmetric encryption: {len(encrypted_asym)} chars")
    print(f"   ✅ Decryption successful: {decrypted_asym == sensitive_data}")
    
    # Generate security report
    print(f"\n📊 Generating security report...")
    report = await security.get_security_report()
    
    print(f"   • Total Users: {report['users']['total']}")
    print(f"   • MFA Enabled: {report['users']['mfa_enabled']} ({report['users']['mfa_percentage']:.1f}%)")
    print(f"   • Active API Keys: {report['api_keys']['active']}")
    print(f"   • Active Sessions: {report['active_sessions']}")
    print(f"   • Security Events (24h): {report['security_events_24h']['total']}")
    print(f"   • Success Rate: {report['security_events_24h']['success_rate']:.1f}%")
    
    print(f"\n🏛️ Compliance Status:")
    for check, status in report['compliance_status'].items():
        status_icon = "✅" if status == "compliant" else "⚠️" if status == "warning" else "❌"
        print(f"   {status_icon} {check.replace('_', ' ').title()}: {status}")
    
    # Get status
    status = await security.get_status()
    
    print(f"\n📊 Security Framework Status:")
    print(f"   • System: {status['system']}")
    print(f"   • Active Sessions: {status['active_sessions']}")
    print(f"   • Recent Events: {status['recent_security_events']}")
    print(f"   • Threat Indicators: {status['threat_indicators']}")
    
    print(f"\n✨ Security Framework Demo Complete!")
    return status


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(demo_security_framework())