# Trusted Bridge Deployment Guide

This document provides deployment instructions for the Trusted Bridge service.

## Overview

The Trusted Bridge is a Flask-based service that accepts authenticated directives from the GitHub Orchestrator (GG) and creates branches/PRs in the target repository using a GitHub App.

**Security Features:**
- HMAC-SHA256 signature verification
- JSON Schema validation
- Replay protection (optional Redis)
- Restricted write paths (only `DevAge/coordination/`)
- No merge capabilities

## Prerequisites

1. **GitHub App** - AiCan-Orchestrator GitHub App with permissions:
   - Repository permissions: Contents (Read & Write), Pull Requests (Read & Write)
   - Installation on target repository

2. **Secrets:**
   - `ORCHESTRATOR_APP_ID`: GitHub App ID (e.g., 2182121)
   - `ORCHESTRATOR_PRIVATE_KEY`: GitHub App private key (PEM format)
   - `BRIDGE_HMAC_SECRET`: Strong random secret for HMAC verification
   - `REDIS_URL` (optional): Redis connection string for replay protection

3. **Container Registry Access** (for Docker deployments)

## Deployment Options

### Option 1: Google Cloud Run (Recommended)

Cloud Run provides serverless deployment with auto-scaling and pay-per-use pricing.

#### Step 1: Build and Push Container

```bash
# Build the container
docker build -t gcr.io/YOUR_PROJECT_ID/trusted-bridge:latest -f bridge/Dockerfile .

# Push to Google Container Registry
docker push gcr.io/YOUR_PROJECT_ID/trusted-bridge:latest
```

#### Step 2: Deploy to Cloud Run

```bash
# Deploy with environment variables
gcloud run deploy trusted-bridge \
  --image gcr.io/YOUR_PROJECT_ID/trusted-bridge:latest \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars "ORCHESTRATOR_APP_ID=2182121" \
  --set-env-vars "BRIDGE_OWNER_REPO=teano-uTTu-9788/AiCan_2.0" \
  --set-secrets "ORCHESTRATOR_PRIVATE_KEY=orchestrator-key:latest" \
  --set-secrets "BRIDGE_HMAC_SECRET=bridge-hmac-secret:latest" \
  --set-secrets "REDIS_URL=redis-url:latest" \
  --max-instances 10 \
  --memory 512Mi \
  --cpu 1 \
  --timeout 60s
```

**Note:** Store secrets in Google Secret Manager before deployment.

#### Step 3: Configure Secrets in Secret Manager

```bash
# Create secrets
echo -n "YOUR_GITHUB_APP_PRIVATE_KEY" | gcloud secrets create orchestrator-key --data-file=-
echo -n "YOUR_HMAC_SECRET" | gcloud secrets create bridge-hmac-secret --data-file=-
echo -n "redis://YOUR_REDIS_URL" | gcloud secrets create redis-url --data-file=-

# Grant Cloud Run service account access
gcloud secrets add-iam-policy-binding orchestrator-key \
  --member="serviceAccount:YOUR_SERVICE_ACCOUNT@YOUR_PROJECT.iam.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

### Option 2: Docker Compose (Local/Development)

For local testing or development environments.

#### docker-compose.yml

```yaml
version: '3.8'

services:
  bridge:
    build:
      context: .
      dockerfile: bridge/Dockerfile
    ports:
      - "8080:8080"
    environment:
      - ORCHESTRATOR_APP_ID=${ORCHESTRATOR_APP_ID}
      - ORCHESTRATOR_PRIVATE_KEY=${ORCHESTRATOR_PRIVATE_KEY}
      - BRIDGE_HMAC_SECRET=${BRIDGE_HMAC_SECRET}
      - BRIDGE_OWNER_REPO=${BRIDGE_OWNER_REPO}
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - redis
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    restart: unless-stopped

volumes:
  redis_data:
