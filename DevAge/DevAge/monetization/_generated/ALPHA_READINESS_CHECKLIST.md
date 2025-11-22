# MergeProof Alpha-Readiness Checklist
**SOP v25.2 Compliant | Brutally Honest Assessment**  
**Date:** 2025-11-22  
**Purpose:** Move from "pre-alpha design" to "pilot alpha with real users"

---

## Executive Summary

**Current Status:** **PRE-ALPHA** (design complete, implementation status unknown)

**Goal:** **PILOT ALPHA** (deployed, tested, measuring real PRs)

**Gap:** Implementation + deployment + validation

---

## Alpha-Readiness Criteria

**Definition of "Alpha":**
- ✅ Code is committed and merged into repo
- ✅ Tests pass locally and in CI (if available)
- ✅ Service is deployed and reachable
- ✅ Processing real PRs from at least 1 test repository
- ✅ Logging real data (risk scores, outcomes)
- ✅ Scientific Gate running on every change

---

## P0: Implementation Verification (Blocking)

### 1. Code Actually Committed

**Check:**
```bash
# Verify v0 files are committed
git status mergeproof/*_v0.py app/main.py scripts/scientific_gate_local.sh tests/test_*_v0.py

# Should show: nothing (all committed) OR new files staged
```

**Status:** ⚠️ **UNKNOWN** - Files created but commit status unknown

**Action:**
- [ ] Verify files exist in repo
- [ ] Commit all v0 files
- [ ] Push to remote branch
- [ ] Verify files appear in remote repo

---

### 2. Test Blockers Fixed

**Known Blockers:**
1. `pytest.ini` missing `functional` marker
2. `normalize_state` missing or wrong module
3. `cost_tracker` module missing
4. `cloud_init` module missing
5. SyntaxError in orchestrator tests

**Check:**
```bash
# Run pytest to see actual errors
pytest tests/mergeproof/test_engine.py -v --tb=short
pytest tests/mergeproof/test_server.py -v --tb=short
pytest tests/mergeproof/test_github_client.py -v --tb=short
```

**Status:** ⚠️ **PARTIALLY FIXED** - Test files exist, verification required

**Action:**
- [ ] Fix `pytest.ini` marker issue (if not already fixed)
- [ ] Fix `normalize_state` import/implementation
- [ ] Verify `cost_tracker.py` stub works
- [ ] Verify `cloud_init.py` stub works
- [ ] Fix SyntaxError in orchestrator tests
- [ ] Run full test suite and document failures

---

### 3. Scientific Gate Functional

**Check:**
```bash
# Run Scientific Gate locally
./scripts/scientific_gate_local.sh

# Expected: Exit code 0, all checks pass
```

**Status:** ⚠️ **CREATED** - Script exists but needs verification

**Action:**
- [ ] Run Scientific Gate script
- [ ] Fix any failures
- [ ] Document required dependencies
- [ ] Make it mandatory pre-merge step
- [ ] Verify it runs in CI (when Actions enabled)

---

### 4. Dependencies Installed

**Check:**
```bash
# Verify v0 dependencies are installed
pip list | grep -E "httpx|sqlmodel|pydantic-settings"

# Expected: All v0 dependencies present
```

**Status:** ⚠️ **UNKNOWN** - Dependencies added to requirements.txt, installation unknown

**Action:**
- [ ] Install dependencies: `pip install -r requirements.txt`
- [ ] Verify imports work: `python -c "from mergeproof import api_v0"`
- [ ] Document installation process

---

## P1: Deployment & Integration (Critical)

### 5. v0 SaaS Backend Deployed

**Check:**
```bash
# Verify service is running
curl http://localhost:8080/healthz

# Expected: {"status": "ok"}
```

**Status:** ❌ **NOT DEPLOYED** - Code exists but no deployment evidence

**Action:**
- [ ] Set environment variables (GITHUB_TOKEN, WEBHOOK_SECRET, DATABASE_URL)
- [ ] Start server: `uvicorn app.main:app --host 0.0.0.0 --port 8080`
- [ ] Verify health endpoint responds
- [ ] Deploy to Cloud Run / production infrastructure
- [ ] Document deployment process

