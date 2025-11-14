# Trusted Bridge Service

A secure Flask-based service that accepts authenticated directives from the GitHub Orchestrator (GG) and creates branches/PRs in the target repository using a GitHub App.

## Purpose

This bridge service closes the final GG → repository relay gap by providing a secure endpoint for automated PR creation while enforcing strict security controls.

## Architecture

```
┌─────────────────┐
│ GitHub          │
│ Orchestrator    │
│ (GG)            │
└────────┬────────┘
         │ HMAC-signed
         │ directive
         ▼
┌─────────────────┐
│ Trusted Bridge  │
│ (Flask Service) │
│                 │
│ - Auth Check    │
│ - Schema Valid. │
│ - Replay Protect│
│ - Path Restrict.│
└────────┬────────┘
         │ GitHub API
         │ (App token)
         ▼
┌─────────────────┐
│ Target Repo     │
│ (AiCan_2.0)     │
│                 │
│ Branch + PR     │
│ Created         │
└─────────────────┘
```

## Files

- **app.py** - Main Flask application with authentication, validation, and GitHub API integration
- **schema/message_schema.json** - JSON Schema for validating incoming directives
- **requirements.txt** - Python dependencies
- **test_harness.py** - Comprehensive test suite for the bridge endpoint
- **Dockerfile** - Container image definition for deployment
- **deploy.md** - Complete deployment guide for various platforms

## Security Features

### 1. HMAC-SHA256 Authentication
- All requests must include `X-Bridge-Signature` header
- Signature verified using shared secret (`BRIDGE_HMAC_SECRET`)
- Constant-time comparison prevents timing attacks

### 2. JSON Schema Validation
- Strict schema enforcement using JSON Schema Draft 7
- Validates request structure, data types, and constraints
- Rejects malformed or incomplete directives

### 3. Replay Protection
- Nonce-based deduplication (optional Redis backend)
- Timestamp validation (rejects requests > 5 minutes old)
- Prevents replay attacks and time-based exploits

### 4. Path Restrictions
- **Allowed:** Only writes to `DevAge/coordination/*`
- **Forbidden:** `.github/`, `workflows/`, `secrets/`
- Prevents workflow injection and secret exposure

### 5. GitHub App Isolation
- Uses GitHub App tokens (not personal access tokens)
- Limited permissions: Contents (R/W), Pull Requests (R/W)
- **Cannot merge PRs** - only creates branches and PRs

## Quick Start

### Local Development

```bash
# Install dependencies
pip install -r bridge/requirements.txt

# Set environment variables
export ORCHESTRATOR_APP_ID=2182121
export ORCHESTRATOR_PRIVATE_KEY="$(cat path/to/private-key.pem)"
export BRIDGE_HMAC_SECRET="$(openssl rand -hex 32)"
export BRIDGE_OWNER_REPO=teano-uTTu-9788/AiCan_2.0

# Run Flask development server
python bridge/app.py
```

Server starts on http://localhost:8080

### Docker

```bash
# Build image
docker build -t trusted-bridge:latest -f bridge/Dockerfile .

# Run container
docker run -p 8080:8080 \
  -e ORCHESTRATOR_APP_ID=2182121 \
  -e ORCHESTRATOR_PRIVATE_KEY="$(cat path/to/key.pem)" \
  -e BRIDGE_HMAC_SECRET="your-secret" \
  -e BRIDGE_OWNER_REPO=teano-uTTu-9788/AiCan_2.0 \
  trusted-bridge:latest
```

### Testing

```bash
# Set test configuration
export BRIDGE_URL="http://localhost:8080/v1/outbox/submit"
export BRIDGE_HMAC_SECRET="your-secret"

# Run test harness
python bridge/test_harness.py
```

## API Reference

### Health Check

**GET** `/health`

Returns service health status.

**Response:**
```json
{
  "status": "healthy",
  "redis": true,
  "schema_loaded": true,
  "github_app_configured": true,
  "hmac_configured": true
}
```

### Submit Directive

**POST** `/v1/outbox/submit`

Accepts authenticated GG directive to create branch and PR.

**Headers:**
- `Content-Type: application/json`
- `X-Bridge-Signature: sha256=<hex>` (HMAC-SHA256 of request body)

**Request Body:**
```json
{
  "nonce": "unique-request-id-12345",
  "timestamp": 1234567890,
  "directive": {
    "action": "create_pr",
    "branch_name": "orchestrator/feature-xyz",
    "files": [
      {
        "path": "DevAge/coordination/task.json",
        "content": "{\"task\": \"example\"}"
      }
    ],
    "pr_title": "Automated task from GG",
    "pr_body": "This PR was created by the Trusted Bridge.\n\nCorrelation: xyz-123",
    "base_branch": "main"
  }
}
```

**Success Response (201):**
```json
{
  "status": "success",
  "pr_url": "https://github.com/owner/repo/pull/123",
  "audit": {
    "nonce": "unique-request-id-12345",
    "timestamp": 1234567890,
    "action": "create_pr"
  }
}
```

**Error Responses:**
- `401` - Invalid HMAC signature
- `400` - Invalid JSON or schema validation failure
- `403` - Replay detected or forbidden path
- `500` - GitHub API error

## Configuration

