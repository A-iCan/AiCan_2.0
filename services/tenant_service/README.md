# Tenant Service

The **Tenant Service** provides provisioning, management, and usage tracking for multi-tenant deployments of AiCan. It is responsible for creating, updating, and deleting tenant accounts and ensuring isolation of data and resources across tenants.

## Responsibilities

- **Provisioning:** Create new tenant accounts, allocate identifiers, and initialize default resources (e.g., roles, groups, dashboards).
- **Usage Metering:** Track API usage, storage consumption, and compute time on a per-tenant basis. Emit metrics and events for billing and capacity planning.
- **Lifecycle Management:** Support updates (e.g., enabling premium features) and deletion (including deactivation and data retention policies) for tenant accounts.
- **Isolation Enforcement:** Enforce row-level security and per-tenant resource segregation across databases, object storage, and caches. Integrate with the platform's RBAC/ABAC system.
- **Configuration:** Provide a management API for tenant administrators to configure settings (e.g., allowed connectors, SLO thresholds, notification preferences).
- **Auditability:** Emit events to the event bus for any changes (creation, modification, deletion) to tenants, including actor identifiers and trace IDs for audit.

## API Endpoints

| Method | Endpoint | Description |
|-------|---------|-------------|
| `POST` | `/tenants` | Create a new tenant. Assign a unique `tenant_id` and return provisioning details. |
| `GET` | `/tenants/{tenant_id}` | Retrieve details about a specific tenant, including usage metrics and configuration. |
| `PATCH` | `/tenants/{tenant_id}` | Update tenant settings or enable/disable premium features. |
| `DELETE` | `/tenants/{tenant_id}` | Deactivate or delete a tenant. Archive data according to retention policies before removal. |
| `GET` | `/tenants/{tenant_id}/usage` | Query current usage statistics for billing and monitoring. |

## Integration

The Tenant Service interacts closely with other components:

- **AuthN/AuthZ:** The service relies on the identity provider (OIDC) and RBAC/ABAC policies to authorize tenant admins and operators.
- **Event Bus:** All provisioning and lifecycle changes are published as events, enabling downstream services (e.g., billing, analytics) to react.
- **Database Layer:** A multi-tenant database schema is enforced via `tenant_id` scoping. Optionally supports dedicated schemas per tenant for isolation.
- **Monitoring:** Exposes metrics via OpenTelemetry and integrates with the central observability stack for dashboards and alerts.

## Future Enhancements

- **Self-Service Portal:** Build a UI that allows organizations to sign up, manage subscriptions, and monitor their usage without manual intervention.
- **Tiered Service Levels:** Support multiple plan tiers (e.g., basic, premium) with different quotas and feature sets.
- **Automated Quota Enforcement:** Integrate with the platform to enforce usage limits automatically and trigger alerts or suspensions.
