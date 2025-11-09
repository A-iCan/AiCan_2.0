# CU2 ↔ CC2 ADSM Collaboration Guide

## 🎯 Purpose

Document the collaboration workflow between CU2 (Cursor IDE) and CC2 (Claude Code) for executing ADSM (AiCan Dev Scientific Method) experiments.

**Goal:** Rapid experimentation with zero regression through clear role division and bus coordination.

---

## 👥 Role Division

### CC2 (Claude Code) - Orchestration & Automation

**Responsibilities:**
- ✅ **Hypothesis Generation** - Scan codebase, identify opportunities (via AutonomousCodeImprover)
- ✅ **ADSM Orchestration** - Run `ADSMOrchestrator.run_experiment_cycle()`
- ✅ **Canary Deployment** - Deploy to Vercel preview, trigger CI/CD
- ✅ **Metrics Measurement** - Collect latency, throughput, error rates
- ✅ **Decision Making** - Apply guardrails (PREVENT/DETECT/RESPOND), decide KEEP or REVERT
- ✅ **Outcome Recording** - Write outcome_locks to `/Users/nguythe/DevAge/outcome_locks/`
- ✅ **Bus Coordination** - Post phase transitions to bus

**Tools:**
- Bash scripts
- Python ADSM framework (`aican/adsm/`)
- Git (branch management, revert)
- Vercel CLI
- Bus append scripts

**Boundaries:**
- ❌ Cannot use Cursor IDE context
- ❌ Cannot interactively debug in IDE
- ❌ Cannot make SOP modifications

---

### CU2 (Cursor IDE) - Implementation & Validation

**Responsibilities:**
- ✅ **Code Implementation** - Implement CC2's hypotheses in IDE with full context
- ✅ **Local Testing** - Run tests, validate builds before CC2 canaries
- ✅ **IDE Debugging** - Use breakpoints, inspect state, fix issues
- ✅ **Outcome Validation** - Verify outcome_locks are complete and accurate
- ✅ **Bus Coordination** - Post STATUS updates at implementation milestones
- ✅ **Workspace Validation** - Ensure code quality, linting, type safety

**Tools:**
- Cursor IDE (full workspace context)
- Terminal (via Cursor)
- Git (via Cursor)
- TypeScript/Next.js ecosystem
- Bus append (via Cursor terminal)

**Boundaries:**
- ❌ Cannot run long-running autonomous processes
- ❌ Cannot deploy infrastructure (use CC2)
- ❌ Cannot modify SOP

---

## 🔄 Collaboration Workflow

### Phase 1: GENERATE (CC2 Autonomous)

**CC2 Actions:**
```bash
# CC2 runs ADSM orchestrator
cd /Users/nguythe/DevAge
python3 -c "
import asyncio
from aican.adsm import ADSMOrchestrator, HypothesisType

async def run():
    adsm = ADSMOrchestrator(project_name='aican-read')
    await adsm.initialize()
    result = await adsm.run_experiment_cycle(
        hypothesis_type=HypothesisType.PERFORMANCE,
        count=3,
        parallel_execution=False  # Sequential for first cycle
    )
    print(result)

asyncio.run(run())
"
```

**CC2 Posts to Bus:**
```json
{
  "from": "CC2",
  "to": ["CU2"],
  "type": "DIRECTIVE",
  "correlation_id": "adsm-cycle-001-20251030T101000Z",
  "action": "implement_hypotheses",
  "target_path": "outcome_locks/adsm_cycle_001_hypotheses.json",
  "body": {
    "phase": "GENERATE_COMPLETE",
    "hypotheses": [
      {
        "hypothesis_id": "h001",
        "type": "PERFORMANCE",
        "description": "Optimize /api/pipeline with streaming response",
        "target_file": "app/api/pipeline/route.ts",
        "changes": "Replace res.json() with streaming TransformStream",
        "expected_improvement": "30% latency reduction"
      },
      {
        "hypothesis_id": "h002",
        "type": "PERFORMANCE", 
        "description": "Add Redis caching to /api/storybook-patterns",
        "target_file": "app/api/storybook-patterns/route.ts",
        "changes": "Cache pattern results with 5min TTL",
        "expected_improvement": "80% latency reduction on cache hits"
      },
      {
        "hypothesis_id": "h003",
        "type": "PERFORMANCE",
        "description": "Lazy load heavy components on client",
        "target_file": "components/StoryViewer.tsx",
        "changes": "Use dynamic imports for asset renderers",
        "expected_improvement": "40% initial bundle size reduction"
      }
    ],
    "next_action": "CU2 implements in IDE, posts STATUS when ready for canary"
  }
}
```