### Required Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `ORCHESTRATOR_APP_ID` | GitHub App ID | `2182121` |
| `ORCHESTRATOR_PRIVATE_KEY` | GitHub App private key (PEM format) | Contents of `.pem` file |
| `BRIDGE_HMAC_SECRET` | HMAC secret for request verification | Strong random string |
| `BRIDGE_OWNER_REPO` | Target repository (owner/repo) | `teano-uTTu-9788/AiCan_2.0` |

### Optional Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `REDIS_URL` | Redis connection string for replay protection | None (disabled) |
| `PORT` | HTTP server port | `8080` |

## Deployment

See [deploy.md](deploy.md) for complete deployment instructions including:
- Google Cloud Run
- Docker Compose
- Kubernetes
- Security best practices
- Monitoring and troubleshooting

## Testing

The test harness (`test_harness.py`) validates all security features:

1. ✅ Health check endpoint
2. ✅ Valid request handling
3. ✅ Invalid HMAC signature rejection
4. ✅ JSON Schema validation
5. ✅ Forbidden path rejection (`.github/` etc.)
6. ✅ Replay attack detection (with Redis)
7. ✅ Old timestamp rejection

Run the full test suite:

```bash
export BRIDGE_URL="https://your-bridge.run.app/v1/outbox/submit"
export BRIDGE_HMAC_SECRET="your-production-secret"
python bridge/test_harness.py
```

## Design Decisions

### Why Flask?
- Lightweight, simple, well-documented
- Easy to deploy on Cloud Run, Kubernetes, etc.
- Extensive ecosystem for extensions (rate limiting, metrics, etc.)

### Why HMAC instead of OAuth?
- Simpler for service-to-service authentication
- No token refresh/expiry management
- Constant-time comparison prevents timing attacks

### Why GitHub App instead of PAT?
- Fine-grained permissions (only Contents + PRs)
- Auditable as "bot" user
- Token auto-refresh via JWT
- Doesn't count against user rate limits

### Why only DevAge/coordination/?
- Prevents workflow injection (`.github/workflows/`)
- Prevents secret exposure
- Limits blast radius of compromised credentials
- Coordination files are low-risk, high-value

### Why no merge capability?
- Separation of concerns: bridge creates, humans/CI approve
- Reduces risk of automated merges breaking main
- Requires explicit approval workflow

## Monitoring

Recommended metrics to track:
- Request rate and latency (P50, P95, P99)
- Authentication failures (should be ~0)
- Schema validation failures (monitor for attacks)
- Path restriction violations (should be 0)
- PR creation success rate
- GitHub API rate limit usage

Example Prometheus metrics (not yet implemented):
```python
from prometheus_flask_exporter import PrometheusMetrics

metrics = PrometheusMetrics(app)

# Custom metrics
requests_by_status = Counter('bridge_requests_total', 'Total requests', ['status'])
pr_creation_duration = Histogram('bridge_pr_creation_duration_seconds', 'PR creation time')
```

## Security Considerations

### Threat Model

**Threats Mitigated:**
- ✅ Unauthorized directive execution (HMAC auth)
- ✅ Replay attacks (nonce + timestamp)
- ✅ Workflow injection (path restrictions)
- ✅ Secret exposure (forbidden paths)
- ✅ Malformed payloads (JSON Schema)

**Residual Risks:**
- ⚠️ Compromised HMAC secret = full access
  - Mitigation: Rotate regularly, use secret manager
- ⚠️ Malicious content in coordination files
  - Mitigation: Coordination files are low-risk; humans review PRs
- ⚠️ DDoS/resource exhaustion
  - Mitigation: Rate limiting (not yet implemented)

### Best Practices

1. **Never commit secrets** - Use environment variables or secret managers
2. **Rotate secrets quarterly** - Update `BRIDGE_HMAC_SECRET` and `ORCHESTRATOR_PRIVATE_KEY`
3. **Monitor logs** - Watch for auth failures and path violations
4. **Enable Redis** - For production replay protection
5. **Use HTTPS** - Always deploy with TLS/SSL
6. **Limit network access** - Firewall/VPC, IP allowlisting
7. **Review PRs** - Don't blindly merge bridge-created PRs

## Troubleshooting

See [deploy.md](deploy.md) for detailed troubleshooting guides.

Common issues:
- **"Invalid signature"** → Check `BRIDGE_HMAC_SECRET` matches on both sides
- **"Schema validation failed"** → Verify request structure matches schema
- **"Failed to get GitHub App token"** → Check App credentials and installation
- **Redis connection failed** → Verify `REDIS_URL` or disable Redis

## Contributing

When modifying the bridge:
1. Update JSON Schema if request format changes
2. Add tests to `test_harness.py` for new features
3. Update security documentation
4. Bump version in comments/logs
5. Test in staging before production deployment

## License

See repository LICENSE file.

## References

- [GitHub Apps Documentation](https://docs.github.com/en/developers/apps)
- [Flask Documentation](https://flask.palletsprojects.com/)
- [JSON Schema Specification](https://json-schema.org/)
- [HMAC Best Practices](https://www.rfc-editor.org/rfc/rfc2104)
- [SOP v14.0](../SOP_v14.md)

---

**Correlation:** bridge-provision-20251026T0528Z  
**SOP:** v14.0  
**Priority:** P0
