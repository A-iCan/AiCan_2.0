# ⚡ Quick Validation Test (2 Minutes)

## Purpose
Validate Next.js App Router config BEFORE user testing.

---

## Test 1: API Endpoint Health (30 sec)

```bash
# Test GET health check
curl http://localhost:3000/api/pipeline
```

**Expected**:
```json
{"status":"ok","service":"AiCan Pipeline API","version":"1.0.0"}
```

**If fails**: Next.js not running or route broken.

---

## Test 2: Body Size Limit (1 min)

```bash
# Create 10MB test payload
dd if=/dev/zero bs=1m count=10 | base64 > /tmp/test_10mb.txt

# Test POST with large payload
curl -X POST http://localhost:3000/api/pipeline \
  -H "Content-Type: application/json" \
  -d '{
    "manifest": {
      "title": "Test",
      "createdAt": "2025-10-29T00:00:00Z",
      "slides": [{
        "caption": "Test slide",
        "image": "data:image/png;base64,'$(head -c 100000 /tmp/test_10mb.txt)'",
        "audio": null
      }]
    }
  }'
```

**Expected**: 
- ❌ 413 = Config not working
- ✅ 422 (Audio parity) = Config WORKS!

---

## Test 3: Minimal Valid Manifest (1 min)

```bash
curl -X POST http://localhost:3000/api/pipeline \
  -H "Content-Type: application/json" \
  -d '{
    "manifest": {
      "title": "Minimal Test",
      "createdAt": "2025-10-29T00:00:00Z",
      "slides": [{
        "caption": "Test",
        "image": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==",
        "audio": "data:audio/ogg;base64,T2dnUw=="
      }]
    }
  }'
```

**Expected**:
```json
{
  "ok": true,
  "job": "job_1234567890",
  "outDir": "/Users/nguythe/DevAge/projects/AiCan_Read/PIPELINE_JOBS/job_1234567890"
}
```

**Then check**:
```bash
ls -la /Users/nguythe/DevAge/projects/AiCan_Read/PIPELINE_JOBS/
```

---

## Results Interpretation

| Test | Result | Meaning |
|------|--------|---------|
| Test 1 Pass | ✅ | API route works |
| Test 1 Fail | ❌ | Route broken or server down |
| Test 2 → 413 | ❌ | Body size config NOT working |
| Test 2 → 422 | ✅ | Body size config WORKS! |
| Test 3 → 200 | ✅ | Full pipeline works |
| Test 3 → Error | ❌ | Filesystem or logic issue |

---

## If Test 2 Fails (413 Still)

**Problem**: Next.js App Router doesn't respect `export const config`

**Solution Options**:
1. Move to `next.config.mjs`:
```javascript
export default {
  api: {
    bodyParser: {
      sizeLimit: '50mb'
    }
  }
}
```

2. Use middleware instead
3. Use Pages Router instead of App Router

---

**Status**: Ready for 2-minute validation before user testing.


