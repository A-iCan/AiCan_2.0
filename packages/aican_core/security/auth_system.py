"""
Authentication and Authorization System for AiCan 2.0
Provides secure access control for agents and operations
"""

import asyncio
import hashlib
import hmac
import jwt
import logging
import secrets
import time
from datetime import datetime, timedelta
from enum import Enum, auto
from typing import Dict, List, Any, Optional, Set, Callable
from dataclasses import dataclass, field
from abc import ABC, abstractmethod

class Permission(Enum):
    """System permissions"""
    READ_AGENTS = auto()
    WRITE_AGENTS = auto()
    EXECUTE_WORKFLOWS = auto()
    MANAGE_AGENTS = auto()
    SYSTEM_ADMIN = auto()
    SECURITY_AUDIT = auto()
    DATA_ACCESS = auto()
    API_ACCESS = auto()
    DEPLOYMENT_ACCESS = auto()
    MONITORING_ACCESS = auto()

class Role(Enum):
    """User roles with predefined permissions"""
    GUEST = "guest"
    AGENT = "agent"
    SUPERVISOR = "supervisor"
    ADMIN = "admin"
    SYSTEM = "system"

@dataclass
class AuthToken:
    """Authentication token"""
    user_id: str
    role: Role
    permissions: Set[Permission]
    issued_at: datetime
    expires_at: datetime
    token: str
    session_id: str

@dataclass
class AuthContext:
    """Authentication context for requests"""
    user_id: str
    role: Role
    permissions: Set[Permission]
    token: Optional[AuthToken] = None
    authenticated: bool = False

class AuthenticationError(Exception):
    """Authentication error"""
    pass

class AuthorizationError(Exception):
    """Authorization error"""
    pass

class SecurityAuditLogger:
    """Security audit logging"""
    
    def __init__(self):
        self.logger = logging.getLogger("security_audit")
        self.audit_events = []
    
    def log_auth_attempt(self, user_id: str, success: bool, ip_address: str = None):
        """Log authentication attempt"""
        event = {
            "event_type": "auth_attempt",
            "user_id": user_id,
            "success": success,
            "ip_address": ip_address,
            "timestamp": datetime.now().isoformat()
        }
        self.audit_events.append(event)
        self.logger.info(f"Auth attempt: {user_id} - {'SUCCESS' if success else 'FAILED'}")
    
    def log_permission_check(self, user_id: str, permission: Permission, granted: bool):
        """Log permission check"""
        event = {
            "event_type": "permission_check",
            "user_id": user_id,
            "permission": permission.name,
            "granted": granted,
            "timestamp": datetime.now().isoformat()
        }
        self.audit_events.append(event)
        
    def log_security_event(self, event_type: str, details: Dict[str, Any]):
        """Log security event"""
        event = {
            "event_type": event_type,
            "details": details,
            "timestamp": datetime.now().isoformat()
        }
        self.audit_events.append(event)
        self.logger.warning(f"Security event: {event_type} - {details}")

class TokenManager:
    """JWT token management"""
    
    def __init__(self, secret_key: str = None):
        self.secret_key = secret_key or secrets.token_urlsafe(32)
        self.active_tokens: Dict[str, AuthToken] = {}
        self.revoked_tokens: Set[str] = set()
    
    def generate_token(self, user_id: str, role: Role, permissions: Set[Permission], 
                      expires_in_hours: int = 24) -> AuthToken:
        """Generate JWT token"""
        issued_at = datetime.now()
        expires_at = issued_at + timedelta(hours=expires_in_hours)
        session_id = secrets.token_urlsafe(16)
        
        payload = {
            "user_id": user_id,
            "role": role.value,
            "permissions": [p.name for p in permissions],
            "iat": int(issued_at.timestamp()),
            "exp": int(expires_at.timestamp()),
            "session_id": session_id
        }
        
        token = jwt.encode(payload, self.secret_key, algorithm="HS256")
        
        auth_token = AuthToken(
            user_id=user_id,
            role=role,
            permissions=permissions,
            issued_at=issued_at,
            expires_at=expires_at,
            token=token,
            session_id=session_id
        )
        
        self.active_tokens[session_id] = auth_token
        return auth_token
    
    def validate_token(self, token: str) -> Optional[AuthToken]:
        """Validate JWT token"""
        try:
            # Check if token is revoked
            if token in self.revoked_tokens:
                return None
            
            payload = jwt.decode(token, self.secret_key, algorithms=["HS256"])
            session_id = payload.get("session_id")
            
            # Check if token exists in active tokens
            if session_id not in self.active_tokens:
                return None
            
            auth_token = self.active_tokens[session_id]
            
            # Verify token matches
            if auth_token.token != token:
                return None
            
            # Check expiration
            if datetime.now() > auth_token.expires_at:
                self.revoke_token(session_id)
                return None
            
            return auth_token
            
        except jwt.InvalidTokenError:
            return None
    
    def revoke_token(self, session_id: str):
        """Revoke token"""
        if session_id in self.active_tokens:
            token = self.active_tokens[session_id].token
            self.revoked_tokens.add(token)
            del self.active_tokens[session_id]
    
    def cleanup_expired_tokens(self):
        """Clean up expired tokens"""
        now = datetime.now()
        expired_sessions = [
            session_id for session_id, token in self.active_tokens.items()
            if now > token.expires_at
        ]
        
        for session_id in expired_sessions:
            self.revoke_token(session_id)