```

#### Deploy

```bash
# Create .env file with secrets
cat > .env <<EOF
ORCHESTRATOR_APP_ID=2182121
ORCHESTRATOR_PRIVATE_KEY="$(cat path/to/private-key.pem)"
BRIDGE_HMAC_SECRET="$(openssl rand -hex 32)"
BRIDGE_OWNER_REPO=teano-uTTu-9788/AiCan_2.0
EOF

# Start services
docker-compose up -d

# Check logs
docker-compose logs -f bridge
```

### Option 3: Kubernetes

For production deployments with high availability.

#### Kubernetes Manifests

**bridge-deployment.yaml:**

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: trusted-bridge
  labels:
    app: trusted-bridge
spec:
  replicas: 2
  selector:
    matchLabels:
      app: trusted-bridge
  template:
    metadata:
      labels:
        app: trusted-bridge
    spec:
      containers:
      - name: bridge
        image: gcr.io/YOUR_PROJECT_ID/trusted-bridge:latest
        ports:
        - containerPort: 8080
        env:
        - name: ORCHESTRATOR_APP_ID
          value: "2182121"
        - name: BRIDGE_OWNER_REPO
          value: "teano-uTTu-9788/AiCan_2.0"
        - name: ORCHESTRATOR_PRIVATE_KEY
          valueFrom:
            secretKeyRef:
              name: bridge-secrets
              key: orchestrator-private-key
        - name: BRIDGE_HMAC_SECRET
          valueFrom:
            secretKeyRef:
              name: bridge-secrets
              key: hmac-secret
        - name: REDIS_URL
          value: "redis://redis-service:6379/0"
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
          limits:
            memory: "512Mi"
            cpu: "500m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8080
          initialDelaySeconds: 10
          periodSeconds: 30
        readinessProbe:
          httpGet:
            path: /health
            port: 8080
          initialDelaySeconds: 5
          periodSeconds: 10
---
apiVersion: v1
kind: Service
metadata:
  name: trusted-bridge
spec:
  selector:
    app: trusted-bridge
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8080
  type: LoadBalancer
```

#### Deploy to Kubernetes

```bash
# Create secrets
kubectl create secret generic bridge-secrets \
  --from-file=orchestrator-private-key=path/to/key.pem \
  --from-literal=hmac-secret="$(openssl rand -hex 32)"

# Deploy
kubectl apply -f bridge-deployment.yaml

# Check status
kubectl get pods -l app=trusted-bridge
kubectl logs -f deployment/trusted-bridge
```

## Configuration

### Required Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `ORCHESTRATOR_APP_ID` | GitHub App ID | `2182121` |
| `ORCHESTRATOR_PRIVATE_KEY` | GitHub App private key (PEM) | Contents of `.pem` file |
| `BRIDGE_HMAC_SECRET` | HMAC secret for request verification | Strong random string |
| `BRIDGE_OWNER_REPO` | Target repository | `teano-uTTu-9788/AiCan_2.0` |

### Optional Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `REDIS_URL` | Redis connection string for replay protection | None (replay protection disabled) |
| `PORT` | HTTP server port | `8080` |

## Testing

### Local Testing

```bash
# Install dependencies
pip install -r bridge/requirements.txt

# Set environment variables
export ORCHESTRATOR_APP_ID=2182121
export ORCHESTRATOR_PRIVATE_KEY="$(cat path/to/key.pem)"
export BRIDGE_HMAC_SECRET="test-secret"
export BRIDGE_OWNER_REPO=teano-uTTu-9788/AiCan_2.0

# Run Flask development server
python bridge/app.py
```

### Test Harness

Use the provided test harness to validate the deployment:

```bash
# Set test configuration
export BRIDGE_URL="https://your-bridge-url.example.com/v1/outbox/submit"
export BRIDGE_HMAC_SECRET="your-secret"

# Run tests
python bridge/test_harness.py
```

The test harness validates:
- Health check endpoint
- Valid request handling
- HMAC signature verification
- JSON Schema validation
- Path restriction enforcement
- Replay protection
- Timestamp validation

## Security Considerations

### 1. Secret Management

**Never commit secrets to version control!**

