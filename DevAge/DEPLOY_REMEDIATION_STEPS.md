# Deployment Remediation Steps

**Issue:** Missing IAM permissions to deploy to Cloud Run  
**User:** theanhbach@gmail.com  
**Project:** aican-render  
**Required Role:** roles/run.admin  

---

## Immediate Options

### Option 1: Grant IAM Role (Recommended)

**If you have another account with project owner privileges:**
```bash
gcloud projects add-iam-policy-binding aican-render \
  --member=user:theanhbach@gmail.com \
  --role=roles/run.admin
```

### Option 2: Use Current Project

**Deploy to existing `gen-lang-client-0749691400` project instead:**

1. Modify script:
```bash
# Change line 55 in deploy-render-service-fix.sh
TARGET_PROJECT="gen-lang-client-0749691400"  # Use current project
```

2. Run modified script:
```bash
./deploy-render-service-fix.sh
```

### Option 3: Create New Cloud Run Service

**If you have permissions to create services:**
```bash
# Switch back to gen-lang-client project
gcloud config set project gen-lang-client-0749691400

# Deploy directly
cd render-service
gcloud run deploy aican-render \
  --source . \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --memory 2Gi \
  --cpu 2 \
  --timeout 600s \
  --set-env-vars "NODE_ENV=production,YT_OFF=false"
```

---

## Recommended Approach

**Use Option 2** (deploy to current project) as quickest path to validation:

1. Fixes are ready in code
2. Current project is accessible
3. No permission issues
4. Quick to test

**Then configure Vercel:**
```bash
# Get service URL
SERVICE_URL=$(gcloud run services describe aican-render \
  --region us-central1 \
  --project gen-lang-client-0749691400 \
  --format 'value(status.url)')

# Set in Vercel
# RENDER_SERVICE_URL=$SERVICE_URL/render
```

---

## Test After Deployment

```bash
# Health check
curl $SERVICE_URL/health

# Test video generation
curl -X POST $SERVICE_URL/render \
  -H 'Content-Type: application/json' \
  -d '{"manifest":{"image":["data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="],"audio":[null],"transcript":["Test"]}}'
```


