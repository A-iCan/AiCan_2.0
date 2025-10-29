# Repository Coordination: AiCan_Read ↔ AiCan_2.0

**Date:** 2025-10-28  
**Coordination ID:** cg-align-2025-10-28T-01  
**Status:** ACTIVE

---

## Repository Boundaries

### AiCan_Read (This Repository)
**Purpose:** Content extraction, manifest generation, Vercel API  
**Deployment:** Vercel serverless  
**Components:**
- Chrome MV3 extensions (v1, v2.0, v2.1-exp, v2.5-pro)
- Gemini extractor tools
- OpenStoryManifest v1 schema
- `/api/pipeline` endpoints (Vercel)
- ADSM Lite (DRS, KPI Gates, Bandit)

### AiCan_2.0 (Separate Repository)
**Purpose:** Bus coordination, ops workflows, publishing  
**Deployment:** (To be determined - likely K8s)  
**Components:**
- Agent coordination bus
- SOP archival and housekeeping
- Video rendering pipeline
- YouTube upload automation
- Platform infrastructure

---

## Critical Findings

### Audio Capture Inconsistency

**Evidence:**
1. **Complete run** (13 images + 13 audio): `tools/gemini-extractor/COMPLETE-PACKAGE-FINAL/`
   - ✅ Proves end-to-end viability
   - Stats: `{ "images": 13, "audio": 13, "pages": 12 }`

2. **Partial runs** (images but `audio: []`): Found in other extraction attempts
   - ❌ Indicates incomplete capture
   - Must be blocked by P0 gate

**Root Cause:** Inconsistent audio extraction across different flows/versions

**Resolution:** Enforce audio parity at P0 gate level (blocking)

---

## OpenStoryManifest v1 - Single Source of Truth

### Schema

```json
{
  "version": "1.0",
  "format": "OpenStoryManifest",
  "title": "Story Title",
  "author": "Gemini AI",
  "language": "en",
  "createdAt": "ISO 8601 timestamp",
  "sourceUrl": "https://gemini.google.com/share/...",
  "slides": [
    {
      "id": "1",
      "title": "Page 1",
      "text": "Slide text/caption",
      "image": "assets/image_01.png",
      "audio": "assets/audio_01.ogg",
      "language": "en",
      "durationSec": 4
    }
  ],
  "meta": {
    "extractor": "version-identifier",
    "extractedAt": "ISO 8601 timestamp",
    "totalSlides": 13,
    "languageMix": "en"
  }
}
```

### P0 Requirements

**CRITICAL:** Every slide MUST have:
- `image` field (non-empty)
- `audio` field (non-empty)
- `durationSec > 0`

**Validation Rule:**
```javascript
images.length === audio.length === slides.length
```

**Gate Behavior:**
- ✅ Pass: Proceed to publish
- ❌ Fail: Block pipeline, notify, require fix

---

## Extension Version Status

Per `tools/VERSION_COMPARISON.md`:

| Version | Status | Purpose | Audio Capture |
|---------|--------|---------|---------------|
| **v1.0** | ✅ Stable | Baseline | Manual, 80% reliable |
| **v2.0** | ✅ **PRODUCTION** | Optimized selectors | Auto, 100% reliable |
| **v2.1-exp** | 🧪 Experimental | Text extraction | TBD (test needed) |
| **v2.5-pro** | 🧪 Experimental | Full features (SRT, dedup) | TBD (test needed) |

**Decision:** Use **v2.0** as production default

---

## Coordination Directives

### Directive 1: Repo Alignment
**ID:** `cg-align-2025-10-28T-01`  
**To:** CC1, CC2, CU1, CU2, GG, CH

**Goal:** Establish clear repo boundaries and single source of truth

**Steps:**
1. AiCan_Read = extension + extractor + Vercel API
2. AiCan_2.0 = bus/workflows/publisher
3. Adopt OpenStoryManifest v1 across all paths
4. Block publish when `audio.length !== image.length`

**Gates:**
- P0: No runs with `audio: []`
- P1: `images === audio` per run
- P2: Render ≤ 120s @ 13 slides

