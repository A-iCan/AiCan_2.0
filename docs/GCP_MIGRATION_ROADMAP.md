# GCP Migration & Full Automation Roadmap

**Status**: Planning → Implementation
**Owner**: CC (Claude Code)
**Target**: 100% GCP runtime + full CI/CD automation

---

## Executive Summary

**Current Reality**:
- ❌ Zero GCP runtime (no Cloud Run, no Artifact Registry, no deployed services)
- ❌ No working CI/CD to GCP (cloudbuild.yaml exists but never executed)
- ❌ No GCP Terraform (only AWS/Azure IaC exists)
- ⚠️ CI tests have escape hatches (`|| true`) that mask failures

**Target State**:
- ✅ Production API running on Cloud Run (us-central1)
- ✅ GitHub Actions → Artifact Registry → Cloud Run (full CD)
- ✅ Staging + Prod environments with promotion gates
- ✅ 100% GCP-native (Cloud SQL, Pub/Sub, Secret Manager)
- ✅ Terraform manages all infrastructure
- ✅ Observability with Cloud Logging, Monitoring, cost tracking

---

## Phase 0: Prerequisites (Week 1)

**Goal**: Establish foundation for GCP operations

### 0.1. GCP Project Setup

```bash
# Create GCP project (if not exists)
gcloud projects create aican-production-2025 --name="AiCan Production"

# Set default project
gcloud config set project aican-production-2025

# Enable required APIs
gcloud services enable \
  cloudbuild.googleapis.com \
  run.googleapis.com \
  artifactregistry.googleapis.com \
  secretmanager.googleapis.com \
  cloudresourcemanager.googleapis.com \
  iam.googleapis.com \
  compute.googleapis.com
```

### 0.2. Artifact Registry Setup

```bash
# Create Docker repository
gcloud artifacts repositories create aican-repo \
  --repository-format=docker \
  --location=us-central1 \
  --description="AiCan production images"

# Configure Docker auth
gcloud auth configure-docker us-central1-docker.pkg.dev
```

### 0.3. Secret Manager Initial Secrets

```bash
# Create placeholder secrets (replace with real values)
echo -n "sk-ant-..." | gcloud secrets create anthropic-api-key --data-file=-
echo -n "sk-..." | gcloud secrets create openai-api-key --data-file=-
echo -n "..." | gcloud secrets create google-ai-api-key --data-file=-
```

### 0.4. Service Accounts & IAM

```bash
# Create CI/CD service account
gcloud iam service-accounts create aican-cicd \
  --display-name="AiCan CI/CD Service Account"

# Grant permissions
gcloud projects add-iam-policy-binding aican-production-2025 \
  --member="serviceAccount:aican-cicd@aican-production-2025.iam.gserviceaccount.com" \
  --role="roles/cloudbuild.builds.builder"

gcloud projects add-iam-policy-binding aican-production-2025 \
  --member="serviceAccount:aican-cicd@aican-production-2025.iam.gserviceaccount.com" \
  --role="roles/run.admin"

gcloud projects add-iam-policy-binding aican-production-2025 \
  --member="serviceAccount:aican-cicd@aican-production-2025.iam.gserviceaccount.com" \
  --role="roles/artifactregistry.writer"

# Create runtime service account
gcloud iam service-accounts create aican-runtime \
  --display-name="AiCan Runtime Service Account"

# Grant secret access
gcloud secrets add-iam-policy-binding anthropic-api-key \
  --member="serviceAccount:aican-runtime@aican-production-2025.iam.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"

gcloud secrets add-iam-policy-binding openai-api-key \
  --member="serviceAccount:aican-runtime@aican-production-2025.iam.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"

gcloud secrets add-iam-policy-binding google-ai-api-key \
  --member="serviceAccount:aican-runtime@aican-production-2025.iam.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

**Deliverable**: `scripts/gcp-bootstrap.sh` that automates above

---

## Phase 1: Infrastructure as Code (Week 1-2)

**Goal**: Create Terraform modules for all GCP resources

### 1.1. Directory Structure

```
infra/gcp/terraform/
├── main.tf
├── variables.tf
├── outputs.tf
├── terraform.tfvars.example
├── modules/
│   ├── artifact_registry/
│   │   ├── main.tf
│   │   ├── variables.tf
│   │   └── outputs.tf
│   ├── cloud_run/
│   │   ├── main.tf
│   │   ├── variables.tf
│   │   └── outputs.tf
│   ├── secret_manager/
│   │   ├── main.tf
│   │   ├── variables.tf
│   │   └── outputs.tf
│   └── iam/
│       ├── main.tf
│       ├── variables.tf
│       └── outputs.tf
└── environments/
    ├── staging.tfvars
    └── production.tfvars
