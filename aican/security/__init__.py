"""
AiCan 2.0 Security Module
"""

from .auth_system import (
    AuthSystem,
    Permission,
    Role,
    AuthToken,
    AuthContext,
    AuthenticationError,
    AuthorizationError,
    auth_system,
    authenticate_user,
    create_user,
    require_permission,
    get_auth_context,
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
