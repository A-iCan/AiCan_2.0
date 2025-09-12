# Staging Environment Configuration

## Purpose

Staging environment serves as the final validation step before production deployment. It mirrors production configuration but with relaxed access controls for faster iteration.

## GitHub Environment Setup

In GitHub repository Settings → Environments → Create "staging":

```yaml
Environment Name: staging
Protection Rules:
  - Required Reviewers: 0 (auto-deploy after tests pass)
  - Deployment Branches: main, develop
  - Wait Timer: 0 minutes
```

## Environment Secrets

```
AZURE_CLIENT_ID: <staging-service-principal-client-id>
AZURE_TENANT_ID: <your-azure-tenant-id>
AZURE_SUBSCRIPTION_ID: <your-azure-subscription-id>
STAGING_DATABASE_URL: <staging-database-connection>
```

## Environment Variables

```
ENVIRONMENT: staging
DEPLOYMENT_REGION: us-west-2
DEBUG_MODE: true
LOG_LEVEL: debug
```

## Staging-Specific Features

### Automated Testing
- End-to-end test suite
- Performance benchmarks
- Security vulnerability scanning
- SRE endpoint validation

### Data Management
- Synthetic test data
- Database migrations testing
- Backup/restore procedures

### Integration Testing
- External API integrations
- Third-party service connections
- Cross-service communication

## Deployment Characteristics

- **Frequency**: On every push to main
- **Duration**: ~5-10 minutes
- **Rollback**: Automatic on health check failure
- **Monitoring**: Basic metrics collection

## Health Check Endpoints

Staging deployment validates:

```bash
# SRE endpoints must respond
curl https://staging-app.example.com/api/sre/live
curl https://staging-app.example.com/api/sre/ready  
curl https://staging-app.example.com/api/sre/metrics

# Response validation
- live: {"status": "alive"}
- ready: {"status": "ready"}
- metrics: {"uptime_ms": ..., "golden": {...}}
```

## Promotion Criteria

For staging → production promotion:

1. ✅ All SRE endpoints healthy
2. ✅ Golden signals within acceptable ranges
3. ✅ Security scan passes
4. ✅ Performance benchmarks met
5. ✅ Zero critical errors in logs