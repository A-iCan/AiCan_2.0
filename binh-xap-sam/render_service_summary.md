# AiCan 2.0 Video Rendering/Export Service - Comprehensive Inventory

## Summary
The AiCan_2.0 codebase contains a sophisticated two-pass parallel FFmpeg-based video rendering pipeline optimized for high-quality MP4 production with SRT caption support. The implementation spans multiple microservices with performance instrumentation already in place.

---

## Files Found

### 1. Core Render Service Implementation

#### **Primary Render Service (Production)**
- **Path:** `/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/render-service/`
- **Files:**
  - `server.js` (293 lines) - Express.js server with FFmpeg orchestration
  - `package.json` - Dependencies: express, ffmpeg-static, p-limit, googleapis
  - `Dockerfile` - Node.js 20 slim with ffmpeg libraries
  - `README.md` - Deployment guide
  - `deploy.sh` - Cloud Run deployment script

#### **Backend Render Services** (2 implementations)
1. **Apps/Read Implementation**
   - Path: `/Users/nguythe/DevAge/projects/AiCan_2.0/apps/read/backend/services/renderService.js` (169 lines)
   - Implementation: AX1's robust two-pass parallel rendering
   - Key Classes: `renderPipeline()`, `renderTwoPassParallel()`

2. **DevAge Backend Implementation**
   - Path: `/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/backend/services/renderService.js` (169 lines)
   - Same architecture as apps/read version

### 2. API Endpoints

#### **Pipeline API**
- **Path:** `/Users/nguythe/DevAge/projects/AiCan_2.0/apps/read/api/pipeline.js` (98 lines)
- **Purpose:** Receives manifest from Chrome extension, processes assets, renders video
- **Implementation:** Vercel serverless endpoint with 50MB body size limit
- **Audio Metadata:** Uses `music-metadata` library for duration detection

### 3. Rendering Tools

#### **Bash Rendering Script**
- **Path:** `/Users/nguythe/DevAge/projects/AiCan_2.0/apps/read/tools/gemini-extractor/render-mp4.sh` (142 lines)
- **Purpose:** Reference implementation combining images + audio + captions
- **Steps:** Image sequence concat → Audio concat → Video creation → Audio mux → Caption overlay

#### **FFmpeg Normalization**
- **Path:** `/Users/nguythe/DevAge/projects/AiCan_2.0/podcast/scripts/ffmpeg-normalize.sh`
- **Purpose:** Audio normalization pipeline

### 4. Testing & Validation

#### **Render Service Validation Tests**
- **Path:** `/Users/nguythe/DevAge/projects/AiCan_2.0/apps/read/scripts/validate-render-service.ts` (141 lines)
- **Purpose:** Phase 1 validation with empirical measurements
- **Test Cases:** 3, 5, 10, 13 slide manifests
- **Measurements:** Mean, StdDev, P95 latency calculations
- **Output:** JSON results with statistical analysis

#### **Integration Test Suite**
- **Path:** `/Users/nguythe/DevAge/projects/AiCan_2.0/apps/read/tests/integration/extension-to-render.test.ts` (240 lines)
- **Test Coverage:**
  1. OpenStoryManifest validation (P0 gate: audio.length === image.length)
  2. Performance (P2 gate: ≤120s @ 13 slides)
  3. SRT caption generation
  4. Upload size limits (10MB, 50MB chunking)
  5. Bandit integration
  6. Health checks

### 5. Deployment & Infrastructure

#### **Kubernetes Canary Configuration**
- **Path:** `/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/k8s/canary/aican-renderer.yaml`
- **Features:**
  - Flagger-based progressive delivery
  - Metrics-driven rollout (success-rate, latency)
  - Pre-rollout smoke tests
  - Automated canary analysis

#### **Docker Configuration**
- **Path:** `/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/render-service/Dockerfile`
- **Base:** Node.js 20-slim
- **Dependencies Installed:**
  - libfreetype6 (font rendering)
  - libfontconfig1 (font config)
- **Port:** 8080
- **Entrypoint:** `node server.js`

### 6. Monitoring & Metrics

#### **Prometheus Metrics Exporter**
- **Path:** `/Users/nguythe/DevAge/projects/AiCan_2.0/aican/monitoring/metrics_exporter.py` (726 lines)
- **Collector Types:** WorkflowMetrics, AgentMetrics, CircuitBreaker, SystemHealth
- **Metrics Supported:**
  - Render time tracking (renderTimeS)
  - Workflow execution times
  - Agent approval metrics
  - Circuit breaker state
  - System uptime

---

## Implementation Architecture

### Two-Pass Parallel Rendering Pipeline

