# Deployment Agent Documentation

## Overview

The Deployment Agent is responsible for controlling actual push-to-production of all project artifacts. It coordinates with workflow and orchestrator agents to ensure safe, logged deployments with zero downtime.

## Architecture

### Core Components

1. **DeploymentAgent** - Main agent class handling deployments
2. **DeploymentMonitor** - Monitors deployment health and performs automated checks
3. **DeploymentWebhookServer** - Handles incoming deployment triggers and webhooks
4. **DeploymentCLI** - Command line interface for manual operations

### Configuration

The agent uses JSON configuration files to define deployment targets:

```json
{
  "vercel_web": {
    "name": "vercel_web",
    "type": "vercel",
    "endpoint": "https://api.vercel.com/v1/deployments",
    "api_key": "${VERCEL_API_KEY}",
    "project_id": "${VERCEL_PROJECT_ID}",
    "environment": "production"
  },
  "n8n_workflows": {
    "name": "n8n_workflows",
    "type": "n8n",
    "endpoint": "${N8N_WEBHOOK_URL}",
    "api_key": "${N8N_API_KEY}",
    "environment": "production"
  }
}
```

## Deployment Types

### Vercel Deployments

Used for web assets and frontend applications:

- Automatic builds from Git repositories
- Zero-downtime deployments
- Instant rollbacks
- Custom domains and SSL

### n8n Workflow Deployments

Used for automation workflows and backend processes:

- Workflow state management
- Webhook triggers
- Integration deployments
- Process automation

## Safety Features

### Workflow Agent Approval

All deployments require approval from the workflow agent:

1. Workflow agent signals completion of all phases
2. Approval file created with timestamp
3. Deployment agent checks for recent approval
4. Deployment proceeds only with valid approval

### Rollback Plans

Every deployment includes a rollback plan:

```python
rollback_plan = {
    "type": "vercel_rollback",
    "previous_deployment": "dpl_123",
    "rollback_command": "vercel rollback dpl_123",
    "project_id": "my-project"
}
```

### Logging and Auditing

- All deployment events are logged with timestamps
- Weekly log audits identify issues and patterns
- Monthly rollback simulations test recovery procedures
- Deployment history maintained for analysis

## Usage

### Command Line Interface

```bash
# Deploy to production
python deployment_cli.py deploy --project-path /path/to/project

# Deploy only web assets
python deployment_cli.py deploy --web --no-workflows

# Simulate rollback procedures
python deployment_cli.py simulate-rollback

# Audit deployment logs
python deployment_cli.py audit-logs

# Rollback specific deployment
python deployment_cli.py rollback --deployment-id vercel_123

# Check agent status
python deployment_cli.py status
```

### Webhook API

The webhook server provides REST endpoints:

```bash
# Trigger deployment
curl -X POST http://localhost:8080/deploy \
  -H "Content-Type: application/json" \
  -d '{"approved": true, "deploy_web": true}'

# Trigger rollback
curl -X POST http://localhost:8080/rollback \
  -H "Content-Type: application/json" \
  -d '{"deployment_id": "vercel_123"}'

# Health check
curl http://localhost:8080/health
```

### Programmatic Usage

```python
from aican.agents.deployment_agent import DeploymentAgent

agent = DeploymentAgent()

# Deploy all components
deployment_request = {
    "deploy_web": True,
    "deploy_workflows": True,
    "project_path": "/path/to/project"
}

results = await agent.deploy_all(deployment_request)

# Check results
for result in results:
    print(f"Deployment {result.deployment_id}: {result.status}")
    if result.url:
        print(f"  URL: {result.url}")
```

## Monitoring

### Health Checks

The deployment monitor performs regular health checks:

- **Vercel**: Checks deployment status and response times
- **n8n**: Validates webhook endpoints and workflow states
- **Services**: Monitors deployed applications

### Automated Tasks

- **Health checks**: Every 15 minutes
- **Log audits**: Weekly on Sundays at 2 AM
- **Rollback simulations**: Monthly on the 1st at 3 AM

### Alerting

Alerts are generated for:

- Deployment failures
- High failure rates (>10%)
- Health check failures
- Rollback simulation failures

## Integration

### GitHub Integration

Automatic deployments triggered by:

- Pushes to main branch
- Pull request merges
- Release tags

### n8n Integration

Workflows can trigger deployments via:

- Webhook endpoints
- API calls
- Scheduled triggers

### Notion Integration

Deployment information is logged to Notion:

- Deployment summaries
- URLs and status
- Failure reports
- Performance metrics

## Environment Variables

Required environment variables:

```bash
# Vercel
VERCEL_API_KEY=your_vercel_token
VERCEL_PROJECT_ID=your_project_id

# n8n
N8N_WEBHOOK_URL=https://your-n8n.com/webhook/deploy
N8N_API_KEY=your_n8n_key

# Optional
KUBERNETES_API_SERVER=https://k8s.example.com
KUBERNETES_TOKEN=your_k8s_token
```

## Best Practices

### Pre-deployment Checks

1. Verify workflow agent approval
2. Check system health
3. Validate configuration
4. Test connectivity to deployment targets

### Post-deployment Validation

1. Verify deployment URLs are accessible
2. Check application health endpoints
3. Monitor error rates and performance
4. Update deployment logs and notifications

### Rollback Procedures

1. Maintain rollback plans for all deployments
2. Test rollback procedures regularly
3. Document rollback steps
4. Monitor post-rollback health

### Security

1. Use environment variables for sensitive data
2. Rotate API keys regularly
3. Audit deployment access logs
4. Implement approval workflows

## Troubleshooting

### Common Issues

**Deployment fails with "not approved"**
- Check workflow agent approval file
- Verify approval timestamp is recent
- Ensure all workflow phases completed

**Vercel deployment fails**
- Verify API key and project ID
- Check Vercel account limits
- Validate project configuration

**n8n deployment fails**
- Test webhook endpoint connectivity
- Verify API key permissions
- Check workflow data format

**Rollback fails**
- Verify rollback plan exists
- Check deployment history
- Validate rollback permissions

### Debug Mode

Enable debug logging:

```python
import logging
logging.getLogger().setLevel(logging.DEBUG)
```

### Log Files

Check log files for detailed information:

- `/logs/deployment/` - Deployment logs
- `/logs/deployment/monitor.log` - Monitor logs
- `/logs/alerts/` - Alert notifications

## API Reference

### DeploymentAgent Methods

- `deploy_all(request)` - Deploy all components
- `deploy_to_vercel(path, config)` - Deploy to Vercel
- `deploy_to_n8n(data, config)` - Deploy to n8n
- `simulate_rollback()` - Simulate rollback procedures
- `audit_logs()` - Perform log audit

### DeploymentResult Properties

- `deployment_id` - Unique deployment identifier
- `status` - Deployment status (success/failed)
- `url` - Deployment URL (if applicable)
- `logs` - Deployment log messages
- `rollback_plan` - Rollback procedure data
- `timestamp` - Deployment timestamp

## Testing

Run the test suite:

```bash
# Unit tests
pytest tests/test_deployment_agent.py -v

# Integration tests (requires real services)
pytest tests/test_deployment_agent.py -v -m integration
```

## Contributing

1. Follow the existing code style
2. Add tests for new features
3. Update documentation
4. Test with real deployment targets
5. Submit pull request for review
