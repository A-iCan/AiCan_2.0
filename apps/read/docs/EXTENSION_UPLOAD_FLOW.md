# Extension Upload Flow Analysis

**Context:** Debugging 413/404 errors reported by CC1 and CU2  
**Date:** 2025-10-29

---

## Current Flow

```
┌──────────────────────┐
│ Extension            │
│ background.js:513    │  Captures assets via Chrome Debugger API
│                      │  → state.assets Map (url → {buf, ct, isCss})
└──────────┬───────────┘
           │
           │ Generates ZIP with:
           │  • OpenStoryManifest.json (metadata)
           │  • images/ (PNG/JPG from data URLs)
           │  • audio/ (MP3/WAV from data URLs)
           │  • transcripts.srt
           │
           ▼
┌──────────────────────┐
│ Upload to Backend    │
│ POST backendUrl      │  Content-Type: application/zip
│ Headers:             │  X-Source-URL: gemini-storybook URL
│   X-Job-Id: UUID     │  Body: Uint8Array (ZIP blob)
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│ Backend API          │
│ (orchestrator or     │  Expected to:
│  direct render)      │  1. Extract ZIP
│                      │  2. Parse OpenStoryManifest.json
│                      │  3. Trigger render
│                      │  4. Return {ok, video, youtube}
└──────────────────────┘
```

---

## Payload Size Analysis

### Typical Story (13 slides):
- **Images:** 13 × 1920×1080 PNG ≈ 3-5MB (base64-encoded in manifest)
- **Audio:** 13 × 3.5s MP3 ≈ 2-4MB
- **Manifest JSON:** ~500KB (includes base64 data URLs)
- **SRT:** ~5KB
- **Total ZIP:** **10-50MB** depending on compression

### Size Breakdown by Asset Type:
| Asset | Uncompressed | Base64 (in JSON) | ZIP Compressed |
|-------|--------------|------------------|----------------|
| 1 image (1920×1080 PNG) | 200-400KB | 270-540KB | 100-200KB |
| 1 audio (3.5s MP3 @ 128kbps) | 56KB | 75KB | 50KB |
| Manifest overhead | - | 10-20KB | 5-10KB |

**13-slide story estimate:**
- Raw assets: 13 × 250KB = 3.25MB
- As base64 JSON: 3.25MB × 1.33 = 4.3MB
- ZIP compressed: ~2.5MB (best case) to 10MB (worst case)

---

## Known Issues & Solutions

### Issue 1: 413 Payload Too Large

**Symptoms:**
- Extension shows "Backend error: 413"
- Occurs with stories > X slides (X depends on server config)

**Root Causes:**
1. **Express body size limit:** Default 100KB, configured to 50MB in render service
2. **Nginx/proxy limit:** Often 1-10MB default
3. **Vercel body size limit:** 4.5MB for Hobby, 10MB for Pro (non-configurable)

**Solutions:**

#### A) Increase Server Limits (Quick Fix)
```javascript
// Express (already done in render-service/server.js:15)
app.use(express.json({ limit: "50mb" }));
app.use(express.raw({ type: 'application/zip', limit: "50mb" }));
```

```nginx
# Nginx
http {
  client_max_body_size 50M;
}
```

#### B) Chunked Upload (Medium-term)
```javascript
// Extension: Split ZIP into 10MB chunks
async function uploadChunked(zipBlob, backendUrl) {
  const CHUNK_SIZE = 10 * 1024 * 1024; // 10MB
  const uploadId = crypto.randomUUID();
  const chunks = Math.ceil(zipBlob.size / CHUNK_SIZE);
  
  for (let i = 0; i < chunks; i++) {
    const start = i * CHUNK_SIZE;
    const end = Math.min(start + CHUNK_SIZE, zipBlob.size);
    const chunk = zipBlob.slice(start, end);
    
    await fetch(`${backendUrl}/upload-chunk`, {
      method: 'POST',
      headers: {
        'X-Upload-Id': uploadId,
        'X-Chunk-Index': i,
        'X-Total-Chunks': chunks
      },
      body: chunk
    });
  }
  
  // Trigger assembly
  const response = await fetch(`${backendUrl}/assemble`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ uploadId })
  });
  
  return response.json();
}
```

```javascript
// Backend: Reassemble chunks
const uploads = new Map(); // uploadId → {chunks: Map, total: number}

app.post('/upload-chunk', express.raw({ limit: '10mb' }), (req, res) => {
  const { uploadId, chunkIndex, totalChunks } = req.headers;
  
  if (!uploads.has(uploadId)) {
    uploads.set(uploadId, { chunks: new Map(), total: parseInt(totalChunks) });
  }
  
  const upload = uploads.get(uploadId);
  upload.chunks.set(parseInt(chunkIndex), req.body);
  
  res.json({ ok: true, received: upload.chunks.size, total: upload.total });
});

app.post('/assemble', async (req, res) => {
  const { uploadId } = req.body;
  const upload = uploads.get(uploadId);
  
  if (!upload || upload.chunks.size !== upload.total) {
    return res.status(400).json({ error: 'Incomplete upload' });
  }
  
  // Reassemble
  const parts = [];
  for (let i = 0; i < upload.total; i++) {
    parts.push(upload.chunks.get(i));
  }
  const zipBlob = Buffer.concat(parts);
  
  // Process ZIP...
  const result = await processZip(zipBlob);
  
  // Cleanup
  uploads.delete(uploadId);
  
  res.json(result);
});
```

