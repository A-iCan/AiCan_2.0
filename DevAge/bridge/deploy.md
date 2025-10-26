# Trusted Bridge - Deployment Instructions (minimal)

This document describes a minimal secure deployment for the Trusted Bridge service.

## Prerequisites:
- You have the GitHub App `AiCan-Orchestrator` App ID and private key (.pem).
- You have set the following environment variables in your deployment environment:
  - `ORCHESTRATOR_APP_ID` (e.g., 2182121)
  - `ORCHESTRATOR_PRIVATE_KEY` (contents of the .pem file)
  - `BRIDGE_HMAC_SECRET` (a random hex string used to sign messages)
  - `BRIDGE_OWNER_REPO` (optional; default `teano-uTTu-9788/AiCan_2.0`)
  - `REDIS_URL` (recommended for replay protection; optional for dev)
  - `GITHUB_API_URL` (optional; set if using GitHub Enterprise)

## Recommended production deployments:
- **Google Cloud Run (recommended for ease):**
  1. Build a container (Dockerfile below).
  2. Deploy to Cloud Run with HTTPS, set the environment variables in the service settings.
  3. Configure IAM so only authorized principals can call the service OR use Cloud Endpoints / API Gateway and require an API key.
  4. Optionally front the service with a WAF, and enable logging to Cloud Logging.

- **AWS (Lambda + API Gateway):**
  1. Package the app with a WSGI adapter (e.g., AWS Lambda + Zappa or AWS SAM) or use a container image for Lambda.
  2. Use API Gateway with a custom domain and TLS.
  3. Store secrets in AWS Secrets Manager and inject as environment variables.

### Dockerfile (example):
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV PORT=8080
CMD ["python", "app.py"]
```

## Security notes:

  - Use HTTPS only.
  - Use a strong `BRIDGE_HMAC_SECRET` and keep it secret (store in secret manager).
  - Limit inbound IPs if possible or require mutual TLS.
  - Use Redis with authentication for replay protection.
  - Do NOT store `ORCHESTRATOR_PRIVATE_KEY` in public logs or in source control.

## Testing & rollout:

  - Deploy to a staging service and run the test harness (`test_harness.py`) against staging.
  - Verify that PRs are created in a sandbox repo before pointing to production repo.
