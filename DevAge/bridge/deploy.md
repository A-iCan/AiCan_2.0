# Trusted Bridge - Vercel Serverless Deployment

**Decision:** Deploy to Vercel serverless (OMIT Docker per KIO analysis)  
**Rationale:** Aligns with existing DevAge/serverless/ infrastructure, 12x faster setup, $0 cost  
**SOP:** v14.0

---

## 🎯 **Deployment Strategy**

**KEEP: Vercel Serverless** (NNP 0.95)
- ✅ Existing infrastructure (serverless/.vercel/)
- ✅ Proven stack (gumroad_webhook.js working)
- ✅ 5-minute deployment
- ✅ $0 cost (free tier)

**OMIT: Docker + Cloud Run** (NNP 0.45)
- ❌ No existing Docker infrastructure in DevAge/
- ❌ 60-minute setup overhead
- ❌ $5/month ongoing cost
- ❌ Unnecessary complexity

---

## 🚀 **Quick Deployment (5 Minutes)**

### **Prerequisites**
- Vercel CLI installed and authenticated
- GitHub App credentials available
- Bridge HMAC secret generated

### **Step 1: Convert Flask to Vercel Function**

The `bridge/app.py` Flask app needs conversion to Node.js for Vercel.  
Create `serverless/api/bridge.js` with same security model:
- HMAC-SHA256 signature verification
- JSON Schema validation
- GitHub App install token generation
- Autonomous PR creation

### **Step 2: Set Secrets**

```bash
cd /Users/nguythe/DevAge/serverless

# Set secrets via Vercel CLI
vercel env add ORCHESTRATOR_APP_ID production
# Enter: 2182121

vercel env add ORCHESTRATOR_PRIVATE_KEY production
# Paste contents of ~/Downloads/aican-orchestrator.*.private-key.pem

vercel env add BRIDGE_HMAC_SECRET production
# Get from: gh secret list --repo teano-uTTu-9788/AiCan_2.0 (cannot retrieve value, must regenerate)

vercel env add BRIDGE_OWNER_REPO production
# Enter: teano-uTTu-9788/AiCan_2.0
```

### **Step 3: Deploy**

```bash
cd /Users/nguythe/DevAge/serverless
vercel --prod
```

**Output:** Deployment URL (e.g., https://devage-api.vercel.app)

### **Step 4: Test**

```bash
cd /Users/nguythe/DevAge/bridge
export BRIDGE_URL="https://devage-api.vercel.app/api/bridge"
export BRIDGE_HMAC_SECRET="your-secret-here"
python test_harness.py
```

**Expected:** PR created autonomously in repository

---

## 🔐 **Security Configuration**

### **Required Secrets (Vercel Dashboard or CLI):**

| Secret | Source | Security |
|:---|:---|:---|
| `ORCHESTRATOR_APP_ID` | GitHub App settings | Public OK (just ID number) |
| `ORCHESTRATOR_PRIVATE_KEY` | GitHub App private key (.pem file) | CRITICAL - Never expose |
| `BRIDGE_HMAC_SECRET` | Generated (openssl rand -hex 32) | CRITICAL - Shared with GG/CG |
| `BRIDGE_OWNER_REPO` | Repository name | Public OK |

### **Security Features (Implemented in Code):**
- ✅ HMAC-SHA256 signature verification
- ✅ JSON Schema validation
- ✅ Timestamp-based replay protection (5-min window)
- ✅ Restricted write paths (coordination/ and bus/outbox/ only)
- ✅ Forbidden paths (.github/, secrets/ blocked)
- ✅ Short-lived GitHub App tokens (10-min expiry)

---

## 🧪 **Testing Protocol**

### **Local Testing (Optional - Using Python Flask)**

```bash
export ORCHESTRATOR_APP_ID="2182121"
export ORCHESTRATOR_PRIVATE_KEY="$(cat ~/Downloads/aican-orchestrator.*.private-key.pem)"
export BRIDGE_HMAC_SECRET="test-secret-for-local"
export BRIDGE_OWNER_REPO="teano-uTTu-9788/AiCan_2.0"

cd /Users/nguythe/DevAge/bridge
pip install -r requirements.txt
python app.py
# Runs on http://localhost:8080
```

### **Staging Validation:**

1. Deploy to Vercel with staging secrets
2. Run test harness (n≥10 iterations)
3. Verify all PRs created successfully
4. Check error rate = 0%
5. Validate latency < 5s

### **Production Rollout:**

1. Merge PR #99 after adversarial review
2. Deploy to Vercel production
3. Update GG Preflight Protocol with production URL
4. GG sends first real directive
5. **Verify: PR created with ZERO user relay** ← 100% autonomy milestone!

---

## 📊 **Success Metrics**

| Metric | Target | Validation |
|:---|:---|:---|
| **Deployment Time** | < 10 min | Measured in staging |
| **Latency (p95)** | < 5s | Test harness measurement |
| **Error Rate** | < 0.1% | 10 iterations, 0 failures |
| **Cost** | $0/month | Vercel free tier |
| **Autonomy** | 100% | First GG directive with zero relay |

---

## 🎯 **End Point (Avoid Over-Engineering)**

**STOP After:**
1. ✅ Convert Flask → Vercel function (1 file)
2. ✅ Deploy to Vercel (vercel --prod)
3. ✅ Test harness validation (n≥10, 100% pass)
4. ✅ First E2E test (GG directive → PR)

**DO NOT:**
- ❌ Add Docker deployment (unnecessary)
- ❌ Add Kubernetes (massive overkill)
- ❌ Add multiple cloud providers (complexity)
- ❌ Add custom monitoring (Vercel provides)

---

**Next Step:** Convert bridge/app.py to serverless/api/bridge.js (after PR #99 review complete)