class PermissionManager:
    """Permission management"""
    
    def __init__(self):
        self.role_permissions = {
            Role.GUEST: set(),
            Role.AGENT: {
                Permission.READ_AGENTS,
                Permission.EXECUTE_WORKFLOWS
            },
            Role.SUPERVISOR: {
                Permission.READ_AGENTS,
                Permission.WRITE_AGENTS,
                Permission.EXECUTE_WORKFLOWS,
                Permission.MANAGE_AGENTS,
                Permission.MONITORING_ACCESS
            },
            Role.ADMIN: {
                Permission.READ_AGENTS,
                Permission.WRITE_AGENTS,
                Permission.EXECUTE_WORKFLOWS,
                Permission.MANAGE_AGENTS,
                Permission.SYSTEM_ADMIN,
                Permission.DATA_ACCESS,
                Permission.API_ACCESS,
                Permission.DEPLOYMENT_ACCESS,
                Permission.MONITORING_ACCESS
            },
            Role.SYSTEM: set(Permission)  # All permissions
        }
    
    def get_role_permissions(self, role: Role) -> Set[Permission]:
        """Get permissions for role"""
        return self.role_permissions.get(role, set())
    
    def has_permission(self, user_permissions: Set[Permission], 
                      required_permission: Permission) -> bool:
        """Check if user has required permission"""
        return required_permission in user_permissions
    
    def require_permissions(self, required_permissions: List[Permission]):
        """Decorator to require permissions"""
        def decorator(func):
            async def wrapper(*args, **kwargs):
                # Extract auth context from args or kwargs
                auth_context = kwargs.get('auth_context')
                if not auth_context or not auth_context.authenticated:
                    raise AuthenticationError("Authentication required")
                
                # Check permissions
                for permission in required_permissions:
                    if not self.has_permission(auth_context.permissions, permission):
                        raise AuthorizationError(f"Permission {permission.name} required")
                
                return await func(*args, **kwargs)
            return wrapper
        return decorator

class AuthenticationProvider(ABC):
    """Abstract authentication provider"""
    
    @abstractmethod
    async def authenticate(self, credentials: Dict[str, Any]) -> Optional[AuthContext]:
        """Authenticate user"""
        pass
    
    @abstractmethod
    async def create_user(self, user_id: str, credentials: Dict[str, Any], 
                         role: Role) -> bool:
        """Create user"""
        pass

class SimpleAuthProvider(AuthenticationProvider):
    """Simple authentication provider with in-memory storage"""
    
    def __init__(self):
        self.users: Dict[str, Dict[str, Any]] = {}
        self.permission_manager = PermissionManager()
    
    async def authenticate(self, credentials: Dict[str, Any]) -> Optional[AuthContext]:
        """Authenticate with username/password"""
        user_id = credentials.get("user_id")
        password = credentials.get("password")
        
        if not user_id or not password:
            return None
        
        user = self.users.get(user_id)
        if not user:
            return None
        
        # Verify password
        if not self._verify_password(password, user["password_hash"], user["salt"]):
            return None
        
        role = Role(user["role"])
        permissions = self.permission_manager.get_role_permissions(role)
        
        return AuthContext(
            user_id=user_id,
            role=role,
            permissions=permissions,
            authenticated=True
        )
    
    async def create_user(self, user_id: str, credentials: Dict[str, Any], 
                         role: Role) -> bool:
        """Create user"""
        password = credentials.get("password")
        if not password:
            return False
        
        salt = secrets.token_hex(16)
        password_hash = self._hash_password(password, salt)
        
        self.users[user_id] = {
            "password_hash": password_hash,
            "salt": salt,
            "role": role.value,
            "created_at": datetime.now().isoformat()
        }
        
        return True
    
    def _hash_password(self, password: str, salt: str) -> str:
        """Hash password with salt"""
        return hashlib.pbkdf2_hex(password.encode(), salt.encode(), 100000)
    
    def _verify_password(self, password: str, password_hash: str, salt: str) -> bool:
        """Verify password"""
        return hmac.compare_digest(
            self._hash_password(password, salt),
            password_hash
        )

