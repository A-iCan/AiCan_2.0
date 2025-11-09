# Secret Manager Setup Guide for Cloud Run

**SOP v25.1 Compliant**  
**Framework:** NNP, F2S2, H0M

## Overview

Store all API keys in Google Cloud Secret Manager and mount them as environment variables in Cloud Run. This eliminates token prompts and keeps credentials secure.

## Step 1: Create Secrets in Secret Manager

```bash
# Set variables
PROJECT_ID=your-project-id
REGION=us-west1

# Primary: Google AI Studio API Key
echo -n "YOUR_GOOGLE_AI_STUDIO_API_KEY" | gcloud secrets create GOOGLE_AI_STUDIO_API_KEY \
  --project=$PROJECT_ID \
  --data-file=-

# Optional: Anthropic API Key (if needed later)
echo -n "YOUR_ANTHROPIC_API_KEY" | gcloud secrets create ANTHROPIC_API_KEY \
  --project=$PROJECT_ID \
  --data-file=-

# Optional: OpenAI API Key (if needed later)
echo -n "YOUR_OPENAI_API_KEY" | gcloud secrets create OPENAI_API_KEY \
  --project=$PROJECT_ID \
  --data-file=-
```

## Step 2: Grant Cloud Run Service Account Access

```bash
# Get service account email
SA_EMAIL="bsx-coach@${PROJECT_ID}.iam.gserviceaccount.com"

# Grant secret accessor role
gcloud secrets add-iam-policy-binding GOOGLE_AI_STUDIO_API_KEY \
  --project=$PROJECT_ID \
  --member="serviceAccount:${SA_EMAIL}" \
  --role="roles/secretmanager.secretAccessor"

# Repeat for other secrets if created
gcloud secrets add-iam-policy-binding ANTHROPIC_API_KEY \
  --project=$PROJECT_ID \
  --member="serviceAccount:${SA_EMAIL}" \
  --role="roles/secretmanager.secretAccessor" || true

gcloud secrets add-iam-policy-binding OPENAI_API_KEY \
  --project=$PROJECT_ID \
  --member="serviceAccount:${SA_EMAIL}" \
  --role="roles/secretmanager.secretAccessor" || true
```

## Step 3: Update Cloud Run Service to Mount Secrets

```bash
# Update Cloud Run service to mount secrets as env vars
gcloud run services update bsx-coach \
  --project=$PROJECT_ID \
  --region=$REGION \
  --update-secrets=GOOGLE_AI_STUDIO_API_KEY=GOOGLE_AI_STUDIO_API_KEY:latest \
  --update-secrets=ANTHROPIC_API_KEY=ANTHROPIC_API_KEY:latest \
  --update-secrets=OPENAI_API_KEY=OPENAI_API_KEY:latest
```

## Step 4: Update cloudbuild.yaml (Optional - for CI/CD)

Add secret mounting to Cloud Build if deploying via CI:

```yaml
steps:
  # ... existing steps ...
  - name: gcr.io/google.com/cloudsdktool/cloud-sdk
    entrypoint: gcloud
    args:
      - run
      - deploy
      - bsx-coach
      - --update-secrets=GOOGLE_AI_STUDIO_API_KEY=GOOGLE_AI_STUDIO_API_KEY:latest
```

## Step 5: Code Reads from Environment

Your code automatically reads from env vars:

```typescript
// server/src/simulate.ts
const GOOGLE_AI_STUDIO_API_KEY = process.env.GOOGLE_AI_STUDIO_API_KEY;
const ANTHROPIC_API_KEY = process.env.ANTHROPIC_API_KEY;
const OPENAI_API_KEY = process.env.OPENAI_API_KEY;

// No prompts, no hardcoded keys!
```

## Benefits

- ✅ **No token prompts** - Secrets loaded automatically
- ✅ **Secure** - Secrets never in code or images
- ✅ **Rotatable** - Update secrets without redeploying
- ✅ **Auditable** - All access logged in Cloud Audit Logs

## Verification

```bash
# Check secrets exist
gcloud secrets list --project=$PROJECT_ID

# Check service account permissions
gcloud secrets get-iam-policy GOOGLE_AI_STUDIO_API_KEY --project=$PROJECT_ID

# Verify Cloud Run service has secrets mounted
gcloud run services describe bsx-coach \
  --project=$PROJECT_ID \
  --region=$REGION \
  --format="value(spec.template.spec.containers[0].env)"
```

## Related Documentation

- `docs/CREDENTIAL_MANAGEMENT.md` - Credential management guide
- `server/src/simulate.ts` - Example code reading env vars
- Google Cloud: https://cloud.google.com/secret-manager/docs

---

**Last Updated:** 2025-11-09T08:55:00Z  
**Agent:** Cursor User 2  
**SOP Version:** v25.1

