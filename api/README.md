# BSX Coach API Gateway Setup Guide

This guide explains how to deploy the BSX Coach API via Google Cloud API Gateway with Cloud Run backend.

## Prerequisites

- GCP Project with billing enabled
- Cloud Run service deployed (see `server/` directory)
- API Gateway API enabled
- Service Account with appropriate permissions

## Step 1: Deploy Cloud Run Service

```bash
# Build and deploy the Cloud Run service first
cd server
gcloud builds submit --tag gcr.io/$PROJECT_ID/bsx-coach
gcloud run deploy bsx-coach \
  --image gcr.io/$PROJECT_ID/bsx-coach \
  --region us-west1 \
  --platform managed \
  --allow-unauthenticated=false \
  --memory=2Gi \
  --cpu=2 \
  --max-instances=5
```

## Step 2: Update OpenAPI Spec

Edit `openapi-bsx.yaml`:

1. Replace `YOUR-GATEWAY-HOSTNAME` with your desired gateway hostname
2. Replace `COPY-OF-COPY-OF-BSX-HAND-ARRANGER-448945015343.us-west1.run.app` with your actual Cloud Run service URL

## Step 3: Deploy API Gateway

```bash
# Create the API Gateway config
gcloud api-gateway api-configs create bsx-config \
  --api=bsx-coach-api \
  --openapi-spec=openapi-bsx.yaml \
  --project=$PROJECT_ID \
  --backend-auth-service-account=SERVICE_ACCOUNT_EMAIL

# Create the API Gateway
gcloud api-gateway gateways create bsx-gateway \
  --api=bsx-coach-api \
  --api-config=bsx-config \
  --location=us-west1 \
  --project=$PROJECT_ID
```

## Step 4: Create API Keys

### Free Tier (30 requests/day)

```bash
gcloud alpha services api-keys create \
  --display-name="BSX Coach Free" \
  --api-target=service=bsx-gateway \
  --quota=30/day
```

### Pro Tier (5 req/min, 5000/day)

```bash
gcloud alpha services api-keys create \
  --display-name="BSX Coach Pro" \
  --api-target=service=bsx-gateway \
  --quota=5000/day \
  --quota-per-minute=5
```

### Ultra Tier (Enterprise - unlimited)

```bash
gcloud alpha services api-keys create \
  --display-name="BSX Coach Ultra" \
  --api-target=service=bsx-gateway
```

## Step 5: Configure IAM

Grant API Gateway service account permission to invoke Cloud Run:

```bash
# Get the service account email
GATEWAY_SA=$(gcloud api-gateway gateways describe bsx-gateway \
  --location=us-west1 \
  --format="value(serviceAccount)")

# Grant Cloud Run Invoker role
gcloud run services add-iam-policy-binding bsx-coach \
  --member="serviceAccount:$GATEWAY_SA" \
  --role="roles/run.invoker" \
  --region=us-west1
```

## Step 6: Test the API

```bash
# Test with Free tier key
curl -X POST https://YOUR-GATEWAY-HOSTNAME/api/v1/simulate \
  -H "x-api-key: YOUR_FREE_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "cards": ["As", "Kh", "Qd", "Jc", "Ts", "9h", "8d", "7c", "6s", "5h", "4d", "3c", "2s"],
    "sims": 8000,
    "opponents": 1,
    "opponentArchetype": "GTO"
  }'
```

## Step 7: Update AIS Frontend

Point the "Thorough" mode requests to the Gateway endpoint:

```typescript
// In your AIS frontend code
const API_GATEWAY_URL = 'https://YOUR-GATEWAY-HOSTNAME/api/v1/simulate';
const API_KEY = 'YOUR_API_KEY'; // Store securely

const response = await fetch(API_GATEWAY_URL, {
  method: 'POST',
  headers: {
    'x-api-key': API_KEY,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    cards: hand,
    sims: 8000,
    opponentArchetype: 'GTO'
  })
});
```

## Monitoring

- **API Gateway Metrics**: Cloud Console → API Gateway → Metrics
- **Cloud Run Metrics**: Cloud Console → Cloud Run → Metrics
- **Quota Usage**: Cloud Console → APIs & Services → Credentials → API Keys

## Troubleshooting

### 403 Forbidden
- Check API key is valid and has correct quota
- Verify IAM permissions on Cloud Run service

### 502 Bad Gateway
- Verify Cloud Run service is running
- Check API Gateway backend configuration
- Verify service account has `roles/run.invoker`

### Rate Limit Exceeded
- Check quota limits on API key
- Upgrade to Pro/Ultra tier for higher limits

## Security Best Practices

1. **Never commit API keys** to git
2. **Use Secret Manager** for sensitive values
3. **Enable Cloud Armor** for DDoS protection (optional)
4. **Rotate API keys** regularly
5. **Monitor usage** for abuse patterns

