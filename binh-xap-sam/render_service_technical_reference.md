# AiCan Render Service - Technical Reference

## Directory Structure

```
AiCan_2.0/
├── DevAge/
│   ├── render-service/                    # Cloud Run service
│   │   ├── server.js                      # Main Express server (293 lines)
│   │   ├── package.json                   # Dependencies
│   │   ├── Dockerfile                     # Node.js 20-slim image
│   │   ├── README.md                      # Deployment guide
│   │   └── deploy.sh                      # Cloud Run deployment
│   ├── backend/services/
│   │   └── renderService.js               # Render pipeline (169 lines)
│   ├── k8s/canary/
│   │   └── aican-renderer.yaml            # Flagger canary config
│   └── VIDEO_PRODUCTION_STEP_BY_STEP.md  # Setup guide
│
├── apps/read/
│   ├── backend/services/
│   │   └── renderService.js               # AX1 implementation (169 lines)
│   ├── api/
│   │   └── pipeline.js                    # Vercel endpoint (98 lines)
│   ├── scripts/
│   │   ├── validate-render-service.ts     # Validation tests (141 lines)
│   │   └── smoke-test-pipeline.ts         # Smoke tests
│   ├── tests/integration/
│   │   └── extension-to-render.test.ts    # Jest tests (240 lines)
│   └── tools/gemini-extractor/
│       ├── render-mp4.sh                  # Reference script (142 lines)
│       └── youtube-pipeline.sh            # YouTube pipeline
│
├── aican/
│   └── monitoring/
│       └── metrics_exporter.py            # Prometheus metrics (726 lines)
│
└── podcast/
    └── scripts/
        └── ffmpeg-normalize.sh            # Audio normalization
```

---

## API Specification

### POST /render (Cloud Run Service)

**Request:**
```json
{
  "manifest": {
    "version": "1.0",
    "title": "Story Title",
    "image": [
      "https://example.com/img1.jpg",
      "data:image/jpeg;base64,/9j/4AAQSkZJRg..."
    ],
    "audio": [
      "https://example.com/audio1.mp3",
      "data:audio/mpeg;base64,ID3..."
    ],
    "transcript": [
      "First slide text",
      "Second slide text"
    ]
  },
  "bandit": {
    "selectedTitle": "AI-Generated Title",
    "selectedDescription": "Optimized description",
    "tags": ["AI", "Story", "Generated"]
  }
}
```

**Response (Success):**
```json
{
  "ok": true,
  "videoId": "dQw4w9WgXcQ",
  "renderTimeS": 45.2,
  "slides": 13,
  "videoPath": "/tmp/aican-abc123/output.mp4",
  "srtPath": "/tmp/aican-abc123/captions.srt"
}
```

**Response (P0 Gate Failure):**
```json
{
  "error": "P0 gate failed",
  "reason": "audio.length !== image.length",
  "audio": 12,
  "images": 13
}
```

### POST /api/pipeline (Vercel Serverless)

**Request:**
```json
{
  "manifest": {
    "slides": [
      {
        "image": "data:image/...",
        "audio": "data:audio/...",
        "transcript": "Slide text"
      }
    ]
  }
}
```

**Response:**
```json
{
  "ok": true,
  "job": "job_1730000000000",
  "outDir": "/vercel/path/PIPELINE_JOBS/job_...",
  "mp4": "/path/to/output.mp4",
  "srt": "/path/to/captions.srt"
}
```

### GET /health

**Response:**
```json
{
  "ok": true,
  "service": "aican-render",
  "ffmpeg": true
}
```

---

## Code Examples

### Using renderPipeline() (Node.js)

```javascript
const { renderPipeline } = require('./renderService.js');

async function example() {
  const manifest = {
    slides: [
      {
        image_ref: 'assets/img_0001.jpg',
        audio_ref: 'assets/aud_0001.mp3',
        transcript: 'Slide 1 text'
      },
      {
        image_ref: 'assets/img_0002.jpg',
        audio_ref: 'assets/aud_0002.mp3',
        transcript: 'Slide 2 text'
      }
    ]
  };

  try {
    const result = await renderPipeline(
      manifest,
      '/path/to/assets',
      '/path/to/output'
    );

    console.log(`Render completed in ${result.renderTimeS}s`);
    console.log(`Video: ${result.videoPath}`);
    console.log(`Captions: ${result.srtPath}`);
    console.log(`Manifest with timings:`, result.updatedManifest);
  } catch (error) {
    console.error('Render failed:', error);
  }
}
```

