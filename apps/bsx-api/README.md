# BSX API - Google Cloud Run Deployment

This directory contains the BSX API backend service, configured for production deployment to Google Cloud Run.

## Architecture

- **Runtime**: Node.js 20 with TypeScript
- **Framework**: Express.js
- **Deployment**: Google Cloud Run (containerized)
- **Registry**: Google Artifact Registry
- **CI/CD**: GitHub Actions with Workload Identity Federation (keyless auth)
- **Logging**: Structured JSON logs with Pino (Cloud Logging compatible)
- **Secrets**: Google Secret Manager (mounted as env vars)

## Quick Start

### Local Development

```bash
cd apps/bsx-api
npm install
npm run dev  # Runs on port 3000 with tsx
```

### Build for Production

```bash
npm run build  # Compiles TypeScript to dist/
npm start       # Runs dist/app.js on port 8080
```

### Docker Build

```bash
docker build -t bsx-api:latest .
docker run -p 8080:8080 bsx-api:latest
```

## Deployment

### Prerequisites

1. **Workload Identity Federation Setup**: Run the setup script:
   ```bash
   bash ops/scripts/setup-wif.sh
   ```

2. **Artifact Registry**: Repository should be created automatically by the setup script

3. **Secrets**: Create secrets in Secret Manager (see `docs/deployment/SECRET_MANAGER_SETUP.md`)

### Automated Deployment (GitHub Actions)

The workflow `.github/workflows/deploy-fullstack-gcp.yml` automatically:

1. Runs tests on push to `main`
2. Builds Docker image using Cloud Build
3. Pushes to Artifact Registry
4. Deploys to Cloud Run
5. Posts STATUS to Team Bus #525

**No manual steps required!** Just push to `main`.

### Manual Deployment

```bash
export PROJECT_ID="gen-lang-client-0749691400"
export REGION="us-central1"
export SERVICE_NAME="bsx-api"
export GAR_REPO="docker-images"

# Build and push
gcloud builds submit \
  --tag ${REGION}-docker.pkg.dev/${PROJECT_ID}/${GAR_REPO}/${SERVICE_NAME}:latest \
  .

# Deploy
gcloud run deploy ${SERVICE_NAME} \
  --image ${REGION}-docker.pkg.dev/${PROJECT_ID}/${GAR_REPO}/${SERVICE_NAME}:latest \
  --region ${REGION} \
  --platform managed \
  --allow-unauthenticated
```

## Configuration

### Environment Variables

- `PORT`: Server port (default: 8080, Cloud Run sets this automatically)
- `NODE_ENV`: Environment (production/development/test)
- `LOG_LEVEL`: Logging level (default: info)

### Secrets (from Secret Manager)

Secrets are mounted as environment variables in Cloud Run. See the workflow file for configuration.

## Logging

The application uses structured JSON logging with Pino. Logs are automatically ingested by Cloud Logging and can be queried:

```bash
# View recent logs
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=bsx-api" --limit 50

# Query structured fields
gcloud logging read 'jsonPayload.method="GET" AND jsonPayload.status=200' --limit 10
```

## Health Check

The service exposes a health check endpoint:

```bash
curl https://bsx-api-xxxxx.run.app/healthz
# Returns: {"ok":true}
```

## API Endpoints

- `GET /healthz` - Health check
- `POST /api/v1/arrange` - Arrange cards
- `POST /api/v1/simulate` - Simulate game
- `POST /api/v1/opponent` - Opponent actions

## Monitoring

- **Cloud Logging**: Structured logs with request/response metadata
- **Cloud Error Reporting**: Automatic error detection and grouping
- **Cloud Run Metrics**: Request count, latency, error rate (in Cloud Console)

## Troubleshooting

### Build Fails

- Check TypeScript compilation: `npm run build`
- Verify Dockerfile syntax
- Check Cloud Build logs in GCP Console

### Deployment Fails

- Verify WIF is configured correctly
- Check service account has required roles
- Review Cloud Run deployment logs

### Service Not Starting

- Check Cloud Run logs: `gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=bsx-api" --limit 20`
- Verify PORT environment variable (should be 8080)
- Check for missing dependencies

## Related Documentation

- [Deployment Blueprint](../../docs/deployment/GOOGLE_CLOUD_RUN_DEPLOYMENT_BLUEPRINT.md)
- [WIF Setup Guide](../../docs/deployment/WIF_SETUP_GUIDE.md)
- [Secret Manager Setup](../../docs/deployment/SECRET_MANAGER_SETUP.md)