```
Pass 0: Validation & Duration Detection
├─ ffprobe for precise audio durations
├─ Validate manifest (P0 gate)
└─ Set slide timings (cumulative ms)

Pass 1: Parallel Segment Rendering (4 concurrent)
├─ Input: Image + Audio pairs
├─ FFmpeg encode: libx264, CRF=18, 1920x1080p
├─ Container: MPEG-TS (.ts) for robust concat
├─ Video Filter: scale + pad + setsar
├─ Audio: AAC 192k, shortest flag ensures sync
└─ Output: 4 parallel .ts segment files

Pass 2: Serial Concatenation
├─ Input: N .ts segment files
├─ FFmpeg concat demuxer (stream copy)
├─ AAC ADTS to ASC bitstream filter
├─ Fast start flag for web playback
└─ Output: final_output.mp4

SRT Generation:
├─ Parse manifest transcripts
├─ Calculate timestamps from durations
├─ Format as SubRip (HH:MM:SS,mmm)
└─ Output: final_output.srt
```

### Key FFmpeg Commands

**Pass 1: Image + Audio → TS Segment**
```bash
ffmpeg -y -loop 1 -i image.jpg -i audio.mp3 \
  -c:v libx264 -preset fast -crf 18 \
  -c:a aac -b:a 192k \
  -vf "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1" \
  -pix_fmt yuv420p -shortest -f mpegts output.ts
```

**Pass 2: TS Segments → MP4**
```bash
ffmpeg -y -f concat -safe 0 -i concat_list.txt \
  -c copy -bsf:a aac_adtstoasc \
  -movflags +faststart output.mp4
```

---

## Key Functions for MP4 Rendering

### Main Entry Points

1. **`renderPipeline(manifest, assetDir, outputDir)`** (apps/read/backend/services/renderService.js:19)
   - Orchestrates full 3-pass rendering
   - Returns: `{ videoPath, srtPath, renderTimeS, updatedManifest }`

2. **`POST /render` Endpoint** (DevAge/render-service/server.js:20)
   - Accepts OpenStoryManifest or legacy sourceUrl
   - P0 gate validation: audio.length === image.length
   - Returns: `{ ok, videoId, renderTimeS, slides, videoPath, srtPath }`

3. **`POST /api/pipeline` Endpoint** (apps/read/api/pipeline.js:12)
   - Vercel serverless implementation
   - Converts data URLs to binary files
   - Uses music-metadata for audio duration

### Core Functions

| Function | Purpose | Location |
|----------|---------|----------|
| `getAudioDuration()` | ffprobe duration detection | renderService.js:43 |
| `validateAndSetDurations()` | Pass 0: Timing calculation | renderService.js:60 |
| `renderTwoPassParallel()` | Pass 1 & 2 orchestration | renderService.js:80 |
| `ffmpegImageAudioToTs()` | TS segment encoding | server.js:207 |
| `concatenateSegments()` | MP4 final assembly | server.js:173 |
| `generateSRT()` | Caption generation | renderService.js:141 |
| `buildSrt()` | SRT formatting | server.js:186 |
| `uploadYouTube()` | YouTube integration | server.js:216 |
| `downloadAssets()` | URL/dataURL asset handling | server.js:120 |
| `renderSegmentsParallel()` | Concurrency management | server.js:158 |

---

## Performance Instrumentation

### Built-in Timing Metrics

1. **Render Time Tracking** (server.js:21, 70)
   - `renderTimeS = (Date.now() - startTime) / 1000`
   - Returned in response: `{ renderTimeS }`

2. **Dynamic P2 Gate** (server.js:72-83)
   - Baseline: 7 seconds/slide + 15 seconds overhead
   - Threshold: expected * 1.2 (20% buffer)
   - Formula: `slides × 7 + 15 × 1.2`
   - Examples:
     - 13 slides: ~124 seconds
     - 20 slides: ~180 seconds

3. **Validation Script Measurements** (validate-render-service.ts:23-85)
   - Test sizes: 3, 5, 10, 13 slides (n=3 runs each)
   - Statistical outputs: Mean, StdDev, P95
   - Per-slide timing: `mean / slideCount`
   - Saves results to JSON with timestamp

4. **Prometheus Integration** (metrics_exporter.py)
   - Histogram buckets for render times
   - Workflow execution metrics
   - Per-strategy performance tracking
   - No current render-specific collectors (extensible)

### Performance Characteristics

From the codebase analysis:
- **Concurrency:** 4 parallel ffmpeg processes
- **Video Codec:** H.264 (libx264)
- **Video Quality:** CRF 18 (visually near-lossless)
- **Video Resolution:** 1920x1080 (1080p)
- **Audio Codec:** AAC
- **Audio Bitrate:** 192 kbps
- **Encoding Preset:** fast (balances speed/quality)

---

## Quality Gates (KPI Implementation)

### P0 Gate: Data Integrity
```javascript
// server.js:45-52
if (storyManifest.audio?.length !== storyManifest.image?.length) {
  return res.status(400).json({ 
    error: "P0 gate failed",
    reason: "audio.length !== image.length"
  });
}
```