---

### Directive 2: Extension → Pipeline
**ID:** `cg-ext-pipe-2025-10-28T-02`  
**To:** CU1, CU2, CC1, CC2

**Goal:** Auto POST to `/api/pipeline` on Gemini share load

**Steps:**
1. Use v2.0 as default; v2.1-exp behind toggle
2. POST `sourceUrl` to `/api/pipeline`
3. Backend maps to manifest and validates audio parity
4. Hard-fail + notify if parity check fails

**Gates:**
- P0: POST returns `videoId`
- P1: 0% audio-missing rate across 5 test stories

---

### Directive 3: Monetization Hook
**ID:** `cg-monetize-2025-10-28T-03`  
**To:** GG, CH

**Goal:** Bandit-based titles/thumbnails at publish

**Steps:**
1. Generate 3 title/desc and 3 thumbs per video
2. Epsilon-greedy `pick()` at upload; log choice
3. Add `reward()` from CTR/watch-time daily

**KPIs:**
- CTR +8% vs control
- RPM +5% @ 30 days

---

## Implementation Status

### ✅ Completed

1. **Audio Parity Validation** - `test-automation/validate-manifest.mjs`
   - Enforces `audio.length === image.length`
   - OpenStoryManifest v1 schema validation
   - Integrated into ADSM workflow

2. **KPI Gate Enhancement** - Updated `test-automation/verify-kpis.mjs`
   - Added P0 audio parity threshold
   - Enforces `audio_count === image_count`
   - Blocks on parity violation

3. **ADSM Workflow Update** - `.github/workflows/adsm-vercel.yml`
   - Runs manifest validation on all extractions
   - Enforces parity before deployment
   - Hard-fails on violation

### ⏳ Pending

1. **Extension Auto-POST** (CU1/CU2)
   - Wire v2.0 extension to POST `sourceUrl` to `/api/pipeline`
   - Implement toggle for v2.1-exp

2. **Pipeline API** (CC1/CC2)
   - Create `/api/pipeline` endpoint
   - Validate manifest on receipt
   - Return `videoId` or hard-fail

3. **Bandit Integration** (GG/CH)
   - Generate 3x titles/thumbs
   - Implement `pick()` at upload
   - Add `reward()` feedback loop

---

## Testing Protocol

### Test Suite: 5 Stories

Run extraction on 5 different Gemini shares using v2.0:

1. **Story 1:** Baseline (Pipkin & Bao - already validated)
2. **Story 2:** Different language
3. **Story 3:** Different length (< 10 slides)
4. **Story 4:** Different length (> 15 slides)
5. **Story 5:** Different theme

**Success Criteria:**
- ✅ 5/5 extractions complete
- ✅ 0% audio-missing rate
- ✅ All manifests pass parity validation
- ✅ All return `videoId` from pipeline

---

## Monitoring & Alerts

### Metrics to Track

1. **Extraction Success Rate:** % of runs with parity pass
2. **Audio Capture Rate:** % of slides with audio
3. **Pipeline Completion Rate:** % of POSTs returning videoId
4. **Monetization Lift:** CTR/RPM improvement via Bandit

### Alert Thresholds

- 🔴 **P0 Alert:** Any run with `audio.length !== image.length`
- 🟠 **P1 Alert:** Audio capture rate < 95%
- 🟡 **P2 Alert:** Pipeline completion rate < 90%

---

## Next Actions (Today)

**Immediate (CU1/CC1):**
1. Add parity gate to build/publish flow
2. Test manifest validator on 5 stories
3. Confirm 0% audio-missing rate

**Near-term (CU2/CC2):**
1. Wire extension auto-POST
2. Implement `/api/pipeline` endpoint
3. Hard-fail on parity violation

**Ongoing (GG/CH):**
1. Set up Bandit infrastructure
2. Generate creative variants
3. Implement feedback loop

---

**Status:** Guardrails implemented, awaiting integration testing  
**Coordination:** Active via Issue #216