class AuthSystem:
    """Main authentication and authorization system"""
    
    def __init__(self, auth_provider: AuthenticationProvider = None):
        self.auth_provider = auth_provider or SimpleAuthProvider()
        self.token_manager = TokenManager()
        self.permission_manager = PermissionManager()
        self.audit_logger = SecurityAuditLogger()
        self.rate_limiter = RateLimiter()
        
        # Create default system user
        asyncio.create_task(self._create_system_user())
    
    async def _create_system_user(self):
        """Create default system user"""
        await self.auth_provider.create_user(
            "system",
            {"password": secrets.token_urlsafe(32)},
            Role.SYSTEM
        )
    
    async def authenticate(self, credentials: Dict[str, Any], 
                          ip_address: str = None) -> Optional[AuthToken]:
        """Authenticate user and return token"""
        user_id = credentials.get("user_id", "unknown")
        
        # Rate limiting
        if not self.rate_limiter.allow_request(ip_address or user_id):
            self.audit_logger.log_security_event("rate_limit_exceeded", {
                "user_id": user_id,
                "ip_address": ip_address
            })
            raise AuthenticationError("Rate limit exceeded")
        
        try:
            auth_context = await self.auth_provider.authenticate(credentials)
            
            if auth_context and auth_context.authenticated:
                token = self.token_manager.generate_token(
                    auth_context.user_id,
                    auth_context.role,
                    auth_context.permissions
                )
                
                self.audit_logger.log_auth_attempt(user_id, True, ip_address)
                return token
            else:
                self.audit_logger.log_auth_attempt(user_id, False, ip_address)
                return None
                
        except Exception as e:
            self.audit_logger.log_security_event("auth_error", {
                "user_id": user_id,
                "error": str(e)
            })
            raise
    
    async def validate_request(self, token: str, 
                             required_permission: Permission = None) -> AuthContext:
        """Validate request and return auth context"""
        auth_token = self.token_manager.validate_token(token)
        
        if not auth_token:
            raise AuthenticationError("Invalid or expired token")
        
        auth_context = AuthContext(
            user_id=auth_token.user_id,
            role=auth_token.role,
            permissions=auth_token.permissions,
            token=auth_token,
            authenticated=True
        )
        
        if required_permission:
            if not self.permission_manager.has_permission(
                auth_context.permissions, required_permission
            ):
                self.audit_logger.log_permission_check(
                    auth_context.user_id, required_permission, False
                )
                raise AuthorizationError(f"Permission {required_permission.name} required")
            
            self.audit_logger.log_permission_check(
                auth_context.user_id, required_permission, True
            )
        
        return auth_context
    
    def logout(self, token: str):
        """Logout user"""
        auth_token = self.token_manager.validate_token(token)
        if auth_token:
            self.token_manager.revoke_token(auth_token.session_id)
    
    def require_auth(self, required_permission: Permission = None):
        """Decorator to require authentication"""
        def decorator(func):
            async def wrapper(*args, **kwargs):
                token = kwargs.get('auth_token')
                if not token:
                    raise AuthenticationError("Authentication token required")
                
                auth_context = await self.validate_request(token, required_permission)
                kwargs['auth_context'] = auth_context
                
                return await func(*args, **kwargs)
            return wrapper
        return decorator

class RateLimiter:
    """Simple rate limiter"""
    
    def __init__(self, max_requests: int = 100, window_seconds: int = 3600):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests: Dict[str, List[float]] = {}
    
    def allow_request(self, identifier: str) -> bool:
        """Check if request is allowed"""
        now = time.time()
        window_start = now - self.window_seconds
        
        # Clean old requests
        if identifier in self.requests:
            self.requests[identifier] = [
                req_time for req_time in self.requests[identifier]
                if req_time > window_start
            ]
        else:
            self.requests[identifier] = []
        
        # Check limit
        if len(self.requests[identifier]) >= self.max_requests:
            return False
        
        # Add current request
        self.requests[identifier].append(now)
        return True

# Create global auth system instance
# auth_system = AuthSystem()  # Don't initialize at import time - causes event loop issues
auth_system = None  # Will be initialized when needed

# Helper functions for easy access
async def authenticate_user(user_id: str, password: str, ip_address: str = None) -> AuthToken:
    """Authenticate user"""
    credentials = {"user_id": user_id, "password": password}
    return await auth_system.authenticate(credentials, ip_address)

async def create_user(user_id: str, password: str, role: Role) -> bool:
    """Create user"""
    credentials = {"password": password}
    return await auth_system.auth_provider.create_user(user_id, credentials, role)

def require_permission(permission: Permission):
    """Decorator to require specific permission"""
    return auth_system.require_auth(permission)

def get_auth_context(token: str) -> AuthContext:
    """Get auth context from token"""
    return asyncio.run(auth_system.validate_request(token))