### P1 Gate: Slide Sync
- Ensures video segment duration matches audio duration
- FFmpeg `-shortest` flag enforces this (renderService.js:104)

### P2 Gate: Performance
- Render time monitoring (server.js:72-83)
- Dynamic threshold based on slide count
- Warning logged if exceeded (not hard failure)

---

## OpenStoryManifest Format

```typescript
interface OpenStoryManifest {
  version: "1.0";
  title: string;
  image: string[];        // URLs or data:image/...
  audio: string[];        // URLs or data:audio/...
  transcript: string[];   // Slide text for SRT
  
  // Optional: added by validation pass
  slides?: {
    image_ref: string;
    audio_ref: string;
    transcript: string;
    duration_ms: number;
    start_time_ms: number;
    end_time_ms: number;
  }[];
}
```

---

## Deployment Configuration

### Cloud Run (Recommended)
```bash
gcloud secrets create youtube-client-id --data-file=- <<< "YOUR_CLIENT_ID"
gcloud secrets create youtube-client-secret --data-file=- <<< "YOUR_SECRET"
gcloud secrets create youtube-refresh-token --data-file=- <<< "YOUR_REFRESH_TOKEN"

./deploy.sh YOUR_PROJECT_ID us-central1
```

### Kubernetes Canary
- Progressive traffic shifting: 10% → 20% → ... → 100%
- Metrics checks: success-rate ≥99%, latency ≤500ms
- Pre-rollout smoke tests via webhook
- Automatic rollback on gate failure

### Environment Variables
| Variable | Purpose | Required |
|----------|---------|----------|
| PORT | Server port (default 8080) | No |
| YT_CLIENT_ID | YouTube OAuth | Yes* |
| YT_CLIENT_SECRET | YouTube OAuth | Yes* |
| YT_REFRESH_TOKEN | YouTube OAuth | Yes* |
| YT_OFF | Skip upload (set to "true") | No |
| RENDER_SERVICE_URL | Orchestrator URL | Yes (orchestrator) |

---

## NPM Dependencies

**render-service/package.json:**
```json
{
  "express": "^4.18.2",           // Web server
  "node-fetch": "^2.7.0",         // HTTP requests
  "ffmpeg-static": "^5.2.0",      // Bundled FFmpeg
  "p-limit": "^3.1.0",            // Concurrency control
  "googleapis": "^128.0.0"        // YouTube API
}
```

**apps/read/api/pipeline.js:**
```json
"music-metadata": "^8.x"  // Audio duration detection
```

---

## Test Coverage

### Functional Tests
- ✓ Manifest validation (P0 gate)
- ✓ Performance timing (P2 gate: ≤120s @ 13 slides)
- ✓ SRT caption generation
- ✓ Audio/video synchronization
- ✓ Upload size handling (10MB, 50MB chunking)
- ✓ Bandit metadata integration
- ✓ Health check endpoints

### Smoke Tests
- Pre-rollout validation via K8s webhook
- 13-slide baseline test (≤120s threshold)
- YouTube upload verification
- Caption sync validation

---

## Performance Optimization Already Implemented

1. **Parallel Rendering:** 4 concurrent ffmpeg processes
2. **Stream Copy (Pass 2):** No re-encoding, direct concat
3. **Fast Preset:** Balanced speed/quality
4. **Temporary File Cleanup:** Auto-cleanup after 5 seconds
5. **Concurrency Limiting:** p-limit prevents resource exhaustion
6. **Web Optimization:** `-movflags +faststart` for streaming
7. **MPEG-TS Container:** More robust for concatenation

---

## Integration Points

### Extension → Orchestrator → Render Service → YouTube
```
Chrome Extension (MV3)
    ↓ (OpenStoryManifest)
Vercel Orchestrator (/api/pipeline)
    ↓ (manifest + assets)
Cloud Run Render Service (/render)
    ↓ (MP4 + SRT)
YouTube API (upload + captions)
```

### Bandit Integration
- Optional metadata in render request
- Title/description selection from bandit
- Tags for YouTube metadata
- CTR/RPM tracking for optimization

---

## Current Status

✓ Production-ready two-pass FFmpeg pipeline
✓ P0/P1/P2 KPI gates implemented
✓ YouTube integration with OAuth2
✓ SRT caption support
✓ Kubernetes canary deployment
✓ Prometheus metrics exporter framework
✓ Comprehensive test suite (integration + validation)
✓ Performance instrumentation (renderTimeS, P95 measurements)
✓ Cloud Run optimized (ffmpeg-static bundled)

⚠ Opportunities for enhancement:
- Render-specific Prometheus collectors (currently framework only)
- Advanced profiling per ffmpeg stage (Pass 0/1/2 breakdown)
- GPU acceleration support (not currently implemented)
- Caching layer for assets
- Distributed rendering coordination
