# Production Environment Configuration

## GitHub Environment Setup

To properly configure the production environment with required reviewers and OIDC:

### 1. Environment Protection Rules

In GitHub repository Settings → Environments → Create "production":

```yaml
Environment Name: production
Protection Rules:
  - Required Reviewers: 1 (minimum)
  - Prevent Self-Review: ✅ ENABLED
  - Required Status Checks: 
    - verify-governance
    - security-scan
    - build-and-test
    - deploy-staging
```

### 2. Environment Secrets

Configure these secrets for OIDC authentication:

```
AZURE_CLIENT_ID: <your-service-principal-client-id>
AZURE_TENANT_ID: <your-azure-tenant-id>
AZURE_SUBSCRIPTION_ID: <your-azure-subscription-id>
```

### 3. Environment Variables

```
ENVIRONMENT: production
DEPLOYMENT_REGION: us-east-1
MONITORING_ENABLED: true
```

## Security Controls

### Required Reviewers
- Minimum 1 reviewer required
- Cannot approve own pull requests
- Reviewers must have write access to repository

### Branch Protection
- Only allow deployments from `main` branch
- Require up-to-date branches before merging
- Require status checks to pass before merging

### OIDC Configuration

The workflow uses Azure OIDC for secure, short-lived credentials:

```yaml
permissions:
  id-token: write   # Required for OIDC
  contents: read    # Required to checkout code
```

## SRE Compliance

All deployed applications must implement:

### Golden Signals Endpoints
- `/api/sre/live` - Liveness probe
- `/api/sre/ready` - Readiness probe  
- `/api/sre/metrics` - Metrics with golden signals:
  - `latency_ms` - Request latency
  - `traffic_rps` - Requests per second
  - `errors_per_min` - Error rate
  - `saturation_pct` - Resource utilization

### Governance Files
- `.cursorrules` - Development standards
- `README.md` - Application documentation
- Blueprint JSON in `blueprints/` directory

## Deployment Flow

```mermaid
graph TD
    A[Code Push] --> B[Verify Governance]
    B --> C[Security Scan]
    C --> D[Build & Test]
    D --> E[Deploy Staging]
    E --> F[Human Review Required]
    F --> G[Deploy Production]
    G --> H[Health Check]
    H --> I[Success Notification]
```

## Rollback Procedure

In case of deployment failure:

1. **Immediate**: Revert to last known good version
2. **Investigation**: Check receipts and logs
3. **Fix Forward**: Address issues and redeploy through full pipeline

## Monitoring

Post-deployment monitoring includes:

- SRE endpoint health checks
- Golden signals dashboard
- Error rate monitoring
- Performance metrics
- Security scanning results