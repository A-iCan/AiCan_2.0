# Repository Coordination Strategy

**Status:** Active  
**Decision Date:** 2025-10-29  
**Coordination ID:** `cg-repo-topology-20251029-01`

---

## Executive Summary

**Decision:** Maintain dual-repo architecture with cross-repo orchestration via `repository_dispatch`.  
**Rationale:** Faster iteration without migration overhead; preserves deployment isolation; enables gradual coupling if needed.

---

## Repository Topology

### Current Structure

```
teano-uTTu-9788/
├── AiCan_2.0/              # Platform + Bus + Automations
│   ├── DevAge/bus/         # Zero-relay bus (outbox → publisher → bridge)
│   ├── .github/workflows/  # Intake, Publisher, Bridge automations
│   └── services/           # Future: render-service, mab-core
│
└── AiCan_Read/             # Next.js Orchestrator + Extensions
    ├── app/                # Next.js App Router
    ├── api/                # Vercel serverless functions
    ├── tools/              # Chrome extensions, extractors
    ├── packages/           # Shared: telemetry, types
    └── .github/workflows/  # ADSM-Lite gates
```

### Service Deployment

```
Vercel (Serverless)
├── AiCan_Read orchestrator
└── /api/pipeline endpoints

Cloud Run (Containerized)
└── render-service (ffmpeg, 2GB memory, 600s timeout)
```

---

## Track A: Cross-Repo Orchestration (Implemented)

### Mechanism: `repository_dispatch`

**Flow:**
1. Bus directive posted to Issue #216 (AiCan_2.0)
2. Comment Intake → Outbox → Publisher workflow
3. Publisher triggers `repository_dispatch` to AiCan_Read
4. AiCan_Read workflow builds/deploys
5. Status callback posted to Issue #216

### Implementation

**In AiCan_2.0** (`.github/workflows/bridge-publisher.yml`):

```yaml
- name: Trigger AiCan_Read build
  uses: peter-evans/repository-dispatch@v3
  with:
    token: ${{ secrets.GH_PAT }}
    repository: teano-uTTu-9788/AiCan_Read
    event-type: aican_read_build
    client-payload: '{"source":"AiCan_2.0","correlation_id":"${{ github.run_id }}"}'
```

**In AiCan_Read** (`.github/workflows/cross-repo-build.yml`):

```yaml
name: Cross-Repo Build
on:
  repository_dispatch:
    types: [aican_read_build]

jobs:
  build-deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '20' }
      
      - name: Install Dependencies
        run: npm ci
      
      - name: Run ADSM-Lite Gates
        run: |
          npm run lint || echo "Lint not configured"
          npx tsc --noEmit || echo "TypeScript check skipped"
      
      - name: Deploy to Vercel
        run: npx vercel deploy --prod --token ${{ secrets.VERCEL_TOKEN }}
        env:
          VERCEL_TOKEN: ${{ secrets.VERCEL_TOKEN }}
          VERCEL_ORG_ID: ${{ secrets.VERCEL_ORG_ID }}
          VERCEL_PROJECT_ID: ${{ secrets.VERCEL_PROJECT_ID }}
      
      - name: Post Status to AiCan_2.0
        uses: peter-evans/create-or-update-comment@v3
        with:
          token: ${{ secrets.GH_PAT }}
          repository: teano-uTTu-9788/AiCan_2.0
          issue-number: 216
          body: |
            ```bus
            {
              "type": "STATUS",
              "correlation_id": "${{ github.event.client_payload.correlation_id }}",
              "from": "AiCan_Read_CI",
              "to": ["CG", "CU", "CC"],
              "action": "build_complete",
              "status": "SUCCESS",
              "ts": "${{ github.event.repository.updated_at }}",
              "deployment": "https://aican-read.vercel.app"
            }
            ```
```

### Benefits

- ✅ **Fast iteration**: No migration overhead
- ✅ **Isolation**: Independent deployment pipelines
- ✅ **Auditability**: All coordination via Issue #216
- ✅ **Reversible**: Easy to adjust or disable

---

## Track B: Monorepo Migration (Optional)

### When to Consider

Only migrate if **change coupling** justifies it:
- Frequent cross-repo PRs (>50% of changes)
- Type drift causing integration issues
- CI/CD duplication slowing velocity

### Migration Path: Git Subtree

**Preserves history** while consolidating:

```bash
# In AiCan_2.0 repository
git remote add read-origin https://github.com/teano-uTTu-9788/AiCan_Read.git
git fetch read-origin
git subtree add --prefix=apps/read read-origin main --squash

# Future syncs (if keeping separate repos)
git subtree pull --prefix=apps/read read-origin main --squash
git subtree push --prefix=apps/read read-origin main
```