```

### 1.2. Core Terraform Resources

**File**: `infra/gcp/terraform/main.tf`

```hcl
terraform {
  required_version = ">= 1.6.0"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }

  backend "gcs" {
    bucket = "aican-terraform-state"
    prefix = "terraform/state"
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

# Artifact Registry
module "artifact_registry" {
  source = "./modules/artifact_registry"

  project_id = var.project_id
  region     = var.region
}

# Cloud Run - Staging
module "cloud_run_staging" {
  source = "./modules/cloud_run"

  project_id       = var.project_id
  region           = var.region
  service_name     = "aican-api-staging"
  image            = var.staging_image
  service_account  = module.iam.runtime_sa_email
  env_vars         = var.staging_env_vars
  secret_env_vars  = var.secret_env_vars
  max_instances    = 10
  min_instances    = 0
}

# Cloud Run - Production
module "cloud_run_production" {
  source = "./modules/cloud_run"

  project_id       = var.project_id
  region           = var.region
  service_name     = "aican-api-production"
  image            = var.production_image
  service_account  = module.iam.runtime_sa_email
  env_vars         = var.production_env_vars
  secret_env_vars  = var.secret_env_vars
  max_instances    = 100
  min_instances    = 1
}

# Secret Manager
module "secrets" {
  source = "./modules/secret_manager"

  project_id = var.project_id
  secrets = [
    "anthropic-api-key",
    "openai-api-key",
    "google-ai-api-key"
  ]
}

# IAM
module "iam" {
  source = "./modules/iam"

  project_id = var.project_id
}
```

**Deliverable**: Complete Terraform setup that can recreate entire stack

---

## Phase 2: CI Pipeline (Week 2)

**Goal**: Strict PR validation with no escape hatches

### 2.1. Fix Existing CI Workflow

**File**: `.github/workflows/ci.yml`

```yaml
name: CI - Strict Gate

on:
  pull_request:
    branches: [ main, 'claude/**' ]

permissions:
  contents: read
  pull-requests: write
  security-events: write

jobs:
  lint:
    name: Lint & Type Check
    runs-on: ubuntu-latest
    timeout-minutes: 10

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python 3.11
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"
          cache: 'pip'

      - name: Install dependencies
        run: make install

      - name: Lint with Ruff
        run: make lint  # NO || true

      - name: Type check with mypy
        run: make typecheck  # NO || true

  test:
    name: Unit Tests
    runs-on: ubuntu-latest
    timeout-minutes: 15

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python 3.11
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"
          cache: 'pip'

      - name: Install dependencies
        run: make install

      - name: Run tests with coverage
        run: make test-cov  # NO || true

      - name: Upload coverage to Codecov
        uses: codecov/codecov-action@v4
        with:
          files: ./coverage.xml
          fail_ci_if_error: true  # Changed to true

  security:
    name: Security Scan
    runs-on: ubuntu-latest
    timeout-minutes: 10

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python 3.11
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Install dependencies
        run: make install

      - name: Bandit security scan
        run: make security

      - name: Trivy filesystem scan
        uses: aquasecurity/trivy-action@master
        with:
          scan-type: 'fs'
          scan-ref: '.'
          format: 'sarif'
          output: 'trivy-results.sarif'
          severity: 'CRITICAL,HIGH'

      - name: Upload Trivy results to GitHub Security tab
        uses: github/codeql-action/upload-sarif@v3
        with:
          sarif_file: 'trivy-results.sarif'

  docker-build:
    name: Docker Build Test
    runs-on: ubuntu-latest
    timeout-minutes: 15

    steps:
      - uses: actions/checkout@v4

      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v3

      - name: Build production image
        uses: docker/build-push-action@v5
        with:
          context: .
          file: Dockerfile.production
          push: false
          tags: aican-api:test
          cache-from: type=gha
          cache-to: type=gha,mode=max

  gate:
    name: CI Gate
    runs-on: ubuntu-latest
    needs: [lint, test, security, docker-build]
    if: always()

    steps:
      - name: Check all jobs passed
        if: |
          needs.lint.result != 'success' ||
          needs.test.result != 'success' ||
          needs.security.result != 'success' ||
          needs.docker-build.result != 'success'
        run: |
          echo "❌ CI Gate FAILED"
          echo "Lint: ${{ needs.lint.result }}"
          echo "Test: ${{ needs.test.result }}"
          echo "Security: ${{ needs.security.result }}"
          echo "Docker Build: ${{ needs.docker-build.result }}"
          exit 1

      - name: All checks passed
        run: echo "✅ CI Gate PASSED - Ready to merge"
```

**Key Changes**:
- Remove all `|| true` / `|| echo` escape hatches
- Add strict gate job that fails if ANY job fails
- Add timeout to prevent runaway jobs
- Use proper cache strategies

---

## Phase 3: CD Pipeline (Week 3)

**Goal**: Automated deployment to staging on merge, manual promotion to prod

### 3.1. GitHub Actions CD Workflow

**File**: `.github/workflows/cd.yml`

```yaml
name: CD - Deploy to GCP

on:
  push:
    branches: [ main ]
  workflow_dispatch:
    inputs:
      environment:
        description: 'Environment to deploy'
        required: true
        type: choice
        options:
          - staging
          - production

env:
  PROJECT_ID: aican-production-2025
  REGION: us-central1
  REGISTRY: us-central1-docker.pkg.dev
  REPO: aican-repo
  IMAGE_NAME: aican-api

permissions:
  contents: read
  id-token: write

jobs:
  build-and-push:
    name: Build & Push to Artifact Registry
    runs-on: ubuntu-latest
    timeout-minutes: 20
    outputs:
      image_digest: ${{ steps.build.outputs.digest }}
      image_tag: ${{ steps.meta.outputs.tags }}

    steps:
      - name: Checkout code
        uses: actions/checkout@v4

      - name: Authenticate to Google Cloud
        uses: google-github-actions/auth@v2
        with:
          workload_identity_provider: ${{ secrets.GCP_WORKLOAD_IDENTITY_PROVIDER }}
          service_account: ${{ secrets.GCP_SERVICE_ACCOUNT }}

      - name: Set up Cloud SDK
        uses: google-github-actions/setup-gcloud@v2

      - name: Configure Docker for Artifact Registry
        run: gcloud auth configure-docker ${{ env.REGION }}-docker.pkg.dev --quiet

      - name: Docker metadata
        id: meta
        uses: docker/metadata-action@v5
        with:
          images: ${{ env.REGISTRY }}/${{ env.PROJECT_ID }}/${{ env.REPO }}/${{ env.IMAGE_NAME }}
          tags: |
            type=sha,prefix={{branch}}-
            type=ref,event=branch
            type=raw,value=latest,enable={{is_default_branch}}

      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v3

      - name: Build and push
        id: build
        uses: docker/build-push-action@v5
        with:
          context: .
          file: Dockerfile.production
          push: true
          tags: ${{ steps.meta.outputs.tags }}
          cache-from: type=gha
          cache-to: type=gha,mode=max

  deploy-staging:
    name: Deploy to Staging
    runs-on: ubuntu-latest
    needs: build-and-push
    timeout-minutes: 10
    environment:
      name: staging
      url: ${{ steps.deploy.outputs.url }}

    steps:
      - name: Checkout code
        uses: actions/checkout@v4

      - name: Authenticate to Google Cloud
        uses: google-github-actions/auth@v2
        with:
          workload_identity_provider: ${{ secrets.GCP_WORKLOAD_IDENTITY_PROVIDER }}
          service_account: ${{ secrets.GCP_SERVICE_ACCOUNT }}

      - name: Deploy to Cloud Run
        id: deploy
        uses: google-github-actions/deploy-cloudrun@v2
        with:
          service: aican-api-staging
          image: ${{ needs.build-and-push.outputs.image_tag }}
          region: ${{ env.REGION }}
          flags: |
            --service-account=aican-runtime@aican-production-2025.iam.gserviceaccount.com
            --set-env-vars=ENVIRONMENT=staging,LOG_LEVEL=info
            --set-secrets=ANTHROPIC_API_KEY=anthropic-api-key:latest,OPENAI_API_KEY=openai-api-key:latest,GOOGLE_AI_API_KEY=google-ai-api-key:latest
            --max-instances=10
            --min-instances=0
            --memory=2Gi
            --cpu=2
            --timeout=300

      - name: Smoke test staging
        run: |
          STAGING_URL="${{ steps.deploy.outputs.url }}"
          curl -f "${STAGING_URL}/health" || exit 1

  deploy-production:
    name: Deploy to Production
    runs-on: ubuntu-latest
    needs: [build-and-push, deploy-staging]
    if: github.event_name == 'workflow_dispatch' && github.event.inputs.environment == 'production'
    timeout-minutes: 10
    environment:
      name: production
      url: ${{ steps.deploy.outputs.url }}

    steps:
      - name: Checkout code
        uses: actions/checkout@v4

      - name: Authenticate to Google Cloud
        uses: google-github-actions/auth@v2
        with:
          workload_identity_provider: ${{ secrets.GCP_WORKLOAD_IDENTITY_PROVIDER }}
          service_account: ${{ secrets.GCP_SERVICE_ACCOUNT }}

      - name: Deploy to Cloud Run
        id: deploy
        uses: google-github-actions/deploy-cloudrun@v2
        with:
          service: aican-api-production
          image: ${{ needs.build-and-push.outputs.image_tag }}
          region: ${{ env.REGION }}
          flags: |
            --service-account=aican-runtime@aican-production-2025.iam.gserviceaccount.com
            --set-env-vars=ENVIRONMENT=production,LOG_LEVEL=warning
            --set-secrets=ANTHROPIC_API_KEY=anthropic-api-key:latest,OPENAI_API_KEY=openai-api-key:latest,GOOGLE_AI_API_KEY=google-ai-api-key:latest
            --max-instances=100
            --min-instances=1
            --memory=2Gi
            --cpu=2
            --timeout=300

      - name: Smoke test production
        run: |
          PROD_URL="${{ steps.deploy.outputs.url }}"
          curl -f "${PROD_URL}/health" || exit 1
```

**Key Features**:
- Automatic staging deployment on merge to main
- Manual production deployment via workflow_dispatch
- Uses Workload Identity Federation (no service account keys)
- Secrets mounted from Secret Manager (not env vars)
- Smoke tests after deployment
- Image tagged with git SHA for traceability

---

## Phase 4: Observability (Week 3-4)

**Goal**: Production-grade logging, metrics, alerts, cost tracking

### 4.1. Cloud Logging Integration

**File**: `aican/observability/gcp_logging.py`

```python
"""GCP Cloud Logging integration for production observability."""

import structlog
from google.cloud import logging as cloud_logging
from google.cloud.logging.handlers import CloudLoggingHandler

def configure_gcp_logging(project_id: str, service_name: str) -> None:
    """Configure structured logging to Cloud Logging."""
    client = cloud_logging.Client(project=project_id)
    handler = CloudLoggingHandler(client, name=service_name)

    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer()
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
```

### 4.2. Custom Metrics for Monetization

**File**: `aican/observability/metrics.py`

```python
"""Custom metrics for business intelligence and cost tracking."""

from google.cloud import monitoring_v3
from prometheus_client import Counter, Histogram, Gauge

# Business metrics
user_requests = Counter(
    'aican_user_requests_total',
    'Total requests per user',
    ['user_id', 'endpoint', 'agent_type']
)

llm_token_usage = Counter(
    'aican_llm_tokens_total',
    'Total LLM tokens consumed',
    ['user_id', 'provider', 'model', 'direction']  # direction: input/output
)

request_latency = Histogram(
    'aican_request_duration_seconds',
    'Request latency distribution',
    ['endpoint', 'agent_type'],
    buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0]
)

