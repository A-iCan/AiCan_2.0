# Repo Alignment - Single Source of Truth

## Repository Boundaries

### AiCan_Read (Product Code)
**Location:** `/Users/nguythe/DevAge/projects/AiCan_Read`

**Responsibilities:**
- MV3 Chrome Extension (capture + auto-trigger)
- Extractor logic and tools
- Vercel API endpoints (`/api/pipeline`, `/api/generate`, etc.)
- Frontend (Next.js app)
- OpenStoryManifest schema (v1 canonical)

**Deployment:** Vercel (serverless)

### AiCan_2.0 (Coordination & Operations)
**Location:** `/Users/nguythe/DevAge` (repo root as AiCan_2.0 context)

**Responsibilities:**
- Bus coordination (`bus/message_bus.jsonl`, `bus/outbox/`)
- GitHub workflows and CI/CD
- Publisher automation (bridge, outbox processing)
- SOP documentation
- Outcome locks and experiments
- Agent coordination

**Deployment:** GitHub Pages, GitHub Actions

---

## Critical Gates

### P0: Audio Parity (No Exceptions)
**Rule:** `images.length === audio.length` for every manifest

**Enforcement:**
1. Pipeline API rejects with HTTP 422 if parity fails
2. KPI verification fails build if `audio_parity === false`
3. Outcome locks track `image_count`, `audio_count`, `audio_parity`

**Rationale:** Partial audio = broken user experience. Block publish, investigate root cause.

---

## Schema

### OpenStoryManifest v1 (Canonical)
```typescript
interface OpenStoryManifest {
  title: string;
  slides: Array<{
    image_ref: string;
    audio_ref: string;
    transcript?: string;
    duration_ms?: number;
    start_time_ms?: number;
    end_time_ms?: number;
  }>;
}
```

**Version:** v1 (frozen for this release)
**Validation:** Audio parity enforced at API layer

---

## Extension Versions

- **v2.0**: Production baseline (fast, reliable)
- **v2.1-exp**: Experimental (toggle-gated)
- **v2.5-pro**: Professional edition (MergeProof features)

**Default:** v2.0 for all auto-capture flows