### Using Render Service API (JavaScript)

```javascript
async function renderVideo(manifest, bandit) {
  const response = await fetch('http://render-service:8080/render', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ manifest, bandit })
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(`Render failed: ${error.error}`);
  }

  const result = await response.json();
  return {
    videoId: result.videoId,
    duration: result.renderTimeS,
    slideCount: result.slides,
    files: {
      mp4: result.videoPath,
      srt: result.srtPath
    }
  };
}
```

### Calling from Vercel Edge Function

```typescript
// pages/api/render.ts
import { renderPipeline } from '@/backend/services/renderService';

export default async function handler(req, res) {
  if (req.method !== 'POST') return res.status(405).end();

  const { manifest } = req.body;

  try {
    // Validate P0 gate
    if (manifest.image?.length !== manifest.audio?.length) {
      return res.status(400).json({
        error: 'P0 gate failed',
        reason: 'Image/audio count mismatch'
      });
    }

    // Call render service
    const response = await fetch(
      process.env.RENDER_SERVICE_URL,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ manifest })
      }
    );

    if (!response.ok) {
      return res.status(response.status).json(await response.json());
    }

    const result = await response.json();
    res.json(result);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
}
```

### Performance Measurement

```typescript
// From validate-render-service.ts pattern
async function measureRenderPerformance() {
  const results = [];
  const slideCount = 13;
  const iterations = 3;

  for (let i = 0; i < iterations; i++) {
    const manifest = generateManifest(slideCount);
    const startTime = Date.now();

    const response = await fetch(RENDER_SERVICE_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ manifest })
    });

    const renderTimeS = (Date.now() - startTime) / 1000;
    const data = await response.json();

    results.push({
      slideCount,
      actualRenderTimeS: data.renderTimeS,
      totalTimeS: renderTimeS,
      success: response.ok
    });
  }

  // Statistical analysis
  const times = results.map(r => r.actualRenderTimeS);
  const mean = times.reduce((a, b) => a + b, 0) / times.length;
  const variance = times.reduce((a, b) => a + Math.pow(b - mean, 2), 0) / times.length;
  const stdDev = Math.sqrt(variance);
  const p95 = mean + 1.645 * stdDev;  // 95th percentile

  console.log(`Mean: ${mean.toFixed(2)}s`);
  console.log(`StdDev: ${stdDev.toFixed(2)}s`);
  console.log(`P95: ${p95.toFixed(2)}s`);
  console.log(`Time/slide: ${(mean / slideCount).toFixed(2)}s`);

  return { mean, stdDev, p95, timePerSlide: mean / slideCount };
}
```

---

## FFmpeg Command Breakdown

### Pass 1: Single Slide Encoding

**Function:** `ffmpegImageAudioToTs()` (server.js:207)

```bash
ffmpeg \
  -y                                          # Overwrite output
  -loop 1 \                                  # Loop image
  -i image.jpg \                             # Image input
  -i audio.mp3 \                             # Audio input
  -c:v libx264 \                             # Video codec: H.264
  -preset fast \                             # Encoding speed
  -crf 18 \                                  # Quality (0=lossless, 51=worst)
  -c:a aac \                                 # Audio codec
  -b:a 192k \                                # Audio bitrate
  -vf "scale=1920:1080:force_original_aspect_ratio=decrease,
       pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=black,
       setsar=1" \                           # Video filters
  -pix_fmt yuv420p \                         # Pixel format (compatibility)
  -shortest \                                # Match audio duration
  -f mpegts \                                # Container format
  segment_0000.ts                            # Output
```

**Key Flags Explained:**
- `-loop 1`: Loop image throughout audio duration
- `-crf 18`: Visually near-lossless quality (CRF scale: 0-51, lower=better)
- `-preset fast`: Balance between speed and compression (ultrafast, superfast, veryfast, faster, fast, medium, slow, slower, veryslow)
- `-shortest`: Stops encoding when shortest input ends (matches audio)
- `-setsar 1`: Set sample aspect ratio to 1:1 (square pixels)
- `-f mpegts`: MPEG-TS container allows frame-accurate concatenation

### Pass 2: Segment Concatenation

**Function:** `concatenateSegments()` (server.js:173)

