# ADSM Lite - Deployment Safety for Vercel

**Status:** Production-ready for Vercel deployments  
**Version:** 1.1.0 (Corrected Scope)  
**Date:** 2025-10-28

## ⚠️ IMPORTANT: Scope Correction

**Previous version (v1.0)** included Kubernetes infrastructure (Flagger, K8s canaries, Docker) which was **incorrect** for AiCan_Read.

**This version (v1.1)** is tailored for **Vercel serverless deployments** which is the actual deployment model for this repository.

## Overview

ADSM Lite implements automated deployment safety for Vercel with:
- **DRS (Diff Risk Scoring)** - Preflight risk assessment
- **KPI Gates** - P0/P1/P2 performance thresholds
- **Bandit Optimization** - Fast monetization via multi-armed bandit
- **Vercel Integration** - Preview and production deployments

## Architecture

```
PR/Push → DRS Preflight → Lint/Test → KPI Gates
                ↓                          ↓
         Risk Assessment              Pass/Fail
         (low/med/high)                    ↓
                ↓                    Vercel Deploy
         Auto or Hold              (Preview or Prod)
```

## Components

### 1. DRS (Diff Risk Scoring)
**Path:** `tools/drs/drs-score.mjs`

Analyzes git diffs and assigns risk levels:
- **Low** (0-2): Small changes, non-critical paths
- **Medium** (3-5): Moderate changes, some critical files
- **High** (6+): Large changes, critical paths, low coverage

**Usage:**
```bash
node tools/drs/drs-score.mjs
```

**Output:**
```json
{
  "score": 2,
  "level": "low",
  "reasons": ["large_file_count"],
  "files": [...]
}
```

### 2. KPI Gates
**Path:** `test-automation/verify-kpis.mjs`

Enforces performance thresholds:

**P0 (Critical):**
- Capture rate ≥ 95%
- Sync error rate ≤ 5%
- Render time p95 ≤ 30s

**P1 (Performance):**
- Cost per story ≤ $0.10
- CTR ≥ 3.0%
- RPM ≥ $5.00

**P2 (Quality):**
- Watch time avg ≥ 180s
- Thumbnail conversion ≥ 8.0%

**Usage:**
```bash
node test-automation/verify-kpis.mjs experiments/EXP_TRACK_B_CDP_CAPTURE_005.json
```

### 3. Monetization Bandit
**Path:** `tools/monetize/mb-bandit.mjs`

Epsilon-greedy multi-armed bandit for creative optimization:
- Explores 10% of time (random selection)
- Exploits 90% of time (best performer)
- Persists state to `outcome_locks/bandit.json`

**Usage:**
```javascript
import { pick, reward } from './tools/monetize/mb-bandit.mjs';

// Choose thumbnail
const thumb = pick(['thumbA', 'thumbB', 'thumbC']);

// After measuring CTR/watch-time
reward(thumb, ctrValue);
```

## Setup

### Prerequisites
- GitHub repository with Actions enabled
- Vercel project connected to repository
- Node.js 18+ for local testing

### 1. Vercel Setup
The repository already uses Vercel. No additional setup needed.

Vercel automatically:
- Builds on every push to `main`
- Creates preview deployments for PRs
- Handles serverless function deployment

### 2. GitHub Actions (Optional Enhancement)
To enable ADSM workflow:

Add to repository secrets (optional):
```
VERCEL_TOKEN    # Vercel API token for CLI deployments
```

The workflow (`.github/workflows/adsm-vercel.yml`) will:
1. Run DRS scoring on PRs and pushes
2. Execute lint and type checks
3. Validate KPI gates if experiments exist
4. Trigger Vercel deployments (when VERCEL_TOKEN is set)

## Workflow

### Low/Medium Risk Changes
1. Developer opens PR
2. DRS analyzes diff → low/medium risk
3. Tests + KPI gates run
4. Vercel creates preview deployment
5. On merge to main:
   - Vercel deploys to production
   - No manual intervention needed

