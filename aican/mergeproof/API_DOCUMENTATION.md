# MergeProof SaaS API Documentation

## Overview

MergeProof is a production-grade CI/CD evaluation platform that provides intelligent decision-making for pull request merging with financial controls and multi-tenant isolation.

**Base URL (Production):** `https://mergeproof.example.com/v1`
**Base URL (Staging):** `https://staging-mergeproof.example.com/v1`

---

## Authentication

All API requests require Bearer token authentication.

### Example Header
```
Authorization: Bearer mp_a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6
```

---

## Endpoints

### 1. Register Repository

Create a new tenant and receive an API key.

**Endpoint:** `POST /mergeproof/register-repo`

**Request:**
```json
{
  "name": "acme-corp/payment-service",
  "description": "Payment processing microservice",
  "contact_email": "devops@acme.com"
}
```

**Response:**
```json
{
  "id": "tenant_123",
  "name": "acme-corp/payment-service",
  "api_key": "mp_a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6",
  "is_active": true,
  "created_at": "2025-11-22T10:00:00Z"
}
```

**Error Responses:**
- `400 Bad Request` - Missing required fields
- `409 Conflict` - Repository already registered

---

### 2. Evaluate CI Run

Get decision on whether to merge a pull request based on CI metrics.

**Endpoint:** `POST /mergeproof/evaluate-ci`

**Request:**
```json
{
  "repo_name": "acme-corp/payment-service",
  "commit_sha": "abc123def456abc123def456abc123def456abc1",
  "branch": "feature/new-payment-gateway",
  "pull_request_number": 4521,
  "test_count": 150,
  "test_passed": 145,
  "test_failed": 5,
  "test_skipped": 0,
  "duration_seconds": 62.5,
  "flake_score": 0.03,
  "coverage_percent": 92.3,
  "files_changed": 8,
  "lines_changed": 320
}
```

**Response:**
```json
{
  "evaluation_id": "eval_123_1700000000000",
  "decision": {
    "decision": "allow",
    "confidence": 95,
    "explanation": "All metrics meet production standards"
  },
  "signals": [
    {
      "name": "test_pass_rate",
      "value": 96.67,
      "status": "pass"
    },
    {
      "name": "test_reliability",
      "value": 0.97,
      "status": "pass"
    },
    {
      "name": "code_coverage",
      "value": 92.3,
      "status": "pass"
    },
    {
      "name": "change_scope",
      "value": 0.8,
      "status": "pass"
    }
  ],
  "recommendations": [
    "Monitor coverage on new files added",
    "Consider additional testing for flaky tests"
  ]
}
```

**Decision Values:**
- `allow` - Safe to merge (confidence ≥ 80%)
- `review` - Manual review recommended (confidence 50-80%)
- `block` - Do not merge (confidence ≤ 50%)

**Error Responses:**
- `400 Bad Request` - Invalid input data
- `401 Unauthorized` - Missing authentication
- `403 Forbidden` - Invalid API key

---

### 3. Health Check

Verify API is operational and database connected.

**Endpoint:** `GET /mergeproof/health`

**Response:**
```json
{
  "status": "healthy",
  "database": "connected",
  "timestamp": "2025-11-22T10:00:00Z"
}
```

---

## Rate Limiting

- **Per-minute limit:** 100 requests
- **Per-hour limit:** 5,000 requests
- **Burst capacity:** 200 requests

When rate limited, the API returns `429 Too Many Requests`.

---

## Error Handling

### Standard Error Response

```json
{
  "error": "Invalid input",
  "message": "Missing required field: test_count",
  "status_code": 400
}
```

### Common Status Codes

| Code | Meaning |
|------|---------|
| 200 | Success |
| 400 | Bad Request (invalid input) |
| 401 | Unauthorized (missing auth) |
| 403 | Forbidden (invalid API key) |
| 429 | Too Many Requests (rate limit) |
| 500 | Internal Server Error |

---

## Python Client Example

```python
import httpx

BASE_URL = "https://mergeproof.example.com/v1"
API_KEY = "mp_your_api_key_here"

client = httpx.Client(
    base_url=BASE_URL,
    headers={"Authorization": f"Bearer {API_KEY}"}
)

# Evaluate a CI run
response = client.post(
    "/mergeproof/evaluate-ci",
    json={
        "repo_name": "acme-corp/payment-service",
        "commit_sha": "abc123...",
        "test_count": 100,
        "test_passed": 98,
        "test_failed": 2,
        "test_skipped": 0,
        "duration_seconds": 45.0,
        "flake_score": 0.02,
        "coverage_percent": 85.5,
        "files_changed": 5,
        "lines_changed": 120
    }
)

result = response.json()
if result["decision"]["decision"] == "allow":
    print("✅ Safe to merge!")
else:
    print(f"⚠️  Review needed: {result['decision']['explanation']}")
```

---

## Webhook Integration

Coming soon - automatic evaluation on GitHub/GitLab webhooks.

---

## Support

- **Email:** support@mergeproof.example.com
- **Slack:** #mergeproof channel in your workspace
- **Documentation:** https://docs.mergeproof.example.com