# Cost tracking
estimated_llm_cost = Counter(
    'aican_estimated_llm_cost_usd',
    'Estimated LLM cost in USD',
    ['user_id', 'provider', 'model']
)

# Capacity metrics
active_agents = Gauge(
    'aican_active_agents',
    'Number of active agent instances',
    ['agent_type']
)
```

### 4.3. Cloud Monitoring Dashboards (Terraform)

**File**: `infra/gcp/terraform/modules/monitoring/main.tf`

```hcl
resource "google_monitoring_dashboard" "aican_overview" {
  dashboard_json = jsonencode({
    displayName = "AiCan Production Overview"
    mosaicLayout = {
      columns = 12
      tiles = [
        {
          width  = 6
          height = 4
          widget = {
            title = "Request Rate (QPM)"
            xyChart = {
              dataSets = [{
                timeSeriesQuery = {
                  timeSeriesFilter = {
                    filter = "resource.type=\"cloud_run_revision\" resource.labels.service_name=\"aican-api-production\" metric.type=\"run.googleapis.com/request_count\""
                    aggregation = {
                      alignmentPeriod  = "60s"
                      perSeriesAligner = "ALIGN_RATE"
                    }
                  }
                }
              }]
            }
          }
        },
        {
          width  = 6
          height = 4
          widget = {
            title = "P95 Latency"
            xyChart = {
              dataSets = [{
                timeSeriesQuery = {
                  timeSeriesFilter = {
                    filter = "resource.type=\"cloud_run_revision\" resource.labels.service_name=\"aican-api-production\" metric.type=\"run.googleapis.com/request_latencies\""
                    aggregation = {
                      alignmentPeriod    = "60s"
                      perSeriesAligner   = "ALIGN_DELTA"
                      crossSeriesReducer = "REDUCE_PERCENTILE_95"
                    }
                  }
                }
              }]
            }
          }
        },
        {
          width  = 6
          height = 4
          widget = {
            title = "Error Rate (%)"
            xyChart = {
              dataSets = [{
                timeSeriesQuery = {
                  timeSeriesFilter = {
                    filter = "resource.type=\"cloud_run_revision\" resource.labels.service_name=\"aican-api-production\" metric.type=\"run.googleapis.com/request_count\" metric.labels.response_code_class=\"5xx\""
                    aggregation = {
                      alignmentPeriod  = "60s"
                      perSeriesAligner = "ALIGN_RATE"
                    }
                  }
                }
              }]
            }
          }
        }
      ]
    }
  })
}

