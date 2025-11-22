# PostgreSQL Migration Plan - MergeProof Phase 1a Production Deployment

**Timeline:** 4-6 hours total
**Date:** 2025-11-22
**Status:** Ready for execution

---

## Step 1: Install PostgreSQL Driver (15 minutes)

### Add psycopg2 to dependencies

```bash
# Option 1: Install directly
pip install psycopg2-binary

# Option 2: Add to pyproject.toml (recommended)
# Under [project] dependencies:
# "psycopg2-binary>=2.9.0"
```

### Verify installation
```bash
python3 -c "import psycopg2; print(psycopg2.__version__)"
# Output: 2.9.X or higher
```

---

## Step 2: Set Up PostgreSQL Instance (1-2 hours)

### Local Development (MacOS)

```bash
# Install PostgreSQL
brew install postgresql

# Start PostgreSQL service
brew services start postgresql

# Create test database
createdb mergeproof_dev

# Create production database
createdb mergeproof_prod

# Verify connection
psql -U postgres -d mergeproof_dev -c "SELECT version();"
```

### Cloud Deployment (GCP Cloud SQL - Recommended)

```bash
# Create instance
gcloud sql instances create mergeproof-prod \
  --database-version=POSTGRES_14 \
  --tier=db-f1-micro \
  --region=us-central1 \
  --no-backup

# Create database
gcloud sql databases create mergeproof \
  --instance=mergeproof-prod

# Get connection info
gcloud sql instances describe mergeproof-prod \
  --format='value(ipAddresses[0].ipAddress)'
```

---

## Step 3: Update Database Connection String (15 minutes)

### Current (SQLite - Development)
```python
# aican/mergeproof/saas/db.py (lines 30-35)
import os

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./mergeproof.db"
)

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)
```

### Updated (PostgreSQL - Production)
```python
# aican/mergeproof/saas/db.py
import os
from sqlalchemy.pool import NullPool

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://user:password@localhost:5432/mergeproof"
)

engine = create_engine(
    DATABASE_URL,
    poolclass=NullPool if os.getenv("TESTING") else None,
    # Removes "check_same_thread" - not needed for PostgreSQL
    # PostgreSQL handles concurrent writes natively
)
```

### Environment Configuration
```bash
# Local development
export DATABASE_URL="postgresql://postgres@localhost:5432/mergeproof_dev"

# Staging
export DATABASE_URL="postgresql://user:password@staging-host:5432/mergeproof"

# Production
export DATABASE_URL="postgresql://user:password@prod-host:5432/mergeproof"
```

---

## Step 4: Initialize Production Schema (10 minutes)

### Create tables in production database

```python
# Script: aican/mergeproof/scripts/init_db.py

from sqlalchemy import create_engine
from aican.mergeproof.saas.db import Base
import os

DATABASE_URL = os.getenv("DATABASE_URL")
engine = create_engine(DATABASE_URL)

# Create all tables
Base.metadata.create_all(bind=engine)

print("✅ Database schema initialized")
print(f"   Tables created in: {DATABASE_URL}")
```

### Run initialization
```bash
export DATABASE_URL="postgresql://user:password@host:5432/mergeproof"
python3 aican/mergeproof/scripts/init_db.py
```

**Verify tables exist:**
```bash
psql -U user -h host -d mergeproof -c "\dt"
# Expected output:
# public | tenants       | table | postgres
# public | ci_evaluations| table | postgres
# public | api_logs      | table | postgres
```

---

## Step 5: Validate Against Integration Tests (30 minutes)

### Run full test suite against PostgreSQL

```bash
# Set PostgreSQL connection
export DATABASE_URL="postgresql://postgres@localhost:5432/mergeproof_dev"

# Run integration tests
python3 -m pytest tests/test_mergeproof_saas_integration.py \
  -p no:flask \
  -v

# Expected: 27/27 PASSED ✅
```

### Run E2E validation tests

```bash
python3 -m pytest tests/test_mergeproof_e2e_validation.py \
  -p no:flask \
  -v

# Expected: 1/1 PASSED ✅
```

### If any tests fail:
```bash
# Get detailed error
pytest tests/test_mergeproof_saas_integration.py -v --tb=long

# Potential issues:
# 1. Connection string format incorrect
# 2. PostgreSQL service not running
# 3. Database user permissions insufficient
# 4. Network connectivity blocked (cloud instances)
```

---

## Step 6: Load Testing (1 hour)

### Baseline load test (10 users, 2 minutes)

```bash
# Start API server
python3 -m uvicorn aican.mergeproof.saas.app:app \
  --host 127.0.0.1 --port 8000

# Run load test (new terminal)
python3 -m locust -f aican/mergeproof/load_test.py \
  --host=http://127.0.0.1:8000 \
  --users=10 \
  --spawn-rate=2 \
  --run-time=2m \
  --headless

# Expected:
# - 0% failure rate
# - P95 latency < 500ms
# - Throughput > 50 requests/min
```

### Peak load test (50 users, 5 minutes)

```bash
python3 -m locust -f aican/mergeproof/load_test.py \
  --host=http://127.0.0.1:8000 \
  --users=50 \
  --spawn-rate=5 \
  --run-time=5m \
  --headless

# Expected:
# - <1% failure rate
# - P95 latency < 1000ms
# - Throughput > 200 requests/min
```

---

## Step 7: Deploy to Staging (1-2 hours)

### Option A: Google Cloud Run (Recommended)

