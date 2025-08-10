"""
AiCan 2.0 Security Module
"""

from .auth_system import (
    AuthContext,
    AuthenticationError,
    AuthorizationError,
    AuthSystem,
    AuthToken,
    Permission,
    Role,
    auth_system,
    authenticate_user,
    create_user,
    get_auth_context,
    require_permission,
)

__all__ = [
    "AuthSystem",
    "Permission",
    "Role",
    "AuthToken",
    "AuthContext",
    "AuthenticationError",
    "AuthorizationError",
    "auth_system",
    "authenticate_user",
    "create_user",
    "require_permission",
    "get_auth_context",
]
