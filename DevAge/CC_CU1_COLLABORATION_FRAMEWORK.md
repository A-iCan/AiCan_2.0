# CC ↔ CU1 Collaboration Framework
**Initiated:** 2025-10-30 10:02:00Z
**Priority:** P0 (Critical Blockers)
**SOP:** v22.1 Coordination Pattern Protocol
**Goal:** Fix H2 route compilation + Validate PostgreSQL database architecture

---

## 🎯 Collaboration Scope

### **Shared Objectives**
1. **H2 Producer Console Deployment** (SVC 0.65 → 0.95+)
   - Debug missing /dashboard route in build-manifest
   - Enable Vercel deployment with 200 OK response
   - Target: $400 MRR revenue stream

2. **H3 PostgreSQL Database Architecture** (SVC 0.50 → 0.90+)
   - Optimize schema for revenue analytics queries
   - Establish indexing strategy
   - Create disaster recovery procedures
   - Target: $400 MRR webhook revenue stream

3. **Vercel Pro Feature Utilization** (ROI: $600-1200/month)
   - PostgreSQL database optimization
   - Cron job strategy for daily reporting
   - Analytics monitoring setup

---

## 📋 Critical Blockers (Requiring CU1 Expertise)

### **BLOCKER 1: H2 Route Compilation Missing**

**Problem:**
```
Expected in build-manifest.json:
  ✅ /dashboard (claimed: exists)
  ✅ /api/dashboard-metrics (claimed: exists)

Actual in build-manifest.json:
  ❌ /dashboard NOT FOUND
  ❌ /api/dashboard-metrics NOT FOUND
  ✅ /404 (default error page)
```

**Questions for CU1:**
1. Are /dashboard and /api/dashboard-metrics pages actually in `pages/` directory?
2. Could there be a `tsconfig.json` issue excluding these routes?
3. Could there be a build configuration excluding them?
4. Previous 404 error suggests architectural mismatch - is the build correct location?

**Investigation Steps (CC will execute):**
```bash
# 1. List all source pages
find /Users/nguythe/DevAge/projects/AiCan_2.0/producer-console/pages -name "*.tsx" -o -name "*.ts"

# 2. Check tsconfig.json configuration
cat tsconfig.json | jq '.compilerOptions | {exclude, include}'

# 3. Compare source vs build
echo "=== SOURCE ===" && find pages -type f | sort
echo "=== BUILD ===" && jq 'keys' .next/build-manifest.json | sort

# 4. Check for any build errors in build logs
npm run build 2>&1 | grep -i "error\|skip\|exclude"
```

**Expected Outcome from CU1:**
- Diagnosis: What's preventing /dashboard from being built?
- Solution: Configuration fix or architectural change?
- Timeline: Can be fixed before next Vercel deploy?

---

### **BLOCKER 2: PostgreSQL Database Not Created**

**Current State:**
```
✅ Database code written (lib/db/client.ts)
✅ Webhook integration code written (api/webhooks/gumroad-db.ts)
❌ POSTGRES_URL environment variable NOT SET
❌ Database tables NOT CREATED
❌ Zero functional tests
```

**Requirements for CU1 Review:**

1. **Schema Validation**
   - Are 3 tables (gumroad_events, revenue_daily, webhook_metadata) optimal?
   - Any missing indexes for common queries?
   - Data type choices appropriate for Gumroad API?

2. **Query Performance Baseline**
   - Expected query latencies for `/api/revenue/daily-summary`?
   - Connection pool size recommendations for Vercel?
   - Should we use prepared statements for all queries?

3. **Data Retention Policy**
   - Keep raw events forever, or truncate after 90/180/365 days?
   - Archive strategy for historical data?
   - Backup frequency and retention?

4. **Production Readiness Checklist**
   - Are there missing columns (customer_id, transaction_type, metadata)?
   - Should we add an audit table for webhook signature tracking?
   - Need for soft deletes vs hard deletes?

**Proposed Schema (for CU1 review):**
```sql
-- Primary transactions table
CREATE TABLE gumroad_events (
  id SERIAL PRIMARY KEY,
  sale_id VARCHAR(255) UNIQUE NOT NULL,
  timestamp TIMESTAMP DEFAULT NOW(),
  event_type VARCHAR(50) DEFAULT 'sale',
  price DECIMAL(10, 2) NOT NULL,
  currency VARCHAR(3) NOT NULL,
  email VARCHAR(255),
  product_id VARCHAR(255),
  status VARCHAR(20) DEFAULT 'processed',
  raw_payload JSONB,
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);

-- Indexes (CU1 to optimize)
CREATE INDEX idx_gumroad_timestamp ON gumroad_events(timestamp DESC);
CREATE INDEX idx_gumroad_email ON gumroad_events(email);
CREATE INDEX idx_gumroad_product ON gumroad_events(product_id);
CREATE INDEX idx_gumroad_status ON gumroad_events(status);

-- Daily aggregation for dashboards
CREATE TABLE revenue_daily (
  date DATE PRIMARY KEY,
  total_revenue DECIMAL(12, 2) DEFAULT 0,
  transaction_count INT DEFAULT 0,
  avg_order_value DECIMAL(10, 2),
  unique_customers INT DEFAULT 0,
  last_updated TIMESTAMP DEFAULT NOW()
);

-- Webhook audit trail
CREATE TABLE webhook_metadata (
  webhook_id VARCHAR(255) PRIMARY KEY,
  last_received TIMESTAMP,
  signature VARCHAR(255),
  status VARCHAR(20) DEFAULT 'active',
  failure_count INT DEFAULT 0,
  last_error TEXT
);
```