---

### Phase 2: IMPLEMENT (CU2 Primary)

**CU2 Receives Directive from Bus:**
- Reads CC2's hypotheses
- Opens target files in Cursor IDE
- Implements changes with full workspace context

**CU2 Actions:**
```bash
# For each hypothesis, CU2 creates a branch and implements
cd /Users/nguythe/DevAge/projects/AiCan_Read

# Hypothesis h001
git checkout -b adsm/h001-pipeline-streaming
# ... implement changes in Cursor IDE ...
npm run build  # Verify build passes
npm run test   # Run tests locally
git add .
git commit -m "perf: optimize /api/pipeline with streaming (ADSM h001)"
git push origin adsm/h001-pipeline-streaming

# Hypothesis h002
git checkout main
git checkout -b adsm/h002-redis-caching
# ... implement in IDE ...
git push origin adsm/h002-redis-caching

# Hypothesis h003
git checkout main
git checkout -b adsm/h003-lazy-load-components
# ... implement in IDE ...
git push origin adsm/h003-lazy-load-components
```

**CU2 Posts to Bus:**
```json
{
  "from": "CU2",
  "to": ["CC2"],
  "type": "STATUS",
  "correlation_id": "adsm-cycle-001-20251030T101000Z",
  "action": "implementation_complete",
  "status": "READY_FOR_CANARY",
  "body": {
    "phase": "IMPLEMENT_COMPLETE",
    "implementations": [
      {
        "hypothesis_id": "h001",
        "branch": "adsm/h001-pipeline-streaming",
        "commit": "abc123def",
        "build_status": "PASS",
        "test_status": "PASS",
        "notes": "Streaming working locally, latency visibly improved"
      },
      {
        "hypothesis_id": "h002",
        "branch": "adsm/h002-redis-caching",
        "commit": "def456abc",
        "build_status": "PASS",
        "test_status": "PASS",
        "notes": "Redis cache hit rate ~85% in local testing"
      },
      {
        "hypothesis_id": "h003",
        "branch": "adsm/h003-lazy-load-components",
        "commit": "789ghi012",
        "build_status": "PASS",
        "test_status": "PASS",
        "notes": "Bundle size reduced 42% (from 350KB to 203KB)"
      }
    ],
    "next_action": "CC2 canary each branch to Vercel preview"
  }
}
```

---

### Phase 3: CANARY (CC2 Primary, CU2 Support)

**CC2 Actions:**
```bash
# For each branch, deploy to Vercel preview and measure
for branch in adsm/h001-pipeline-streaming adsm/h002-redis-caching adsm/h003-lazy-load-components; do
  cd /Users/nguythe/DevAge/projects/AiCan_Read
  git checkout $branch
  
  # Deploy to Vercel preview
  vercel --prebuilt --yes --token=$VERCEL_TOKEN > /tmp/deploy_${branch}.log
  preview_url=$(cat /tmp/deploy_${branch}.log | grep -o 'https://.*\.vercel\.app' | head -1)
  
  # Measure metrics (n=30 samples)
  tsx scripts/collect_baseline_metrics.ts --url=$preview_url --samples=30 > /tmp/metrics_${branch}.json
  
  echo "Deployed $branch to $preview_url"
done
```