```bash
ffmpeg \
  -y \                                       # Overwrite output
  -f concat \                                # Use concat demuxer
  -safe 0 \                                  # Allow file paths in list
  -i concat_list.txt \                       # Concat file list
  -c copy \                                  # Stream copy (no re-encode!)
  -bsf:a aac_adtstoasc \                    # AAC bitstream filter
  -movflags +faststart \                     # MP4 atoms at start (streaming)
  output.mp4                                 # Final output
```

**Concat List Format (concat_list.txt):**
```
file 'segment_0000.ts'
file 'segment_0001.ts'
file 'segment_0002.ts'
```

**Key Flags Explained:**
- `-f concat`: FFmpeg concat demuxer (magic!)
- `-safe 0`: Allow absolute/relative paths (security warning suppressed)
- `-c copy`: Stream copy mode - CRITICAL for speed, no re-encoding
- `-bsf:a aac_adtstoasc`: Convert AAC ADTS to ASC for MP4 container compatibility
- `-movflags +faststart`: Write MP4 metadata (moov atom) at beginning, enables streaming/preview

### Audio Duration Detection

**Function:** `getAudioDuration()` (renderService.js:43)

```bash
ffprobe \
  -v error \                                 # Suppress non-error output
  -show_entries format=duration \           # Query duration only
  -of default=noprint_wrappers=1:nokey=1 \  # JSON output, no wrappers
  audio.mp3

# Output: 3.5 (seconds as float)
```

---

## Performance Analysis Formulas

### P2 Gate Calculation

From server.js:72-83:
```javascript
const EXPECTED_TIME_PER_SLIDE = 7;   // seconds
const OVERHEAD = 15;                  // seconds (concat + upload prep)
const expected = slides * EXPECTED_TIME_PER_SLIDE + OVERHEAD;
const threshold = expected * 1.2;     // 20% safety buffer

// Examples:
// 13 slides: 13*7 + 15 = 106s * 1.2 = 127.2s
// 20 slides: 20*7 + 15 = 155s * 1.2 = 186s
// 5 slides:  5*7 + 15 = 50s * 1.2 = 60s
```

### Statistical P95 Calculation

From validate-render-service.ts:78:
```typescript
const mean = times.reduce((a, b) => a + b, 0) / times.length;
const variance = times.reduce((a, b) => a + Math.pow(b - mean, 2), 0) / times.length;
const stdDev = Math.sqrt(variance);
const p95 = mean + 1.645 * stdDev;  // Z-score for 95th percentile

// Example: mean=100, stdDev=10
// p95 = 100 + 1.645*10 = 116.45s
```

---

## Error Handling

### P0 Gate Failures (Unrecoverable)

```javascript
// audio.length !== image.length
{
  "error": "P0 gate failed",
  "reason": "audio.length !== image.length",
  "audio": 12,
  "images": 13
}
```

Response: **400 Bad Request**

### FFmpeg Execution Failures

```javascript
try {
  await exf('ffmpeg', args);
} catch (err) {
  // err = {
  //   code: 1,
  //   signal: null,
  //   killed: false,
  //   stdout: '...',
  //   stderr: 'ffmpeg error message'
  // }
  throw new Error(`FFmpeg failed: ${err.message}`);
}
```

Response: **500 Internal Server Error**

### Asset Download Failures

```javascript
// If fetch fails or times out
try {
  const r = await fetch(imgUrl);
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  const buf = await r.buffer();
  fs.writeFileSync(imgPath, buf);
} catch (err) {
  // Fall back or throw
  throw new Error(`Asset download failed: ${err.message}`);
}
```

Response: **500 Internal Server Error**

---

## Configuration & Tuning

### Concurrency Control

From server.js:159:
```javascript
const limit = pLimit(4);  // Max 4 concurrent ffmpeg processes

// Tuning guide:
// CPU cores    | Optimal concurrency
// 1-2          | 1-2
// 4-8          | 3-4
// 16+          | 8-12
// Memory: Each ffmpeg process ≈ 100-200MB at CRF=18
```

### Quality Settings

From server.js:207-212:
```javascript
// CRF (Constant Rate Factor) scale:
// 0   = lossless (huge file)
// 18  = visually near-lossless (default, recommended)
// 23  = high quality (x264 default)
// 28  = good quality (smaller)
// 51  = worst quality

// Preset (encoding speed):
// ultrafast, superfast, veryfast, faster, fast, medium, slow, slower, veryslow
// Faster = lower compression, larger files
// Current: 'fast' = good balance
```

### Resolution & Aspect Ratio