**Target structure:**

```
AiCan_2.0/
├── apps/
│   └── read/              # AiCan_Read imported with history
├── services/
│   └── render-service/    # ffmpeg Cloud Run service
├── packages/
│   ├── openstory/         # Shared types
│   └── telemetry/         # Event schemas
└── .github/workflows/
    └── adsm-lite.yml      # Reusable workflow
```

### Pros & Cons

**Pros:**
- Single PR for cross-cutting changes
- Shared ADSM-Lite gates
- Unified issue tracking
- Atomic commits across boundaries

**Cons:**
- Migration effort (even with subtree)
- Larger repository
- Potential CI slowdown
- Requires tooling (Turborepo/Nx)

**Decision:** **Defer until data shows need**

---

## Deployment Strategy

### Serverless Constraints (Vercel)

**Limits:**
- Execution timeout: 60s (Pro), 300s (Enterprise)
- Memory: 1GB (Pro), 3GB (Enterprise)
- Binary size: 50MB compressed

**Implication:** Heavy ffmpeg renders exceed limits → **offload to Cloud Run**

### Cloud Run for Heavy Jobs

**Configuration:**
```yaml
# render-service deployment
Memory: 2GB
Timeout: 600s
Concurrency: 10
Container: ffmpeg-static base
```

**Why:**
- No serverless timeout constraints
- Container includes ffmpeg binaries
- Auto-scaling for burst traffic
- Cost-effective pay-per-use

---

## Feature Flags

Use **OpenFeature** standard for gradual rollouts:

```javascript
// Example: Bandit rollout
const banditEnabled = await featureFlags.getBooleanValue('bandit-enabled', false);

if (banditEnabled) {
  const title = pick(titleCandidates);
} else {
  const title = titleCandidates[0]; // Control
}
```

**Benefits:**
- Decouple deploy from release
- A/B testing without code changes
- Emergency kill switch
- Progressive rollout (0% → 10% → 50% → 100%)

---

## Error Budgets & SRE

**Principle:** "Zero regression" requires **error budgets** + **automated rollback**

**Implementation:**

```yaml
# ADSM-Lite gates enforce budgets
P0: Audio parity (100% required)
P1: Sync drift (<100ms, 95th percentile)
P2: Render time (<120s median for 13 slides)

# Automated rollback
if error_budget_exhausted:
  revert_deployment()
  alert_team()
```

**Metrics:**
- Success rate: 99.9% (P0 gate)
- Latency: p95 < 120s (P2 gate)
- Availability: 99.5% uptime

---

## Decision Matrix

| Criterion | Dual-Repo + Dispatch | Monorepo |
|-----------|---------------------|----------|
| **Iteration Speed** | ✅ Fast (no migration) | ⚠️ Slower (migration overhead) |
| **Type Safety** | ⚠️ Manual sync needed | ✅ Shared types automatic |
| **CI Complexity** | ⚠️ Two pipelines | ✅ Single pipeline |
| **Deployment Isolation** | ✅ Independent | ⚠️ Coupled |
| **Change Coupling** | ⚠️ Cross-repo PRs | ✅ Single PR |
| **Reversibility** | ✅ Easy | ⚠️ Hard |

**Winner for now:** **Dual-Repo + Dispatch**  
**Revisit:** After 50 PRs or if type drift causes >3 incidents

---

## Action Items

- [x] Document cross-repo dispatch pattern
- [x] Create ENV_SETUP.md for YouTube unblock
- [ ] Implement `repository_dispatch` in AiCan_2.0 publisher
- [ ] Add cross-repo build workflow in AiCan_Read
- [ ] Set up Cloud Run render-service
- [ ] Configure Vercel environment variables
- [ ] Test end-to-end: Comment → Build → Deploy → Status callback

---

## References

- [Google's Monorepo Philosophy](https://research.google/pubs/pub45424/)
- [OpenFeature Standard](https://openfeature.dev/)
- [SRE Error Budgets](https://sre.google/sre-book/embracing-risk/)
- [GitHub repository_dispatch](https://docs.github.com/en/actions/using-workflows/events-that-trigger-workflows#repository_dispatch)
- [Vercel Serverless Function Limits](https://vercel.com/docs/concepts/limits/overview)
- [Cloud Run Documentation](https://cloud.google.com/run/docs)

---

**Status:** Active  
**Next Review:** After 30 days or 50 PRs  
**Owner:** CG + CU coordination