#### C) Asset Streaming (Long-term, Best)
```javascript
// Instead of embedding in ZIP, upload assets to S3/GCS first
async function uploadWithStreaming(state) {
  const assetUrls = [];
  
  // 1. Upload each asset to GCS
  for (const [url, {buf, ct}] of state.assets) {
    const uploadUrl = await uploadToGCS(buf, ct);
    assetUrls.push(uploadUrl);
  }
  
  // 2. Send lightweight manifest with URLs (not data URLs)
  const manifest = {
    version: "1.0",
    title: extractTitle(state.baseUrl),
    image: assetUrls.filter(isImage),
    audio: assetUrls.filter(isAudio),
    transcript: extractTranscripts(state)
  };
  
  // 3. POST manifest (now < 100KB)
  await fetch(backendUrl, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ manifest })
  });
}
```

---

### Issue 2: 404 Not Found

**Symptoms:**
- Extension shows "Backend error: 404"
- Upload appears to succeed but video isn't processed

**Root Causes:**
1. Backend endpoint not deployed or incorrect URL
2. CORS blocking preflight OPTIONS request
3. Route mismatch (e.g., `/api/render` vs `/render`)

**Solutions:**

#### A) Verify Endpoint
```bash
# Check if backend is reachable
curl -I https://your-backend.com/api/render

# Expected: 200 OK or 405 Method Not Allowed (GET not supported)
# Bad: 404 Not Found
```

#### B) Fix CORS (if needed)
```javascript
// Express
const cors = require('cors');
app.use(cors({
  origin: ['chrome-extension://*'],
  methods: ['POST', 'OPTIONS'],
  allowedHeaders: ['Content-Type', 'X-Source-URL', 'X-Job-Id']
}));
```

#### C) Check Extension Config
```javascript
// Verify backendUrl in extension settings
chrome.storage.sync.get('backendUrl', ({backendUrl}) => {
  console.log('Backend URL:', backendUrl);
  // Should be: https://your-render-service.run.app/render
  // NOT: https://your-render-service.run.app/ (missing /render)
});
```

---

## Testing Commands

### 1. Test Payload Sizes
```bash
cd /Users/nguythe/DevAge/projects/AiCan_Read
export RENDER_SERVICE_URL="http://localhost:8080/render"
npx tsx scripts/debug-413-errors.ts
```

**Output:**
- Tests 1MB, 5MB, 10MB, 20MB, 50MB payloads
- Identifies exact size limit where 413 occurs
- Provides chunking recommendations

### 2. Integration Test
```bash
# Run full extension → render → YouTube flow
npm test -- extension-to-render.test.ts
```

### 3. Manual cURL Test
```bash
# Generate test manifest
cat > test-manifest.json <<EOF
{
  "version": "1.0",
  "title": "Test",
  "image": ["data:image/svg+xml;base64,..."],
  "audio": ["data:audio/wav;base64,..."],
  "transcript": ["Test slide"]
}
EOF

# Upload to render service
curl -X POST https://your-service.run.app/render \
  -H "Content-Type: application/json" \
  -d @test-manifest.json \
  -v
```

---

## Recommendations for CC1/CU2

### Immediate (< 1 hour):
1. **Run debug script:**
   ```bash
   npx tsx scripts/debug-413-errors.ts
   ```
2. **Check nginx/proxy config** on port 3003:
   ```bash
   # If using nginx
   grep client_max_body_size /etc/nginx/nginx.conf
   # Should be: client_max_body_size 50M;
   ```

3. **Test with small manifest** (3 slides):
   ```bash
   # Manually trigger extension with shorter story
   # If 3 slides work but 13 fail → size issue confirmed
   ```

### Short-term (< 1 day):
1. **Implement chunked upload** (see code above)
2. **Add progress indicator** in extension popup
3. **Add retry logic** with exponential backoff

### Long-term (< 1 week):
1. **Asset streaming to GCS/S3**
2. **Compression optimization** (WebP images, Opus audio)
3. **Resume capability** for interrupted uploads

---

## Files Created for Support

1. **`scripts/debug-413-errors.ts`** - Automated payload testing
2. **`tests/integration/extension-to-render.test.ts`** - E2E integration tests
3. **`docs/EXTENSION_UPLOAD_FLOW.md`** - This document

---

**Status:** Ready to assist CC1/CU2 with implementation  
**Next:** Await test results from `debug-413-errors.ts` script