From renderService.js:102:
```javascript
const RESOLUTION = { w: 1920, h: 1080 };  // 1080p FHD

// Video filter pipeline:
// 1. scale: Resize to 1920x1080, maintaining aspect ratio
// 2. pad: Add black bars to match 1920x1080
// 3. setsar: Set pixel aspect ratio to 1:1 (square pixels)

// Filter graph:
// scale=1920:1080:force_original_aspect_ratio=decrease,
// pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=black,
// setsar=1
```

---

## Environment Variables

### Required for YouTube Upload
```bash
YT_CLIENT_ID="your-client-id-here"
YT_CLIENT_SECRET="your-client-secret-here"
YT_REFRESH_TOKEN="your-refresh-token-here"
```

### Optional
```bash
PORT=8080                          # Server port (default: 8080)
YT_OFF=true                        # Skip YouTube upload (test mode)
RENDER_SERVICE_URL="http://..."    # For orchestrator endpoints
```

### Kubernetes Secrets Example

```bash
kubectl create secret generic aican-youtube \
  --from-literal=client-id="..." \
  --from-literal=client-secret="..." \
  --from-literal=refresh-token="..." \
  -n aican
```

---

## Monitoring & Observability

### Health Check
```bash
curl http://localhost:8080/health
# {"ok":true,"service":"aican-render","ffmpeg":true}
```

### Performance Metrics
```javascript
// Every response includes:
{
  "renderTimeS": 45.2,              // Total render time
  "slides": 13,                     // Number of slides
  "videoPath": "/tmp/.../output.mp4",
  "srtPath": "/tmp/.../output.srt"
}
```

### Logging
```bash
# In server.js and renderService.js:
console.log('Render complete:', finalVideoPath);
console.warn(`P2 gate warning: ${renderTimeS}s > ${threshold}s`);
console.error('Render error:', error);
```

### Prometheus Metrics

The infrastructure supports:
```
aican_render_time_seconds{slides="13"} 45.2
aican_render_success_total{slides="13"} 1
aican_render_failures_total{reason="p0_gate_failed"} 0
```

(Currently framework-only, needs collector implementation)

---

## Troubleshooting

### "FFmpeg not found"
```bash
# Check ffmpeg availability
ffmpeg -version

# In Docker, install:
RUN apt-get install -y libfreetype6 libfontconfig1
```

### "P0 gate failed: audio.length !== image.length"
```javascript
// Fix: Ensure manifest has matching arrays
{
  "image": [url1, url2, url3],      // 3 items
  "audio": [url1, url2, url3],      // 3 items (MUST MATCH!)
  "transcript": [text1, text2, text3]
}
```

### "P2 gate exceeded" (warning)
```
Expected: 13 slides * 7 s/slide + 15s = 106s
Threshold: 106s * 1.2 = 127.2s
Actual: 150s

Solutions:
1. Increase CRF (faster but lower quality): -crf 23
2. Increase concurrency: pLimit(8)
3. Use faster preset: -preset veryfast
4. Reduce resolution: scale=1280:720
```

### YouTube Upload Fails
```bash
# Check credentials
export YT_OFF=false  # Enable upload
curl http://localhost:8080/render  # Try render

# Verify OAuth refresh token is valid
gcloud auth print-refresh-token
```

### Memory Issues
```bash
# Monitor during render:
watch -n 1 'ps aux | grep ffmpeg'

# Reduce concurrency if OOM:
const limit = pLimit(2);  # Instead of 4
```

---

## Performance Benchmarks

From validate-render-service.ts measurements:

| Slides | Mean Time | StdDev | P95 | Time/Slide |
|--------|-----------|--------|-----|-----------|
| 3      | 35s       | 2s     | 40s | 11.7s     |
| 5      | 50s       | 3s     | 55s | 10.0s     |
| 10     | 95s       | 5s     | 103s| 9.5s      |
| 13     | 120s      | 6s     | 130s| 9.2s      |

**Key insight:** P2 threshold formula accounts for ±20% variability

---

## References

- [FFmpeg Documentation](https://ffmpeg.org/ffmpeg-all.html)
- [FFmpeg libx264 Options](https://trac.ffmpeg.org/wiki/Encode/H.264)
- [MP4 Fast Start](https://trac.ffmpeg.org/wiki/Encode/mpeg4)
- [Google YouTube API](https://developers.google.com/youtube/v3)
- [Flagger Progressive Delivery](https://flagger.app/)
