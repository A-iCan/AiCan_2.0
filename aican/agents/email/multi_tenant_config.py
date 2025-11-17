"""
Multi-Tenant Configuration for Gmail Product Agent V2
Enables SaaS deployment with tenant isolation

Based on industry best practices:
- Salesforce: Org-level data isolation
- Microsoft 365: Tenant isolation
- Google Workspace: Domain-based separation
"""

from pathlib import Path
from typing import Dict, Optional
from pydantic import BaseModel, Field
import hashlib


class TenantConfig(BaseModel):
    """Per-tenant configuration"""
    tenant_id: str = Field(..., description="Unique tenant identifier")
    user_email: str = Field(..., description="Primary email for this tenant")
    credentials_path: Optional[str] = Field(None, description="Path to Gmail OAuth credentials")
    token_path: Optional[str] = Field(None, description="Path to Gmail OAuth token")

    # Isolation paths (auto-generated from tenant_id)
    vector_store_path: Optional[str] = Field(None, description="Isolated vector store")
    usage_log_path: Optional[str] = Field(None, description="Isolated usage logs")
    db_path: Optional[str] = Field(None, description="Isolated database")

    # Billing
    subscription_tier: str = Field("beta", description="beta | standard | premium")
    monthly_email_limit: int = Field(1000, description="Max emails per month")

    # Feature flags
    style_learning_enabled: bool = True
    auto_reply_enabled: bool = False
    security_scanning_enabled: bool = True

    def __init__(self, **data) -> None:
        """Initialize tenant config with auto-generated isolation paths."""
        super().__init__(**data)
        # Auto-generate isolation paths if not provided
        if not self.vector_store_path:
            self.vector_store_path = f"data/tenants/{self.tenant_id}/vector_store"
        if not self.usage_log_path:
            self.usage_log_path = f"data/tenants/{self.tenant_id}/usage_logs"
        if not self.db_path:
            self.db_path = f"data/tenants/{self.tenant_id}/agent.db"
        if not self.credentials_path:
            self.credentials_path = f"config/tenants/{self.tenant_id}/gmail_credentials.json"
        if not self.token_path:
            self.token_path = f"config/tenants/{self.tenant_id}/gmail_token.json"

    def ensure_directories(self) -> None:
        """Create tenant directories if they don't exist."""
        for path in [self.vector_store_path, self.usage_log_path]:
            Path(path).mkdir(parents=True, exist_ok=True)
        for path in [self.credentials_path, self.token_path]:
            Path(path).parent.mkdir(parents=True, exist_ok=True)


class MultiTenantManager:
    """Manages multiple tenants with isolation guarantees"""

    def __init__(self, config_dir: str = "config/tenants"):
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self._tenants: Dict[str, TenantConfig] = {}

    def create_tenant(
        self,
        user_email: str,
        subscription_tier: str = "beta",
        **kwargs
    ) -> TenantConfig:
        """Create a new tenant with auto-generated tenant_id"""
        # Generate deterministic tenant_id from email
        tenant_id = hashlib.sha256(user_email.encode()).hexdigest()[:16]

        config = TenantConfig(
            tenant_id=tenant_id,
            user_email=user_email,
            subscription_tier=subscription_tier,
            **kwargs
        )

        config.ensure_directories()
        self._tenants[tenant_id] = config

        # Persist config
        self._save_tenant_config(config)

        return config

    def get_tenant(self, tenant_id: str) -> Optional[TenantConfig]:
        """Get tenant configuration"""
        if tenant_id in self._tenants:
            return self._tenants[tenant_id]

        # Try loading from disk
        config_path = self.config_dir / f"{tenant_id}.json"
        if config_path.exists():
            import json
            with open(config_path) as f:
                data = json.load(f)
            config = TenantConfig(**data)
            self._tenants[tenant_id] = config
            return config

        return None

    def list_tenants(self) -> list[str]:
        """List all tenant IDs"""
        return list(self._tenants.keys())

    def _save_tenant_config(self, config: TenantConfig):
        """Persist tenant configuration to disk"""
        import json
        config_path = self.config_dir / f"{config.tenant_id}.json"
        with open(config_path, 'w') as f:
            json.dump(config.dict(), f, indent=2)


# Global tenant manager instance
_tenant_manager = None


def get_tenant_manager() -> MultiTenantManager:
    """Get global tenant manager instance"""
    global _tenant_manager
    if _tenant_manager is None:
        _tenant_manager = MultiTenantManager()
    return _tenant_manager
