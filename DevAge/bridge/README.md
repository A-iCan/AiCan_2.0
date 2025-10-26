# Trusted Bridge Service

**Autonomous GG/CG Directive Executor**

Closes the final 5% autonomy gap (95% → 100%) by enabling sandboxed agents (GG, CG) to post directives that are autonomously executed via GitHub App integration.

---

## 🎯 **Architecture**

```
GG/CG (Sandboxed Agent)
  ↓ (generates directive + HMAC signature)
POST /v1/outbox/submit
  ↓
Trusted Bridge (Flask + GitHub App)
  ├─ Verify HMAC signature
  ├─ Validate JSON Schema
  ├─ Check replay protection
  ├─ Generate GitHub App install token
  ├─ Create branch
  ├─ Commit directive file
  └─ Open PR
  ↓
GitHub Repository
  ├─ PR created automatically
  ├─ CI runs (assess.yml)
  └─ Team reviews & merges
```

---

## 🔐 **Security Features**

| Feature | Implementation | Purpose |
|:---|:---|:---|
| **HMAC Auth** | SHA-256 signature in `X-Bridge-Signature` header | Prevent unauthorized submissions |
| **Schema Validation** | JSON Schema against SOP v14 | Enforce message structure |
| **Replay Protection** | Timestamp window + message_id dedup | Prevent replay attacks |
| **Write Restrictions** | Allowlist: `coordination/`, `bus/outbox/` | Prevent malicious file writes |
| **Short-Lived Tokens** | GitHub App tokens expire in 10 min | Limit exposure window |
| **Audit Logging** | All operations logged with correlation IDs | Full traceability |

---

## 📦 **Files**

- `app.py` — Flask REST API (283 lines)
- `schema/message_schema.json` — SOP v14 schema (copied from bus/schema)
- `requirements.txt` — Python dependencies
- `test_harness.py` — Automated testing script
- `Dockerfile` — Container image definition
- `deploy.md` — Deployment guide
- `README.md` — This file

---

## 🧪 **Testing**

### **Local Testing**
```bash
export ORCHESTRATOR_APP_ID="2182121"
export ORCHESTRATOR_PRIVATE_KEY="$(cat ~/Downloads/aican-orchestrator.*.private-key.pem)"
export BRIDGE_HMAC_SECRET="test-secret-12345"
export BRIDGE_OWNER_REPO="teano-uTTu-9788/AiCan_2.0"

python app.py
# Runs on http://localhost:8080
```

### **Test Harness**
```bash
export BRIDGE_URL="http://localhost:8080/v1/outbox/submit"
export BRIDGE_HMAC_SECRET="test-secret-12345"
python test_harness.py
```

---

## 🔗 **Integration**

### **For GG/CG Agents:**

When GG wants to post a directive:

```python
import json
import hmac
import hashlib
import requests
from datetime import datetime, timezone

# Generate message
message = {
    "from": "GG",
    "to": "ALL",
    "type": "STRATEGIC_DIRECTIVE",
    # ... rest of message ...
}

# Compute HMAC
payload = json.dumps(message).encode()
signature = hmac.new(
    BRIDGE_HMAC_SECRET.encode(),
    payload,
    hashlib.sha256
).hexdigest()

# Send request
response = requests.post(
    "https://trusted-bridge-url/v1/outbox/submit",
    data=payload,
    headers={
        "Content-Type": "application/json",
        "X-Bridge-Signature": f"sha256={signature}"
    }
)

# Result: PR created autonomously!
print(response.json()["pr_url"])
```

---

## 📊 **Metrics**

### **Expected Performance**
- **Latency:** < 5s (API call + GitHub API)
- **Availability:** > 99.9% (Cloud Run SLA)
- **Error Rate:** < 0.1% (only on GitHub API issues)
- **Cost:** ~$0.05/month (serverless, low traffic)

### **Operational Thresholds**
- **Error Rate > 1%:** Investigate GitHub API or signature issues
- **Latency > 10s:** Scale up workers or check GitHub API
- **Signature Failures > 5/day:** Potential attack, rotate secret

---

## 🎯 **Success Criteria**

### **Deployment Validated When:**
1. ✅ Health endpoint returns 200
2. ✅ Test harness creates PR successfully
3. ✅ PR contains directive file in `coordination/`
4. ✅ CI validates PR (assess.yml passes)
5. ✅ GG can post directive with zero user relay

---

## 🚀 **Next Steps**

1. Deploy to Cloud Run or Vercel (staging first)
2. Run test harness validation
3. Update GG Preflight Protocol with bridge URL
4. Test end-to-end with real GG directive
5. Monitor for 24h in staging
6. Promote to production
7. **System achieves 100% autonomy!**

---

**Status:** Ready for deployment  
**Validated:** CU implementation based on GH spec  
**Next:** Deploy to staging environment

