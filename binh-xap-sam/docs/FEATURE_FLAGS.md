# BSX Feature Flags Configuration

**Purpose:** Safe feature toggles for BSX algorithms and endpoints using Vercel Flags SDK

**SOP Compliance:** v25.1 - AiDSM Framework (NNP, F2S2, H0M)

---

## Feature Flags

### Algorithm Flags

1. **`algo.golden_copy`** (default: `true`)
   - **Purpose:** Enable golden copy algorithm (production default)
   - **Rollout:** 100% (always on)
   - **Toggle:** Instant (no rebuild required)

2. **`algo.royalties_v2`** (default: `false`)
   - **Purpose:** Enable new royalties calculation v2
   - **Rollout:** 0% → canary → 50% → 100%
   - **Toggle:** Instant (no rebuild required)
   - **Fallback:** Revert to v1 if errors spike

3. **`algo.arrangement_optimizer_v2`** (default: `false`)
   - **Purpose:** Enable improved arrangement optimizer
   - **Rollout:** 0% → canary → 50% → 100%
   - **Toggle:** Instant (no rebuild required)

### API Flags

4. **`api.random_hand_v2`** (default: `false`)
   - **Purpose:** Enable new random hand generation endpoint
   - **Rollout:** 0% → canary → 50% → 100%
   - **Toggle:** Instant (no rebuild required)

5. **`api.analyze_v2`** (default: `false`)
   - **Purpose:** Enable new analyze endpoint with improved performance
   - **Rollout:** 0% → canary → 50% → 100%
   - **Toggle:** Instant (no rebuild required)

### UI Flags

6. **`ui.manual_entry_button`** (default: `false`)
   - **Purpose:** Show manual card entry button in UI
   - **Rollout:** 0% → canary → 50% → 100%
   - **Toggle:** Instant (no rebuild required)

7. **`ui.advanced_stats`** (default: `false`)
   - **Purpose:** Show advanced statistics panel
   - **Rollout:** 0% → canary → 50% → 100%
   - **Toggle:** Instant (no rebuild required)

---

## Implementation

### 1. Install Vercel Flags SDK

```bash
npm install @vercel/flags
```

### 2. Create Flags Configuration

**File:** `blackjack-multiplayer-ais/binh-xap-sam/lib/flags.ts`

```typescript
import { flag } from '@vercel/flags/react';

export const flags = {
  algoGoldenCopy: flag({
    key: 'algo.golden_copy',
    default: true,
  }),
  algoRoyaltiesV2: flag({
    key: 'algo.royalties_v2',
    default: false,
  }),
  algoArrangementOptimizerV2: flag({
    key: 'algo.arrangement_optimizer_v2',
    default: false,
  }),
  apiRandomHandV2: flag({
    key: 'api.random_hand_v2',
    default: false,
  }),
  apiAnalyzeV2: flag({
    key: 'api.analyze_v2',
    default: false,
  }),
  uiManualEntryButton: flag({
    key: 'ui.manual_entry_button',
    default: false,
  }),
  uiAdvancedStats: flag({
    key: 'ui.advanced_stats',
    default: false,
  }),
};
```

### 3. Use Flags in Code

**Example:** Algorithm selection

```typescript
import { flags } from '@/lib/flags';

function calculateRoyalties(arrangement: Arrangement) {
  if (flags.algoRoyaltiesV2.value) {
    return calculateRoyaltiesV2(arrangement);
  }
  return calculateRoyaltiesV1(arrangement);
}
```

**Example:** API endpoint selection

```typescript
app.get('/api/v1/random-hand', async (req, res) => {
  if (flags.apiRandomHandV2.value) {
    return generateRandomHandV2(req, res);
  }
  return generateRandomHandV1(req, res);
});
```

**Example:** UI feature toggle

```typescript
function CardInput() {
  const showManualEntry = flags.uiManualEntryButton.value;
  
  return (
    <div>
      {showManualEntry && <ManualEntryButton />}
      {/* ... */}
    </div>
  );
}
```

---

## Rollout Strategy

### Phase 1: Canary (5%)
- Enable flag for 5% of requests
- Monitor error rates and latency
- If errors spike, revert immediately

### Phase 2: Gradual Rollout (50%)
- Increase to 50% if canary successful
- Continue monitoring
- Collect metrics (P95 latency, error rate)

### Phase 3: Full Rollout (100%)
- Enable for all requests
- Monitor for 24 hours
- If stable, make flag default `true`

### Rollback Procedure
1. Set flag to `false` in Vercel Dashboard
2. Changes take effect immediately (no rebuild)
3. Post rollback status to Team Bus #525

---

## Monitoring

**Metrics to Track:**
- Error rate (target: <1%)
- P95 latency (target: <360ms per SOP v25.1)
- User engagement (for UI flags)
- Revenue impact (for algorithm flags)

**Alerting:**
- P0 alert if error rate >5%
- P1 alert if P95 latency >500ms
- Post alerts to Team Bus #525

---

## Team Bus Integration

**Post flag changes to Team Bus #525:**

```typescript
async function toggleFlag(flagKey: string, enabled: boolean) {
  // Update flag in Vercel
  await updateVercelFlag(flagKey, enabled);
  
  // Post to Team Bus
  await postToTeamBus({
    type: 'STATUS',
    body: `Feature flag ${flagKey} ${enabled ? 'enabled' : 'disabled'}`,
    payload: {
      action: 'feature_flag_toggled',
      flag_key: flagKey,
      enabled: enabled,
    },
  });
}
```

---

## Configuration in Vercel Dashboard

1. Go to: **Project Settings** → **Feature Flags**
2. Create flags with keys matching configuration above
3. Set default values
4. Configure rollout percentages
5. Enable/disable flags as needed

---

**SOP Compliance:** v25.1  
**Framework:** AiDSM (NNP, F2S2, H0M)  
**Coordination:** Team Bus #525