- Use environment variables or secret management services
- Rotate secrets regularly (at least quarterly)
- Use different secrets for staging vs. production

### 2. Network Security

- Deploy behind a firewall or VPC
- Use HTTPS/TLS for all connections
- Consider IP allowlisting for known GG instances
- Enable Cloud Armor or WAF for DDoS protection

### 3. GitHub App Permissions

The GitHub App should have minimal permissions:
- ✅ Contents: Read & Write (for creating branches/files)
- ✅ Pull Requests: Read & Write (for creating PRs)
- ❌ Administration: No
- ❌ Workflows: No (prevented by path restrictions)

### 4. Path Restrictions

The service enforces strict path restrictions:
- **Allowed:** `DevAge/coordination/*`
- **Forbidden:** `.github/`, `workflows/`, `secrets/`

### 5. Rate Limiting

Consider implementing rate limiting:
```python
from flask_limiter import Limiter

limiter = Limiter(
    app,
    key_func=lambda: request.headers.get("X-Real-IP"),
    default_limits=["100 per hour"]
)
```

## Monitoring

### Health Check

The service exposes a `/health` endpoint that returns:

```json
{
  "status": "healthy",
  "redis": true,
  "schema_loaded": true,
  "github_app_configured": true,
  "hmac_configured": true
}
```

### Logging

The service logs important events:
- Request authentication attempts
- Schema validation failures
- Path restriction violations
- PR creation successes/failures
- Replay attack attempts

### Metrics (Optional)

Consider adding Prometheus metrics:
- Request count by status code
- Request duration histogram
- Authentication failure rate
- PR creation success rate

## Troubleshooting

### Issue: "Invalid signature" errors

**Cause:** HMAC secret mismatch between GG and bridge.

**Solution:**
1. Verify `BRIDGE_HMAC_SECRET` matches on both sides
2. Check request payload is not modified in transit
3. Ensure signature format is `sha256=<hex>`

### Issue: "Schema validation failed"

**Cause:** Request payload doesn't match schema.

**Solution:**
1. Check `message_schema.json` is loaded correctly
2. Verify request has all required fields
3. Check file paths start with `DevAge/coordination/`

### Issue: "Failed to get GitHub App token"

**Cause:** GitHub App credentials invalid or App not installed.

**Solution:**
1. Verify `ORCHESTRATOR_APP_ID` is correct
2. Check private key format (should be PEM with newlines)
3. Confirm GitHub App is installed on target repository
4. Check App permissions (Contents, Pull Requests)

### Issue: Redis connection failures

**Cause:** Redis not available or URL incorrect.

**Solution:**
1. Verify `REDIS_URL` format: `redis://host:port/db`
2. Check Redis is running and accessible
3. Test connection: `redis-cli -u $REDIS_URL ping`
4. Note: Redis is optional; service works without it

## Upgrading

### Rolling Update (Kubernetes)

```bash
# Update image
kubectl set image deployment/trusted-bridge \
  bridge=gcr.io/YOUR_PROJECT_ID/trusted-bridge:v2

# Monitor rollout
kubectl rollout status deployment/trusted-bridge
```

### Blue-Green Deployment (Cloud Run)

```bash
# Deploy new version with no traffic
gcloud run deploy trusted-bridge-v2 \
  --image gcr.io/YOUR_PROJECT_ID/trusted-bridge:v2 \
  --no-traffic

# Test new version
curl https://trusted-bridge-v2-XXX.run.app/health

# Migrate traffic
gcloud run services update-traffic trusted-bridge \
  --to-revisions trusted-bridge-v2=100
```

## Support

For issues or questions:
1. Check logs for error details
2. Run test harness to validate configuration
3. Review security considerations
4. Open an issue in the repository

## References

- [GitHub Apps Documentation](https://docs.github.com/en/developers/apps)
- [Flask Documentation](https://flask.palletsprojects.com/)
- [Google Cloud Run](https://cloud.google.com/run/docs)
- [JSON Schema](https://json-schema.org/)
