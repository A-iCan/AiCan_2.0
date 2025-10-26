# Trusted Bridge Deployment Guide

**Service:** Autonomous GG/CG Directive Executor  
**Purpose:** Close final 5% autonomy gap (95% → 100%)  
**SOP:** v14.0  
**Correlation:** cu-trusted-bridge-implementation-2025-10-26

---

## 🎯 **What This Service Does**

The Trusted Bridge receives directives from sandboxed agents (GG, CG) via HMAC-authenticated REST API and autonomously:
1. Validates signature & schema
2. Checks replay protection
3. Creates branch using GitHub App
4. Commits directive as file
5. Opens PR for review

**Result:** Zero user relay for GG/CG strategic directives.

---

## 🔐 **Security Model**

- **HMAC-SHA256 signature** verification (prevents unauthorized submissions)
- **JSON Schema validation** (enforces SOP v14 compliance)
- **Replay protection** (timestamp window + message_id dedup)
- **Restricted write scope** (coordination/ only, no .github/ or secrets/)
- **GitHub App short-lived tokens** (10-min expiry, minimal permissions)
- **Audit logging** (all operations logged)

---

## 🚀 **Deployment Options**

### **Option 1: Google Cloud Run (Recommended)**

#### **1. Build & Push Container**
```bash
# Set your GCP project
export PROJECT_ID="your-gcp-project"
export REGION="us-central1"

# Build container
cd /Users/nguythe/DevAge/bridge
docker build -t gcr.io/$PROJECT_ID/trusted-bridge:latest .

# Push to Container Registry
docker push gcr.io/$PROJECT_ID/trusted-bridge:latest
```

#### **2. Create Secrets in Secret Manager**
```bash
# Store GitHub App private key
gcloud secrets create orchestrator-private-key \
  --data-file ~/Downloads/aican-orchestrator.*.private-key.pem \
  --replication-policy automatic

# Store Bridge HMAC secret (get from GitHub repo secrets)
echo "YOUR_BRIDGE_HMAC_SECRET" | gcloud secrets create bridge-hmac-secret \
  --data-file - \
  --replication-policy automatic
```

#### **3. Deploy to Cloud Run**
```bash
gcloud run deploy trusted-bridge \
  --image gcr.io/$PROJECT_ID/trusted-bridge:latest \
  --region $REGION \
  --platform managed \
  --allow-unauthenticated \
  --set-env-vars ORCHESTRATOR_APP_ID=2182121,BRIDGE_OWNER_REPO=teano-uTTu-9788/AiCan_2.0 \
  --set-secrets ORCHESTRATOR_PRIVATE_KEY=orchestrator-private-key:latest,BRIDGE_HMAC_SECRET=bridge-hmac-secret:latest \
  --memory 512Mi \
  --cpu 1 \
  --max-instances 3 \
  --min-instances 0
```

#### **4. Get Service URL**
```bash
gcloud run services describe trusted-bridge --region $REGION --format="value(status.url)"
# Example output: https://trusted-bridge-abc123-uc.a.run.app
```

---

### **Option 2: Vercel Serverless (Lightweight)**

#### **1. Create `bridge/vercel.json`**
```json
{
  "version": 2,
  "builds": [
    {
      "src": "app.py",
      "use": "@vercel/python"
    }
  ],
  "routes": [
    {
      "src": "/(.*)",
      "dest": "app.py"
    }
  ],
  "env": {
    "ORCHESTRATOR_APP_ID": "2182121",
    "BRIDGE_OWNER_REPO": "teano-uTTu-9788/AiCan_2.0"
  }
}
```

#### **2. Set Secrets**
```bash
vercel env add ORCHESTRATOR_PRIVATE_KEY production < ~/Downloads/aican-orchestrator.*.private-key.pem
vercel env add BRIDGE_HMAC_SECRET production
# Paste secret when prompted
```

#### **3. Deploy**
```bash
cd /Users/nguythe/DevAge/bridge
vercel --prod
```

---

### **Option 3: Local Development/Testing**

