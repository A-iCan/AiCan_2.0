# P0 Daemonization Deployment Guide

## ✅ Status: Merged to main (PR #2349)

All components are now in main and ready for deployment.

## Components

1. **API Key Validation** (`aican/api.py`)
   - Protected endpoints: `/workflow/execute`, `/agent/execute`, `/api/gmail/draft`
   - Public endpoint: `/health` (no API key required)

2. **Usage Metering** (`aican/metrics/usage_metering.py`)
   - Logs to: `logs/metering/api_usage_YYYYMMDD.jsonl`
   - Tracks: API key, endpoint, timestamp, metadata

3. **Email Daemon Service** (`aican/deployment/email_daemon_service.py`)
   - Wraps `EmailMaintenanceEngine.start_continuous_monitoring()`
   - Logs to: `logs/email_daemon.log`
   - Graceful shutdown: SIGTERM/SIGINT

4. **Docker Compose** (`config/docker-compose.production.yml`)
   - Services: `email_daemon`, `api_service`
   - Health checks configured

## Deployment

### Option 1: Docker Compose (Recommended)

```bash
# Start email daemon
docker-compose -f config/docker-compose.production.yml up email_daemon -d

# Start API service
docker-compose -f config/docker-compose.production.yml up api_service -d

# Check status
docker-compose -f config/docker-compose.production.yml ps
```

### Option 2: Direct Python (Development)

```bash
# Start email daemon
python3 aican/deployment/email_daemon_service.py

# Start API service
uvicorn aican.api:app --host 0.0.0.0 --port 8080
```

## Configuration

### API Keys

Set `X-API-Key` header for protected endpoints:

```bash
curl -H "X-API-Key: your-api-key" http://localhost:8080/workflow/execute
```

### Environment Variables

- `EMAIL_DAEMON_ENABLED=true` - Enable email daemon
- `API_KEY_AUTH_ENABLED=true` - Enable API key validation
- `USAGE_METERING_ENABLED=true` - Enable usage tracking

## Monitoring

### Usage Metrics

```bash
# View today's usage
cat logs/metering/api_usage_$(date +%Y%m%d).jsonl | jq .

# Get usage stats
python3 -c "from aican.metrics.usage_metering import get_usage_stats; print(get_usage_stats('your-api-key'))"
```

### Email Daemon Logs

```bash
# View logs
tail -f logs/email_daemon.log

# Check status
ps aux | grep email_daemon_service
```

## Validation

Run validation script:

```bash
python3 scripts/validate_daemon_deployment.py
```

## Next Steps

1. Deploy email daemon service
2. Configure API keys (environment variables or key management)
3. Test persistent email monitoring
4. Monitor usage metrics for billing