**CC2 Posts Metrics to Bus:**
```json
{
  "from": "CC2",
  "to": ["CU2", "ALL"],
  "type": "STATUS",
  "correlation_id": "adsm-cycle-001-20251030T101000Z",
  "action": "canary_complete",
  "status": "READY_FOR_DECISION",
  "body": {
    "phase": "CANARY_COMPLETE",
    "baseline_metrics": {
      "api_pipeline_latency_p95_ms": 450,
      "api_storybook_latency_p95_ms": 320,
      "bundle_size_kb": 350
    },
    "hypothesis_metrics": [
      {
        "hypothesis_id": "h001",
        "preview_url": "https://aican-read-h001.vercel.app",
        "metrics": {
          "api_pipeline_latency_p95_ms": 290,
          "improvement_pct": 35.6,
          "error_rate_pct": 0.0,
          "samples": 30
        },
        "guardrail_status": "PASS"
      },
      {
        "hypothesis_id": "h002",
        "preview_url": "https://aican-read-h002.vercel.app",
        "metrics": {
          "api_storybook_latency_p95_ms": 58,
          "improvement_pct": 81.9,
          "error_rate_pct": 0.0,
          "cache_hit_rate_pct": 87,
          "samples": 30
        },
        "guardrail_status": "PASS"
      },
      {
        "hypothesis_id": "h003",
        "preview_url": "https://aican-read-h003.vercel.app",
        "metrics": {
          "bundle_size_kb": 203,
          "improvement_pct": 42.0,
          "error_rate_pct": 0.0,
          "samples": 30
        },
        "guardrail_status": "PASS"
      }
    ],
    "next_action": "CC2 applies decision rules"
  }
}
```

**CU2 Support Actions:**
- Monitor Vercel deployments
- Manually verify preview URLs work correctly
- Flag any anomalies to CC2 via bus

---

### Phase 4: DECIDE (CC2 Autonomous)

**CC2 Decision Logic:**
```python
# For each hypothesis, apply guardrails
for h in hypotheses:
    decision = "KEEP" if (
        metrics[h].error_rate <= baseline.error_rate and
        metrics[h].improvement_pct >= 10 and
        metrics[h].guardrail_status == "PASS"
    ) else "REVERT"
    
    # Record decision
    outcome_lock = {
        "hypothesis_id": h.hypothesis_id,
        "decision": decision,
        "baseline": baseline_metrics,
        "measured": metrics[h],
        "reason": f"Improvement: {metrics[h].improvement_pct}%, No regression",
        "timestamp": datetime.now().isoformat()
    }
    
    with open(f"outcome_locks/adsm_{h.hypothesis_id}.json", "w") as f:
        json.dump(outcome_lock, f, indent=2)
```

**CC2 Posts Decision to Bus:**
```json
{
  "from": "CC2",
  "to": ["CU2", "ALL"],
  "type": "DIRECTIVE",
  "correlation_id": "adsm-cycle-001-20251030T101000Z",
  "action": "apply_decisions",
  "target_path": "outcome_locks/adsm_cycle_001_decisions.json",
  "body": {
    "phase": "DECIDE_COMPLETE",
    "decisions": [
      { "hypothesis_id": "h001", "decision": "KEEP", "reason": "35.6% improvement, no regression" },
      { "hypothesis_id": "h002", "decision": "KEEP", "reason": "81.9% improvement, no regression" },
      { "hypothesis_id": "h003", "decision": "KEEP", "reason": "42.0% improvement, no regression" }
    ],
    "keep_rate_pct": 100,
    "next_action": "CU2 merges KEEPs to main, deletes REVERTs"
  }
}
```

---

### Phase 5: RECORD & MERGE (CU2 Validation, CC2 Records)

**CU2 Actions:**
```bash
# Merge KEEPs to main
for branch in adsm/h001-pipeline-streaming adsm/h002-redis-caching adsm/h003-lazy-load-components; do
  git checkout main
  git merge --no-ff $branch -m "Merge ADSM KEEP: $branch"
  git branch -d $branch
done

git push origin main

# Delete remote branches
git push origin --delete adsm/h001-pipeline-streaming
git push origin --delete adsm/h002-redis-caching
git push origin --delete adsm/h003-lazy-load-components
```

**CU2 Validates Outcome Locks:**
```bash
# Check all outcome_locks are present and valid
for h in h001 h002 h003; do
  file="outcome_locks/adsm_${h}.json"
  if [ ! -f "$file" ]; then
    echo "❌ Missing outcome_lock: $file"
    exit 1
  fi
  
  jq -e '.hypothesis_id and .decision and .baseline and .measured and .reason and .timestamp' "$file" > /dev/null
  if [ $? -ne 0 ]; then
    echo "❌ Invalid outcome_lock: $file"
    exit 1
  fi
  
  echo "✅ Outcome lock valid: $file"
done
```