resource "google_monitoring_alert_policy" "high_error_rate" {
  display_name = "AiCan - High Error Rate"
  combiner     = "OR"

  conditions {
    display_name = "Error rate > 5%"

    condition_threshold {
      filter          = "resource.type=\"cloud_run_revision\" resource.labels.service_name=\"aican-api-production\" metric.type=\"run.googleapis.com/request_count\" metric.labels.response_code_class=\"5xx\""
      duration        = "300s"
      comparison      = "COMPARISON_GT"
      threshold_value = 0.05

      aggregations {
        alignment_period   = "60s"
        per_series_aligner = "ALIGN_RATE"
      }
    }
  }

  notification_channels = [google_monitoring_notification_channel.email.id]
}

resource "google_monitoring_notification_channel" "email" {
  display_name = "AiCan Alerts Email"
  type         = "email"

  labels = {
    email_address = var.alert_email
  }
}
```

### 4.4. Cost Tracking & Budget Alerts

**File**: `infra/gcp/terraform/modules/billing/main.tf`

```hcl
resource "google_billing_budget" "monthly_budget" {
  billing_account = var.billing_account_id
  display_name    = "AiCan Monthly Budget"

  budget_filter {
    projects = ["projects/${var.project_id}"]
  }

  amount {
    specified_amount {
      currency_code = "USD"
      units         = var.monthly_budget_usd
    }
  }

  threshold_rules {
    threshold_percent = 0.5
  }

  threshold_rules {
    threshold_percent = 0.9
  }

  threshold_rules {
    threshold_percent = 1.0
  }

  all_updates_rule {
    monitoring_notification_channels = [
      google_monitoring_notification_channel.budget_alerts.id
    ]
  }
}
```

---

## Phase 5: Testing & Validation (Week 4)

**Goal**: Verify system meets "full automation + GCP migration" criteria

### 5.1. Validation Checklist

Run this **exact** script to verify compliance:

**File**: `scripts/validate-gcp-migration.sh`

```bash
#!/bin/bash
set -euo pipefail