```bash
# Set environment variables
export ORCHESTRATOR_APP_ID="2182121"
export ORCHESTRATOR_PRIVATE_KEY="$(cat ~/Downloads/aican-orchestrator.*.private-key.pem)"
export BRIDGE_HMAC_SECRET="your-test-secret"
export BRIDGE_OWNER_REPO="teano-uTTu-9788/AiCan_2.0"

# Install dependencies
pip install -r requirements.txt

# Run locally
python app.py
# Service runs on http://localhost:8080
```

---

## 🧪 **Testing**

### **Run Test Harness**
```bash
export BRIDGE_URL="https://your-deployed-url/v1/outbox/submit"
export BRIDGE_HMAC_SECRET="your-secret"
python test_harness.py
```

### **Expected Output**
```
✅ SUCCESS!
  Branch: bridge/gg/directive-20251026T140000Z
  PR #: 97
  PR URL: https://github.com/teano-uTTu-9788/AiCan_2.0/pull/97
  File: DevAge/coordination/gg_directive_20251026T140000Z.jsonl
```

### **Manual Test (curl)**
```bash
# Generate test message
MESSAGE='{"message_id":"test-123","correlation_id":"test","timestamp_utc":"2025-10-26T14:00:00Z","source_agent":"GG","from":"GG","to":"ALL","event_type":"TASK_START","stream":"coordination","priority":"P2","sop":"v14.0","payload":{"status":"IN_PROGRESS","description":"Test"},"event_id":"test-001"}'

# Compute HMAC signature
SIGNATURE="sha256=$(echo -n "$MESSAGE" | openssl dgst -sha256 -mac HMAC -macopt key:$BRIDGE_HMAC_SECRET | sed 's/^.* //')"

# Send request
curl -X POST $BRIDGE_URL \
  -H "Content-Type: application/json" \
  -H "X-Bridge-Signature: $SIGNATURE" \
  -d "$MESSAGE"
```

---

## 📊 **Monitoring & Operations**

### **Health Check**
```bash
curl https://your-deployed-url/health
# Expected: {"status": "healthy", "service": "trusted-bridge", "version": "1.0.0"}
```

### **Logs (Cloud Run)**
```bash
gcloud run services logs read trusted-bridge --region $REGION --limit 50
```

### **Metrics to Monitor**
- Request rate (should be low - only GG/CG directives)
- Error rate (should be 0% in steady state)
- PR creation success rate (should be 100%)
- Signature validation failures (indicates attack attempts)

---

## 🔒 **Production Security Checklist**

- [ ] HTTPS only (enforced by Cloud Run/Vercel)
- [ ] Secrets in Secret Manager (not environment variables)
- [ ] API Gateway or allowlist (restrict to known IPs if possible)
- [ ] Rate limiting (prevent DoS)
- [ ] Audit logging enabled
- [ ] Monitoring & alerting configured
- [ ] Branch protection rules (require reviews to merge)
- [ ] Rotate BRIDGE_HMAC_SECRET quarterly

---

## 🎯 **Integration with GG**

### **GG Posts Directive:**
1. GG analyzes system state from GitHub Pages
2. GG generates directive as JSONL message
3. GG computes HMAC signature using shared secret
4. GG sends POST to bridge endpoint
5. **Zero user relay required!**

### **Bridge Processes:**
1. Verifies HMAC signature
2. Validates JSON schema
3. Checks replay protection
4. Creates branch + commits directive
5. Opens PR automatically

### **Team Reviews:**
1. PR appears in repository
2. Adversarial agents (CU, CC, CD, CG) review
3. CI validates (assess.yml)
4. Approved → merge → executed

---

## 📈 **Success Metrics**

- **Autonomy:** 95% → 100% (final 5% gap closed)
- **Latency:** 30s + user relay → 5s (direct API call)
- **Error Rate:** Should be 0% (HMAC prevents unauthorized access)
- **User Dependency:** Eliminated for strategic directives

---

**Deployment Status:** Ready for staging validation  
**Next Step:** Deploy to Cloud Run or Vercel, run test harness  
**Validation:** PR should be created autonomously from test message