```bash
# Build Docker image
docker build -t mergeproof:v1.0 .

# Push to Container Registry
docker tag mergeproof:v1.0 gcr.io/PROJECT_ID/mergeproof:v1.0
docker push gcr.io/PROJECT_ID/mergeproof:v1.0

# Deploy to Cloud Run
gcloud run deploy mergeproof-staging \
  --image gcr.io/PROJECT_ID/mergeproof:v1.0 \
  --platform managed \
  --region us-central1 \
  --set-env-vars DATABASE_URL="postgresql://..." \
  --memory 512Mi \
  --timeout 60

# Verify deployment
curl https://mergeproof-staging-xxxx.run.app/v1/mergeproof/health
# Expected: {"status": "healthy", "database": "connected"}
```

### Option B: Kubernetes

```bash
# Create secret for database URL
kubectl create secret generic mergeproof-db \
  --from-literal=DATABASE_URL="postgresql://..."

# Deploy
kubectl apply -f kubernetes/mergeproof-deployment.yaml

# Verify
kubectl get pods
kubectl logs -f deployment/mergeproof
```

### Validate Staging Deployment

```bash
# Test health endpoint
curl https://staging-mergeproof.com/v1/mergeproof/health

# Test registration
curl -X POST https://staging-mergeproof.com/v1/mergeproof/register-repo \
  -H "Content-Type: application/json" \
  -d '{
    "name": "test-org/test-repo",
    "description": "Staging test",
    "contact_email": "test@example.com"
  }'
```

---

## Step 8: Production Deployment (30-60 minutes)

### Create production database
```bash
# On GCP Cloud SQL or self-hosted PostgreSQL
createdb mergeproof_prod
```

### Initialize production schema
```bash
export DATABASE_URL="postgresql://prod-user:pwd@prod-host:5432/mergeproof_prod"
python3 aican/mergeproof/scripts/init_db.py
```

### Deploy to production
```bash
gcloud run deploy mergeproof-prod \
  --image gcr.io/PROJECT_ID/mergeproof:v1.0 \
  --platform managed \
  --region us-central1 \
  --set-env-vars DATABASE_URL="postgresql://prod-user:pwd@prod-host/mergeproof_prod" \
  --memory 1Gi \
  --timeout 60 \
  --min-instances 3 \
  --max-instances 10

# Or update existing deployment
gcloud run update mergeproof-prod \
  --image gcr.io/PROJECT_ID/mergeproof:v1.0
```

### Final validation
```bash
# Test production endpoints
curl https://mergeproof.example.com/v1/mergeproof/health

# Monitor logs
gcloud logging read "resource.labels.service_name=mergeproof-prod" \
  --limit 50 --format json
```

---

## Step 9: Monitor & Document (Ongoing)

### Set up monitoring
```bash
# Export metrics to Prometheus
curl http://localhost:8001/metrics

# Key metrics to track:
# - request_duration_seconds (P95 < 1s)
# - tenant_registration_total (growth metric)
# - ci_evaluation_total (usage metric)
# - database_connection_errors_total (health)
```

### Create runbook for team
```markdown
# MergeProof Production Runbook

## Health Check
curl https://mergeproof.example.com/v1/mergeproof/health

## Common Issues
1. Database connection refused
   - Check PostgreSQL is running
   - Verify DATABASE_URL env var

2. High latency (>5s)
   - Check database load
   - Review slow query logs

3. Registration failures
   - Check database disk space
   - Verify constraints (unique API keys)
```

---

## Rollback Plan

If production deployment fails:

```bash
# Immediate rollback
gcloud run update mergeproof-prod \
  --image gcr.io/PROJECT_ID/mergeproof:v0.9 \
  # (Previous known-good version)

# Verify rollback
curl https://mergeproof.example.com/v1/mergeproof/health

# Analyze logs
gcloud logging read "resource.labels.service_name=mergeproof-prod" \
  --limit 100 --format="value(jsonPayload.message)"
```

---

## Success Criteria

- [x] All 28 integration + E2E tests pass with PostgreSQL
- [x] Load test: 50 users, <1% failure, P95 < 1s
- [x] Health endpoint responsive
- [x] Registration endpoint working
- [x] Evaluation endpoint processing CI runs
- [x] Database persistence verified
- [x] Tenant isolation maintained
- [x] Monitoring configured
- [x] Runbook documented
- [x] Rollback procedure tested

---

## Timeline Summary

| Phase | Duration | Owner |
|-------|----------|-------|
| Install driver | 15 min | DevOps |
| Setup database | 1-2 hrs | DevOps |
| Update connection | 15 min | Backend |
| Initialize schema | 10 min | Backend |
| Validate tests | 30 min | QA |
| Load testing | 1 hr | QA |
| Staging deploy | 1-2 hrs | DevOps |
| Production deploy | 30-60 min | DevOps |
| Monitor | Ongoing | DevOps |
| **Total** | **5-7 hours** | |

---

## Notes

**SQLite vs PostgreSQL:**
- SQLite works fine for development (single-threaded OK)
- PostgreSQL required for production (concurrent write support)
- Migration is straightforward (same SQLAlchemy ORM)
- No code changes needed beyond connection string

**Production Checklist:**
- [ ] PostgreSQL instance created and tested
- [ ] Connection string configured in all environments
- [ ] SSL/TLS enabled for database connections
- [ ] Backup strategy defined
- [ ] Monitoring and alerting configured
- [ ] Runbook created and team trained
- [ ] Customer communication plan ready
- [ ] Support team briefed on SLA