echo "🔍 Validating GCP Migration & Full Automation"
echo "=============================================="

ERRORS=0

# 1. Build & Deploy
echo "✓ Checking CI/CD pipelines..."
if ! gh workflow view cd.yml &>/dev/null; then
  echo "❌ CD workflow not found"
  ((ERRORS++))
fi

# 2. GCP-only runtime
echo "✓ Checking Cloud Run services..."
STAGING=$(gcloud run services describe aican-api-staging --region=us-central1 --format='value(status.url)' 2>/dev/null || echo "")
PROD=$(gcloud run services describe aican-api-production --region=us-central1 --format='value(status.url)' 2>/dev/null || echo "")

if [ -z "$STAGING" ]; then
  echo "❌ Staging service not deployed"
  ((ERRORS++))
fi

if [ -z "$PROD" ]; then
  echo "❌ Production service not deployed"
  ((ERRORS++))
fi

# 3. IaC coverage
echo "✓ Checking Terraform..."
if [ ! -d "infra/gcp/terraform" ]; then
  echo "❌ GCP Terraform not found"
  ((ERRORS++))
fi

# 4. Security
echo "✓ Checking secrets..."
SECRETS=$(gcloud secrets list --format='value(name)' | wc -l)
if [ "$SECRETS" -lt 3 ]; then
  echo "❌ Missing required secrets (found: $SECRETS, need: ≥3)"
  ((ERRORS++))