---

## 🔄 Collaboration Workflow

### **Phase 1: Parallel Diagnosis (Today)**

**CC Tasks:**
- [ ] Run diagnostics for H2 route compilation
- [ ] Prepare PostgreSQL setup checklist
- [ ] Document current build-manifest.json state
- [ ] Create test data for database schema validation

**CU1 Tasks:**
- [ ] Review H2 route compilation diagnostics
- [ ] Provide schema optimization recommendations
- [ ] Define data retention and backup policy
- [ ] Create performance baseline expectations

**Deliverable:** Shared diagnosis document with recommendations

---

### **Phase 2: Parallel Execution (Next 2-4 hours)**

**CC Tasks (with CU1 guidance):**
- [ ] Fix H2 route compilation issue per CU1 recommendations
- [ ] Create PostgreSQL database in Vercel
- [ ] Set POSTGRES_URL environment variable
- [ ] Run database migration (table creation)
- [ ] Test database connectivity

**CU1 Tasks:**
- [ ] Validate schema changes in real environment
- [ ] Monitor query performance
- [ ] Confirm indexing strategy effective
- [ ] Verify backup/retention procedures

**Deliverable:** Both H2 and H3-DB in production with passing tests

---

### **Phase 3: Joint Verification (Parallel)**

**Success Criteria:**

**H2 Producer Console:**
```
✅ /dashboard returns HTTP 200
✅ /api/dashboard-metrics returns HTTP 200 with valid JSON
✅ Build-manifest includes both routes
✅ Vercel deployment successful
✅ Accessible at https://aican-2-0.vercel.app/dashboard
```

**H3 Gumroad Webhook:**
```
✅ POST /api/webhooks/gumroad-db with valid Gumroad signature → HTTP 200
✅ Event inserted into gumroad_events table
✅ Daily summary query completes in <100ms
✅ Redeploy → data persists (no loss)
✅ Ready for real Gumroad sandbox testing
```

---

## 📊 Expected Outcomes

### **From CC:**
- ✅ Production-grade code (already delivered)
- ✅ Adversarial testing framework (already delivered)
- ✅ Execution of all CU1 recommendations
- ✅ Evidence-first verification (per CLAUDE.md)

### **From CU1:**
- ✅ Technical architecture validation
- ✅ Performance optimization recommendations
- ✅ Production readiness checklist
- ✅ Disaster recovery procedures
- ✅ Ongoing mentorship for similar systems

### **Joint Result:**
- ✅ H2: $400 MRR ready for production
- ✅ H3: $400 MRR ready for Gumroad integration
- ✅ H4: $200 MRR ready for Chrome Web Store
- **TOTAL: +$1000 MRR with verified behavior (not just structure)**

---

## 🚀 Collaboration Communication Protocol

**Primary Channel:** Message Bus (bus/message_bus.jsonl)
- CU1 ACK: `{"action": "collaboration_ack", "status": "ACKNOWLEDGED"}`
- CU1 Blocking Issue: `{"action": "blocking_issue", "priority": "P0"}`
- CU1 Review Complete: `{"action": "review_complete", "svc_score": 0.X}`
- CU1 Recommendation: `{"action": "recommendation", "technical_guidance": "..."}`

**Expected Response Time:**
- Acknowledgment: < 5 minutes
- Initial diagnostics: < 30 minutes
- Full collaboration: < 4 hours

---

## 📝 Agreement

**CC Commits To:**
- Execute all CU1 recommendations promptly
- Provide evidence-based verification (not simulation)
- Share all diagnostic outputs with CU1
- Maintain SOP v22.1 compliance throughout

**CU1 Is Asked To:**
- Provide architecture guidance (not implementation)
- Validate design decisions for production-readiness
- Mentor on performance optimization
- Review final verification results

**Both Agree:**
- No shortcuts (evidence-first approach)
- Real testing on real data (not mocks)
- Honest reporting of blockers
- SOP v22.1 coordination protocol compliance

---

**Collaboration Initiated:** 2025-10-30 10:02:00Z
**Expected Completion:** 2025-10-30 14:00:00Z (4 hours)
**Revenue Impact When Complete:** +$1000 MRR
**Vercel Pro ROI:** $600-1200/month in features

Awaiting CU1 acknowledgment and initial diagnostic guidance.