### High Risk Changes
1. Developer opens PR
2. DRS analyzes diff → high risk
3. Tests + KPI gates run
4. **Manual review required** before merge
5. After approval:
   - Same Vercel deployment flow

## Experiments

Track experiments in `experiments/` directory using this schema:

```json
{
  "experiment_id": "EXP_TRACK_B_*",
  "hypothesis": "...",
  "variables": {...},
  "controls": {...},
  "kpis": {...},
  "gates": {"P0": "pass", "P1": "pass", "P2": "pass"},
  "decision": "promote|rollback|hold"
}
```

**Validation:**
```bash
node test-automation/verify-kpis.mjs experiments/YOUR_EXPERIMENT.json
```

## Integration with YouTube Uploader

### Connect Bandit to YouTube Uploader
```javascript
import { pick, reward } from './tools/monetize/mb-bandit.mjs';

async function uploadToYouTube(story) {
  // Generate thumbnails
  const thumbs = await generateThumbnails(story, 3);
  
  // Pick via bandit
  const chosen = pick(thumbs.map(t => t.id));
  const thumbnail = thumbs.find(t => t.id === chosen);
  
  // Upload with chosen thumbnail
  const videoId = await upload({ ...story, thumbnail });
  
  // Track performance (async, after 24h)
  setTimeout(async () => {
    const ctr = await getYouTubeCTR(videoId);
    reward(chosen, ctr);
  }, 86400000);
}
```

## Monitoring

### Check Vercel Deployments
```bash
# Using Vercel CLI
npx vercel ls

# Check latest deployment
npx vercel inspect
```

### View Build Logs
Visit: https://vercel.com/dashboard → Your Project → Deployments

## Troubleshooting

### DRS Score Too High
- Break changes into smaller PRs
- Avoid mixing critical and non-critical changes
- Improve test coverage

### KPI Gate Failures
Check specific threshold violations:
```bash
node test-automation/verify-kpis.mjs experiments/YOUR_EXP.json
```

Common issues:
- Capture rate below 95%
- Render time exceeding 30s
- CTR below 3%

### Vercel Deployment Failures
1. Check build logs in Vercel dashboard
2. Verify environment variables are set
3. Test build locally: `npm run build`

## What's Different from ADSM v1.0

### ❌ Removed (K8s-specific, not applicable):
- Kubernetes canary configs
- Flagger progressive delivery
- Docker CI/CD pipeline
- Container deployments
- Prometheus metrics
- OPA admission control

### ✅ Kept (Universal tools):
- DRS (Diff Risk Scoring)
- KPI Gates
- Monetization Bandit

### ✅ Adapted for Vercel:
- GitHub Actions workflow simplified
- Vercel deployment integration
- No container orchestration needed

## Honest Assessment

**What This Provides:**
- ✅ Risk assessment before merges
- ✅ Performance validation via KPI gates
- ✅ A/B testing for monetization
- ✅ Works with Vercel's existing deployment flow

**What This Doesn't Provide:**
- ❌ Progressive canary rollouts (Vercel is atomic)
- ❌ Automated rollback (Vercel requires manual revert)
- ❌ Traffic splitting (not available in Vercel free tier)

**Recommendation:**
Use DRS + KPI gates for quality assurance. For advanced deployment strategies, consider migrating to a platform that supports progressive delivery (e.g., Kubernetes, AWS App Runner).

## Next Steps

1. **Enable GitHub Actions**: Merge the ADSM Vercel workflow
2. **Add Vercel Token**: Optional, for programmatic deployments
3. **Create Experiments**: Define KPI thresholds for your use case
4. **Integrate Bandit**: Connect to YouTube uploader for optimization

## References

- [Vercel Deployments](https://vercel.com/docs/deployments/overview)
- [GitHub Actions](https://docs.github.com/en/actions)
- [Multi-Armed Bandits](https://en.wikipedia.org/wiki/Multi-armed_bandit)

---

**Coordination ID:** `cg-adsm-corrected-2025-10-28`  
**Status:** ✅ CORRECTED (v1.1 - Vercel-appropriate)