fi

# 5. Observability
echo "✓ Checking monitoring..."
DASHBOARDS=$(gcloud monitoring dashboards list --format='value(name)' | wc -l)
if [ "$DASHBOARDS" -lt 1 ]; then
  echo "❌ No monitoring dashboards configured"
  ((ERRORS++))
fi

# Final report
echo ""
echo "=============================================="
if [ $ERRORS -eq 0 ]; then
  echo "✅ ALL CHECKS PASSED - Migration complete"
  exit 0
else
  echo "❌ FAILED - $ERRORS issues found"
  exit 1
fi
```

---

## Phase 6: Production Hardening (Week 5)

**Goal**: Prod-ready security, reliability, DR

### 6.1. Security Hardening

- [ ] Enable VPC Service Controls
- [ ] Set up Cloud Armor for DDoS protection
- [ ] Configure Binary Authorization for image signing
- [ ] Enable audit logging for all services
- [ ] Implement least-privilege IAM with service account impersonation

### 6.2. Reliability

- [ ] Configure health checks with proper timeouts
- [ ] Set up Cloud CDN for static assets
- [ ] Implement circuit breakers in API client code
- [ ] Add request timeout and retry policies
- [ ] Configure autoscaling based on custom metrics

### 6.3. Disaster Recovery

- [ ] Document RTO/RPO requirements
- [ ] Set up Cloud SQL automated backups (if using)
- [ ] Test restore procedures
- [ ] Create runbook for incident response
- [ ] Set up multi-region failover (if needed)

---

## Success Metrics

**Objective Criteria** (no hand-waving):

| Metric | Target | Validation |
|--------|--------|------------|
| Deploy time (staging) | < 5 min | `time gh workflow run cd.yml` |
| P95 latency (prod) | < 1s | Cloud Monitoring dashboard |
| Error rate (prod) | < 1% | Alert policy threshold |
| Test coverage | ≥ 60% | `make test-cov` |
| Security scan | 0 HIGH/CRITICAL | Trivy in CI |
| Cost per 1000 requests | < $0.10 | BigQuery cost analysis |
| Recovery time (DR) | < 30 min | Runbook execution time |

---

## Timeline Summary

| Week | Phase | Deliverable |
|------|-------|-------------|
| 1 | Phase 0 + 1 | GCP project setup + Terraform foundation |
| 2 | Phase 2 | Strict CI pipeline (no escape hatches) |
| 3 | Phase 3 + 4 | CD pipeline + observability stack |
| 4 | Phase 5 | Full validation + testing |
| 5 | Phase 6 | Production hardening + DR |

**Total**: 5 weeks to production-grade GCP migration with full automation

---

## Next Actions (Priority Order)

1. **IMMEDIATE**: Run Phase 0 GCP setup commands
2. **TODAY**: Create `infra/gcp/terraform/` structure
3. **THIS WEEK**: Fix CI workflow (remove `|| true` escape hatches)
4. **NEXT WEEK**: Implement CD pipeline to staging

---

## Open Questions (Adversarial Mode)

1. **What's your monthly GCP budget?** (Need for budget alerts)
2. **Do you need multi-region?** (Impacts Terraform design)
3. **What's your DR RTO/RPO?** (Impacts backup strategy)
4. **Do you have paying users yet?** (Impacts monetization instrumentation priority)
5. **What's your team size?** (Impacts IAM design)

Answer these to refine the implementation.