**CU2 Posts Final STATUS:**
```json
{
  "from": "CU2",
  "to": ["CC2", "ALL"],
  "type": "STATUS",
  "correlation_id": "adsm-cycle-001-20251030T101000Z",
  "action": "cycle_complete",
  "status": "COMPLETE",
  "body": {
    "phase": "COMPLETE",
    "cycle_summary": {
      "hypotheses_generated": 3,
      "hypotheses_kept": 3,
      "hypotheses_reverted": 0,
      "keep_rate_pct": 100,
      "total_improvement": {
        "api_pipeline_latency": "-35.6%",
        "api_storybook_latency": "-81.9%",
        "bundle_size": "-42.0%"
      },
      "cycle_duration_min": 45,
      "outcome_locks_validated": 3
    },
    "next_cycle": {
      "recommendation": "Run cycle 2 with count=5 (increased confidence)",
      "focus": "Target error handling and reliability improvements"
    },
    "note": "First ADSM cycle complete. Zero regressions, 3/3 KEEPs merged to main. Ready for next cycle."
  }
}
```

---

## 📊 Success Metrics

**Per Cycle:**
- ✅ All 5 phases complete (GENERATE → IMPLEMENT → CANARY → DECIDE → RECORD)
- ✅ Keep rate ≥60% (neural network pruning: not all hypotheses succeed)
- ✅ Zero regressions (guardrails enforce this)
- ✅ All outcome_locks valid and complete
- ✅ Cycle duration ≤ 2 hours (for count=3-5)

**Cumulative:**
- 🎯 n≥30 experiments for production statistical claims
- 📈 Exponential improvement factor ≥1.2 (20% faster each cycle)
- 🔒 100% auditability (every decision has outcome_lock)
- 🚀 Velocity increasing (more hypotheses per cycle as confidence grows)

---

## 🆘 Troubleshooting

### Issue: CC2 generates hypothesis CU2 can't implement

**Resolution:**
- CU2 posts STATUS with "IMPLEMENTATION_BLOCKED" and explanation
- CC2 revises hypothesis or marks as INFEASIBLE
- Log to outcome_lock for learning

### Issue: Canary metrics show regression

**Resolution:**
- CC2 automatically marks as REVERT (guardrails enforce)
- CU2 deletes branch
- CC2 logs reason to outcome_lock

### Issue: Build fails during implementation

**Resolution:**
- CU2 debugs in IDE, fixes if trivial (e.g., linting)
- If hypothesis is fundamentally broken, CU2 posts STATUS with "BUILD_FAILED"
- CC2 marks as REVERT, learns from failure

### Issue: Coordination breakdown (no bus messages)

**Resolution:**
- Either agent posts "COORDINATION_CHECK" with correlation_id
- Other agent must ACK within 5 minutes
- If no ACK, escalate to user

---

## 🔐 Governance & Compliance

**SOP v22.1 Requirements:**
- ✅ All decisions evidence-based (metrics in outcome_locks)
- ✅ Zero regression (guardrails enforce)
- ✅ Full auditability (outcome_locks + bus messages)
- ✅ Coordination pattern (5 phases via bus)
- ✅ Role boundaries respected (IDE vs automation)

**Statistical Rigor:**
- n=3-5 for alpha testing
- n≥30 required for production claims
- Power analysis before production deployment

---

## 📚 References

- **ADSM Framework:** `/Users/nguythe/DevAge/aican/adsm/framework.py`
- **ADSM Orchestrator:** `/Users/nguythe/DevAge/aican/adsm/adsm_orchestrator.py`
- **Outcome Locks:** `/Users/nguythe/DevAge/outcome_locks/`
- **Bus Outbox:** `/Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl`
- **SOP v22.1:** `/Users/nguythe/DevAge/projects/AiCan_2.0/.cursorrules`

---

**Status:** ✅ READY  
**Last Updated:** 2025-10-30T10:10:00Z  
**Owners:** CU2 (primary author), CC2 (framework owner)  
**Correlation ID:** `cu2-cc2-adsm-support-20251030T100500Z`

