
"""
Zero-Trust Authentication System
Based on Google BeyondCorp and Microsoft Zero Trust principles
"""

import jwt
import secrets
import time
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from functools import wraps

class ZeroTrustAuth:
    """Enterprise zero-trust authentication system"""
    
    def __init__(self):
        self.secret_key = secrets.token_urlsafe(32)
        self.algorithm = "HS256"
        self.token_expiry = 3600  # 1 hour
        self.refresh_expiry = 86400  # 24 hours
        
    def generate_token(self, user_id: str, roles: List[str], 
                      device_id: str, location: str) -> Dict[str, str]:
        """Generate JWT token with zero-trust validation"""
        now = datetime.utcnow()
        
        payload = {
            "user_id": user_id,
            "roles": roles,
            "device_id": device_id,
            "location": location,
            "iat": now,
            "exp": now + timedelta(seconds=self.token_expiry),
            "jti": secrets.token_urlsafe(16)  # JWT ID for revocation
        }
        
        token = jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
        
        # Generate refresh token
        refresh_payload = {
            "user_id": user_id,
            "type": "refresh",
            "iat": now,
            "exp": now + timedelta(seconds=self.refresh_expiry)
        }
        
        refresh_token = jwt.encode(refresh_payload, self.secret_key, algorithm=self.algorithm)
        
        return {
            "access_token": token,
            "refresh_token": refresh_token,
            "expires_in": self.token_expiry
        }
    
    def validate_token(self, token: str, required_roles: List[str] = None) -> Dict[str, Any]:
        """Validate token with zero-trust principles"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            
            # Check token expiry
            if payload.get("exp", 0) < time.time():
                raise ValueError("Token expired")
            
            # Check required roles
            if required_roles:
                user_roles = payload.get("roles", [])
                if not any(role in user_roles for role in required_roles):
                    raise ValueError("Insufficient permissions")
            
            return payload
            
        except jwt.InvalidTokenError as e:
            raise ValueError(f"Invalid token: {e}")
    
    def require_auth(self, roles: List[str] = None):
        """Decorator for zero-trust authentication"""
        def decorator(func):
            @wraps(func)
            def wrapper(*args, **kwargs):
                # Extract token from request
                token = kwargs.get('auth_token')
                if not token:
                    raise ValueError("Authentication required")
                
                # Validate token
                payload = self.validate_token(token, roles)
                
                # Add user context to kwargs
                kwargs['user_context'] = payload
                
                return func(*args, **kwargs)
            return wrapper
        return decorator

# Global zero-trust auth instance
zero_trust_auth = ZeroTrustAuth()
