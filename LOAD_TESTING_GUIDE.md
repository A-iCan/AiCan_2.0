# MergeProof SaaS Load Testing Guide

## Phase 2: Validation Through Load Testing

**Objective:** Prove (or disprove) that the MergeProof SaaS architecture can handle production load

**Success Criteria:**
- P50 latency < 1000ms
- P95 latency < 5000ms
- P99 latency < 10000ms
- Success rate > 99%
- Error rate < 1%

---

## Prerequisites

### 1. Install Locust

```bash
pip install locust==2.15.1
```

### 2. Start the API Server

```bash
# Terminal 1: Start MergeProof SaaS API
cd /Users/nguythe/AiCan_2.0
python3 -m uvicorn aican.mergeproof.saas.app:app --host 0.0.0.0 --port 8000 --reload
```

Verify it's running:
```bash
curl http://localhost:8000/v1/mergeproof/health
```

---

## Load Test Execution

### Test 1: Baseline (10 Users)

**Purpose:** Establish baseline performance with minimal load

```bash
locust -f aican/mergeproof/load_test.py \
  --host=http://localhost:8000 \
  --users=10 \
  --spawn-rate=2 \
  --run-time=2m \
  --headless
```

**Expected:** 
- P95 < 1000ms (single user scenario)
- 0% error rate
- ~5-10 RPS

### Test 2: Moderate Load (25 Users)

**Purpose:** Test realistic production traffic

```bash
locust -f aican/mergeproof/load_test.py \
  --host=http://localhost:8000 \
  --users=25 \
  --spawn-rate=5 \
  --run-time=5m \
  --headless
```

**Expected:**
- P95 < 2000ms
- < 0.5% error rate
- ~15-20 RPS

### Test 3: Peak Load (50 Users)

**Purpose:** Test sustained peak traffic

```bash
locust -f aican/mergeproof/load_test.py \
  --host=http://localhost:8000 \
  --users=50 \
  --spawn-rate=5 \
  --run-time=5m \
  --headless
```

**Expected:**
- P95 < 5000ms (pass criteria)
- < 1% error rate
- ~25-35 RPS

### Test 4: Stress Test (100+ Users)

**Purpose:** Find breaking point

```bash
locust -f aican/mergeproof/load_test.py \
  --host=http://localhost:8000 \
  --users=100 \
  --spawn-rate=10 \
  --run-time=5m \
  --headless
```

**Expected:**
- System either holds (unlikely with SQLite) or gracefully degrades
- Documents max sustainable load

---

## Interactive Testing (Locust UI)

For real-time visualization and control:

```bash
locust -f aican/mergeproof/load_test.py --host=http://localhost:8000
```

Then open http://localhost:8089 and:
1. Set number of users (start with 10)
2. Set spawn rate (users/sec)
3. Click "Start swarming"
4. Watch metrics in real-time
5. Click "Stop" to end test

---

## Interpreting Results

### Green Light (✅ PASS)
```
P95 latency < 5000ms
P99 latency < 10000ms
Success rate > 99%
Error rate < 1%
```
→ **Ready for production** (with monitoring)

### Yellow Light (⚠️ CAUTION)
```
P95 latency 5000-7000ms
P99 latency 10000-15000ms
Success rate 98-99%
Error rate 1-2%
```
→ **Optimize database or code** before production

### Red Light (❌ FAIL)
```
P95 latency > 7000ms
P99 latency > 15000ms
Success rate < 98%
Error rate > 2%
```
→ **Do not ship to production** yet

---

## Common Issues & Solutions

### Issue 1: "Connection refused"
```
Error: Failed to connect to http://localhost:8000
```
**Solution:** 
```bash
# Verify API is running
curl http://localhost:8000/v1/mergeproof/health

# If not running, start it
uvicorn aican.mergeproof.saas.app:app --host 0.0.0.0 --port 8000
```

### Issue 2: "RuntimeError: Event loop is closed"
```
Error: Event loop closed during cleanup
```
**Solution:** This is usually harmless. Check the results before it.

### Issue 3: Database locked errors
```
Error: database is locked
```
**Cause:** SQLite hitting write concurrency limit  
**Solution:** This PROVES we need PostgreSQL for production. Reduce user count or switch to PostgreSQL.

### Issue 4: Memory usage growing
**Cause:** Possible connection leak  
**Solution:** Monitor with `top` or `htop` during test. If growing unbounded, check connection cleanup.

---

## Performance Tuning (if needed)

### Option 1: Connection Pooling
Add to db.py:
```python
from sqlalchemy.pool import QueuePool

engine = create_engine(
    DATABASE_URL,
    poolclass=QueuePool,
    pool_size=20,
    max_overflow=0,
)
```

### Option 2: Query Optimization
Add indexes for frequently queried fields (already done):
```python
# Routes queries by api_key
Tenant.api_key = Column(String, unique=True, index=True)
CiEvaluation.tenant_id = Column(Integer, index=True)
CiEvaluation.created_at = Column(DateTime, index=True)
```

### Option 3: Migrate to PostgreSQL
For > 50 RPS, PostgreSQL is strongly recommended:
```bash
# Install PostgreSQL
brew install postgresql

# Create database
createdb mergeproof_saas

# Update DATABASE_URL
export DATABASE_URL="postgresql://localhost/mergeproof_saas"
```

---

## Test Results Template

Record results from each test:

```markdown
## Load Test Results - [DATE]

### Test 1: Baseline (10 users)
- Total requests: XXX
- Success rate: XX.X%
- Error rate: X.XX%
- P50: XXXX ms
- P95: XXXX ms
- P99: XXXX ms
- RPS: XX.X

### Test 2: Moderate Load (25 users)
[same metrics]

### Test 3: Peak Load (50 users)
[same metrics]

### Test 4: Stress Test (100+ users)
[same metrics]

### Verdict
✅ PASS / ⚠️ CAUTION / ❌ FAIL
[Explanation of verdict]

### Recommended Action
[What to do next based on results]
```

---

## Next Steps After Load Testing

### If PASS (✅):
1. ✅ Proceed to production deployment
2. ✅ Set up monitoring/alerting
3. ✅ Deploy to staging first
4. ✅ Run real CI evaluations
5. ✅ Monitor for 24 hours
6. ✅ Deploy to production

### If CAUTION (⚠️):
1. ⚠️ Identify bottleneck (CPU/IO/Memory/DB)
2. ⚠️ Apply targeted optimizations
3. ⚠️ Re-test to verify improvement
4. ⚠️ If still slow, consider PostgreSQL
5. ⚠️ Proceed to staging with constraints

### If FAIL (❌):
1. ❌ Architecture review needed
2. ❌ Consider PostgreSQL (required for > 50 RPS)
3. ❌ Add caching layer (Redis)
4. ❌ Optimize evaluation logic
5. ❌ Re-test after changes

---

## Documentation

Save detailed results:
```bash
# With timestamp in filename
locust -f aican/mergeproof/load_test.py \
  --host=http://localhost:8000 \
  --users=50 --spawn-rate=5 --run-time=5m \
  --headless \
  --csv=results/load_test_$(date +%Y%m%d_%H%M%S)
```

---

**Phase 2 Readiness:** Load testing framework is ready to execute.

**Next Action:** Run Test 1 (Baseline with 10 users) to establish baseline metrics.