---

### 6. GitHub Webhook Configured

**Check:**
```bash
# Verify webhook is configured in GitHub
# Check GitHub repo settings → Webhooks

# Expected: Webhook URL points to deployed service
```

**Status:** ❌ **NOT CONFIGURED** - No webhook evidence

**Action:**
- [ ] Create GitHub App or configure webhook in test repo
- [ ] Set webhook URL to `/github/webhook` endpoint
- [ ] Configure webhook secret
- [ ] Verify webhook deliveries are received
- [ ] Test with real PR in test repo

---

### 7. Database Initialized

**Check:**
```bash
# Verify database file exists (SQLite)
ls -la mergeproof.db

# Or verify PostgreSQL connection (if using)
python -c "from mergeproof.db_v0 import init_db; init_db(); print('OK')"
```

**Status:** ⚠️ **CREATED ON STARTUP** - Database created on first run

**Action:**
- [ ] Verify database initialization works
- [ ] Test tenant creation
- [ ] Test PR risk record persistence
- [ ] Verify database schema matches models

---

### 8. Real PR Processing

**Check:**
```bash
# Verify PR analysis is happening
# Check database for PRRiskRecord entries
# Check GitHub PR comments for risk assessments

# Expected: Real PRs being analyzed and logged
```

**Status:** ❌ **NO EVIDENCE** - No real PR processing evidence

**Action:**
- [ ] Create test PR in test repository
- [ ] Verify webhook triggers analysis
- [ ] Verify risk score is calculated
- [ ] Verify PR comment is posted
- [ ] Verify database record is created
- [ ] Process at least 5 real PRs for baseline

---

## P2: Scientific Validation (Required for Claims)

### 9. Evaluation Dataset Building

**Check:**
```bash
# Verify PR risk records are accumulating
python -c "from mergeproof.db_v0 import get_session, PRRiskRecord; from sqlmodel import select; session = get_session(); records = session.exec(select(PRRiskRecord)).all(); print(f'Records: {len(records)}')"
```

**Status:** ❌ **NO DATA** - No evaluation dataset exists

**Action:**
- [ ] Process real PRs (target: 30+ PRs)
- [ ] Log risk scores and outcomes
- [ ] Build baseline distribution
- [ ] Document dataset structure
- [ ] Plan for n≥600 evaluation dataset

---

### 10. Monetization Experiments Running

**Check:**
```bash
# Verify experiments are being logged
cat DevAge/monetization/*_log.csv | wc -l

# Expected: >0 logged outcomes
```

**Status:** ⚠️ **PARTIALLY** - Experiments defined but n=0 for most

**Action:**
- [ ] Execute at least one outbound experiment (email/LinkedIn)
- [ ] Log outcomes via `log_outcome.py`
- [ ] Run `measure_monetization_experiments.py`
- [ ] Update EXPERIMENTS.yaml with real n and metrics
- [ ] Target: n≥30 for at least one experiment

---

## P3: Production Readiness (Future)

### 11. Monitoring & Observability

**Status:** ❌ **NOT IMPLEMENTED**

**Action:**
- [ ] Add structured logging
- [ ] Add metrics collection (request count, error rate, latency)
- [ ] Add health checks with database connectivity
- [ ] Add alerting for failures

---

### 12. Security Hardening

**Status:** ⚠️ **MVP-LEVEL** - Basic security, not production-grade

**Action:**
- [ ] Replace PAT with GitHub App (JWT + installation tokens)
- [ ] Add rate limiting for webhook endpoint
- [ ] Add data retention policy
- [ ] Add exclusion zones (secrets, PII files)
- [ ] Document security posture

---

## Alpha-Readiness Scoring

### Current State Assessment

**Implementation:** ⚠️ **30%** - Code created but not verified
**Testing:** ⚠️ **40%** - Tests exist but not verified passing
**Deployment:** ❌ **0%** - Not deployed
**Validation:** ❌ **0%** - No real data
**Monetization:** ⚠️ **20%** - Experiments defined but not executed

**Overall:** **PRE-ALPHA** (design complete, implementation unknown)

---

### Target State (Pilot Alpha)

**Implementation:** ✅ **100%** - Code committed and verified
**Testing:** ✅ **80%** - Tests pass, coverage documented
**Deployment:** ✅ **100%** - Deployed and reachable
**Validation:** ✅ **30%** - Processing real PRs, building dataset
**Monetization:** ✅ **50%** - At least one experiment with n≥10

**Overall:** **PILOT ALPHA** (deployed, tested, measuring real PRs)

---

## Action Plan to Reach Alpha

### Week 1: Implementation Verification

1. **Day 1-2: Commit and Verify**
   - [ ] Commit all v0 files
   - [ ] Fix test blockers
   - [ ] Run Scientific Gate
   - [ ] Verify dependencies

2. **Day 3-4: Test Suite**
   - [ ] Run full test suite
   - [ ] Fix failing tests
   - [ ] Document coverage percentage
   - [ ] Make Scientific Gate mandatory

3. **Day 5: Deployment Prep**
   - [ ] Set up environment variables
   - [ ] Test local deployment
   - [ ] Prepare deployment documentation

### Week 2: Deployment & Integration

1. **Day 1-2: Deploy v0 SaaS**
   - [ ] Deploy to Cloud Run / production
   - [ ] Configure GitHub webhook
   - [ ] Verify health endpoint
   - [ ] Test webhook receives events

2. **Day 3-4: Real PR Processing**
   - [ ] Create test PR
   - [ ] Verify analysis runs
   - [ ] Verify database logging
   - [ ] Process 5+ real PRs

3. **Day 5: Data Collection**
   - [ ] Verify database has records
   - [ ] Document baseline metrics
   - [ ] Plan evaluation dataset building

### Week 3: Validation & Monetization

1. **Day 1-3: Execute Experiments**
   - [ ] Send 10-20 outbound emails
   - [ ] Log all outcomes
   - [ ] Run measurement script
   - [ ] Update EXPERIMENTS.yaml

2. **Day 4-5: Documentation**
   - [ ] Document deployment process
   - [ ] Document API usage
   - [ ] Document test coverage
   - [ ] Update architecture docs

---

## Verification Commands

### Pre-Merge Checklist

```bash
# 1. Run Scientific Gate
./scripts/scientific_gate_local.sh

# 2. Run test suite
pytest tests/mergeproof/ tests/test_*_v0.py -v

# 3. Verify imports work
python -c "from mergeproof import api_v0, server; print('OK')"

# 4. Check claims verification
python scripts/verify_claim.py --allow-suspicious

# 5. Check monetization config
python scripts/check_monetization_config.py
```

**All must pass before merge to main.**

---

## Current State Summary

**What's Real:**
- ✅ Code files created (v0 SaaS MVP)
- ✅ Test files created (Core Service + v0 SaaS)
- ✅ Scientific Gate script created
- ✅ Architecture documentation created
- ✅ Statistical rigor enforced (EXPERIMENTS.yaml)

**What's Hypothetical:**
- ❌ Code actually works (tests not verified)
- ❌ Service deployed (no deployment evidence)
- ❌ Real PRs processed (no data evidence)
- ❌ Experiments executed (n=0 for most)
- ❌ Claims validated (no metrics evidence)

**Gap:** Implementation verification + deployment + validation

---

## Next Action: Immediate Verification

**Execute this to verify current state:**

```bash
# 1. Check what's actually committed
git status mergeproof/*_v0.py app/main.py

# 2. Try to import v0 modules
python -c "from mergeproof import api_v0; print('Import OK')"

# 3. Run one test
pytest tests/test_api_health_v0.py::test_healthz -v

# 4. Check if dependencies installed
pip list | grep sqlmodel
```

**Then report back:** Which items pass? Which fail? This tells us the actual gap.

---

**Document Authority:** SOP v25.2  
**Last Updated:** 2025-11-22  
**Maintained By:** CU4 (Alpha-Readiness Assessment)

