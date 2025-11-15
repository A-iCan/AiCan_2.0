# [A]iCan Dev Scientific Method

**Version**: 0.1
**Last Updated**: 2025-11-15
**Owner**: Platform Team

## Mission

Maximize feature development velocity (AI-speed iteration) with **zero regression** in production through systematic hypothesis testing, evaluation, and promotion.

**Core Principle**: Every change is a hypothesis. No change reaches baseline without clean evaluation.

---

## 0. Core Principles

### 1. Everything is a Hypothesis

No "just a small change". Every non-trivial modification to agent behavior, prompts, or infrastructure follows the H → E → X → V → S → P → R workflow.

### 2. Config Over Chat Logs

Experiments live in **versioned, machine-readable configuration files** (`experiments/registry/`), not in conversation transcripts or status documents.

### 3. Metrics First

No experiment is valid without:
- A **baseline definition** (current behavior snapshot)
- **Target metric(s)** (primary + secondary)
- **Rejection conditions** (guardrails, hard limits)
- **Evaluation method** (offline, online, or both)

### 4. No Direct Writes to Baseline

The baseline code path is immutable. Changes happen only via promotion of evaluated experiments. Every "promoted" experiment has documented evaluation results proving it meets acceptance criteria.

### 5. Precondition Checks Before Action

Any automation (agent script, CI step) must verify:
- ✅ Target branch/repo exists
- ✅ Paths are correct
- ✅ Permissions are valid
- ✅ Environment is as expected

If any check fails → **STOP and diagnose**, do not invent workarounds.

---

## 1. State Machine: H → E → X → V → S → P → R

Every experiment progresses through these states:

```
H (Hypothesis)
    ↓
E (Experiment Spec)
    ↓
X (Execution)
    ↓
V (Evaluation)
    ↓
S (Selection)
    ↓
P (Promotion) ← Only path to baseline
    ↓
R (Retrospective)
```

### H: Hypothesis

**What**: Someone proposes a change.

**Example**:
> "Add AI Code Review agent that provides critical analysis of PRs, expected to reduce review time by 20% and improve quality score by 15%"

**Artifacts**:
- Hypothesis ID (auto-assigned or manual): `H58`, `H59`, etc.
- Owner name
- Business metric (why this matters)
- Success criteria (rough)

### E: Experiment Spec

**What**: Hypothesis is formalized into a machine-readable YAML spec.

**Location**: `experiments/registry/h58-ai-code-review.yaml`

**Template**:
```yaml
id: H58-ai-code-review
title: "AI Code Review Agent"
owner: "platform"
hypothesis: "AI-assisted code review reduces review time by 20% while maintaining quality"

baseline:
  agent: "default-reviewer"
  version: "v1.2.3"

variants:
  - name: "claude-opus-strict"
    agent: "aiCodeReview"
    model: "anthropic/claude-opus"
    prompt_file: "prompts/ai_code_review_v1.txt"
    config:
      max_tokens: 1000
      temperature: 0.2

  - name: "claude-sonnet-balanced"
    agent: "aiCodeReview"
    model: "anthropic/claude-sonnet"
    prompt_file: "prompts/ai_code_review_v2.txt"
    config:
      max_tokens: 1500
      temperature: 0.5

traffic:
  strategy: "epsilon_greedy"  # or "round_robin", "user_segment"
  epsilon: 0.1  # 10% traffic to variants
  min_samples: 500  # require minimum data before evaluation

metrics:
  primary: "developer_accept_rate"
  secondary:
    - "latency_ms_p95"
    - "cost_per_review_usd"
    - "code_quality_delta"

guardrails:
  hard_limits:
    latency_ms_p95: 2000
    error_rate_percent: 2.0
    cost_per_1k_reviews_usd: 15.0

evaluation:
  offline:
    enabled: true
    dataset: "gs://aican-ml/golden_prs_2025.parquet"
    sample_size: 100

  online:
    enabled: true
    duration_hours: 24
    canary_traffic_percent: 5

promotion_rules:
  require:
    - "no_guardrail_violations"
    - "primary_metric_improved"
    - "statistical_significance_p_lt_005"
    - "secondary_metrics_stable"
```

**Status**: `proposed` (not yet running)

### X: Execution

**What**: Experiment is deployed and traffic is routed according to spec.

**Flow**:
1. Infrastructure provisions experiment variant (new agent instance, config loaded)
2. Traffic allocation logic sends X% to variant, (100-X)% to baseline
3. All requests logged with experiment ID, variant, metrics
4. Monitoring alerts if any guardrail violated

**SOP**:
- No experiment can bypass traffic allocation logic
- Every request includes metadata: `{experimentId, variant, timestamp, metrics}`
- Logs go to Cloud Logging + optionally BigQuery for offline analysis

**Status**: `running`

### V: Evaluation

**What**: Metrics are aggregated and analyzed (offline or online or both).

**Process**:
1. Collect baseline metrics (from historical data or parallel baseline)
2. Collect variant metrics (from current execution)
3. Compute per-metric statistics (mean, std, confidence interval)
4. Check guardrails (hard fail if any violated)
5. Run statistical test (t-test, bootstrap, or simple threshold check)
6. Document result

**Output**: `evaluation_result` block in experiment spec:
```yaml
evaluation_result:
  evaluated_at: "2025-11-16T04:00:00Z"
  baseline_metrics:
    primary: 0.42
    secondary:
      latency_ms_p95: 850
      cost_per_review_usd: 3.20
  variant_metrics:
    claude_opus_strict:
      primary: 0.52
      secondary:
        latency_ms_p95: 920
        cost_per_review_usd: 4.10
  statistical_tests:
    primary_metric:
      p_value: 0.008
      confidence_interval: [0.48, 0.56]
  guardrails_ok: true
  winner: "claude-opus-strict"
  recommendation: "PROMOTE"
```

**Status**: `evaluated`

### S: Selection

**What**: Decision made: promote, keep running, or prune.

**Rules**:
- If `guardrails_ok=false` → auto-prune, no further discussion
- If `p_value < 0.05` AND `primary_metric_improved` → **PROMOTE**
- If `p_value >= 0.05` → keep running longer OR prune (decision by owner)
- If secondary metrics degraded beyond tolerance → consider pruning despite primary improvement

**Status**: `selected` (ready for promotion) OR `pruned` (archived) OR `running_extended` (need more data)

### P: Promotion

**What**: Winning variant replaces baseline. Change merged to production.

**Gate Checks**:
1. ✅ Experiment has `status: selected`
2. ✅ `evaluation_result` exists and meets acceptance criteria
3. ✅ CI passes regression tests (using golden datasets)
4. ✅ Code review approved (human oversight)
5. ✅ No conflicting experiments running

**Process**:
1. Create PR titled: `chore(experiments): promote H58-ai-code-review to baseline`
2. Include experiment YAML in PR
3. CI runs: validate spec, re-run evaluator on recorded metrics, confirm decision
4. After approval: merge to `main`
5. Deployment updates baseline agent code/config

**Status**: `promoted`

### R: Retrospective

**What**: Capture learnings for next iteration.

**Artifacts**:
- Why did this variant win? What made it effective?
- What secondary metrics changed? Why?
- What would you try next?
- Documented in: `experiments/retrospectives/h58-retrospective.md`

**Status**: `completed`

---

## 2. Implementation Components

### Directory Structure

```
experiments/
├── registry/               # Machine-readable experiment configs
│   ├── h58-ai-code-review.yaml
│   ├── h59-prompt-optimization.yaml
│   └── ...
├── runners/               # Code that executes experiments
│   ├── experiment-runner.ts
│   ├── traffic-allocator.ts
│   └── metrics-recorder.ts
├── evaluators/            # Baseline vs variant analysis
│   ├── evaluator.ts
│   ├── statistical-tests.ts
│   └── golden-datasets/
├── guards/                # SLO enforcement
│   ├── guardrails.ts
│   └── online-monitor.ts
├── retrospectives/        # Post-mortems & learnings
│   ├── h58-retrospective.md
│   └── ...
└── fixtures/              # Test data
    └── golden_prs.parquet
```

### Core Files

#### `src/core/Agent.ts` – Agent Interface

Every agent implementation must conform to this interface:

```typescript
export interface EvaluationContext {
  requestId: string;
  experimentId?: string;
  variantName?: string;
  inputs: Record<string, unknown>;
  metadata: Record<string, unknown>;
}

export interface AgentResult {
  output: string;
  tokensIn: number;
  tokensOut: number;
  latencyMs: number;
  error?: string;
}

export interface Agent {
  name: string;
  run(ctx: EvaluationContext): Promise<AgentResult>;
}
```

#### `src/experiments/runner.ts` – Experiment Execution

```typescript
import { loadExperimentConfig } from "./config-loader";
import { allocateVariant } from "./traffic-allocator";
import { recordMetrics } from "./metrics-recorder";
import { checkGuardrails } from "./guardrails";
import { Agent } from "../core/Agent";

export async function runExperiment(
  experimentId: string,
  ctx: EvaluationContext
): Promise<AgentResult> {
  // 1. Load experiment config
  const exp = loadExperimentConfig(experimentId);

  if (!["running", "proposed"].includes(exp.status)) {
    throw new Error(
      `Experiment ${experimentId} not runnable in status=${exp.status}`
    );
  }

  // 2. Decide which variant (or baseline)
  const variantName = allocateVariant(exp, ctx);
  ctx.experimentId = experimentId;
  ctx.variantName = variantName;

  // 3. Resolve agent implementation
  const agent: Agent = resolveAgent(exp, variantName);

  // 4. Execute with timing
  const startMs = Date.now();
  let result: AgentResult;

  try {
    result = await agent.run(ctx);
    result.latencyMs = Date.now() - startMs;
  } catch (err: any) {
    result = {
      output: "",
      tokensIn: 0,
      tokensOut: 0,
      latencyMs: Date.now() - startMs,
      error: err?.message ?? "unknown_error",
    };
  }

  // 5. Check guardrails (fail-fast)
  const guardrailOk = checkGuardrails(exp, result);
  if (!guardrailOk) {
    // Log violation; optionally auto-prune experiment
    console.error(
      `GUARDRAIL VIOLATION: ${experimentId}/${variantName}`,
      result
    );
  }

  // 6. Record for evaluation
  await recordMetrics(experimentId, variantName, ctx, result);

  return result;
}
```

#### `src/experiments/evaluator.ts` – Statistical Analysis

```typescript
export async function evaluate(experimentId: string): Promise<EvaluationResult> {
  const exp = loadExperimentConfig(experimentId);

  // Fetch baseline & variant metrics from BigQuery / logs
  const baselineMetrics = await fetchMetrics(exp.baseline.agent, null);
  const variantMetrics: Record<string, MetricSummary> = {};

  for (const variant of exp.variants) {
    variantMetrics[variant.name] = await fetchMetrics(
      exp.id,
      variant.name
    );
  }

  // Statistical test for primary metric
  const primaryTest = ttest(
    baselineMetrics.primary,
    variantMetrics[exp.variants[0].name].primary
  );

  // Determine winner
  const winner = variantMetrics[0]; // simplified
  const recommendation =
    primaryTest.pValue < 0.05 && meetsGuardrails(winner, exp)
      ? "PROMOTE"
      : "KEEP_RUNNING";

  return {
    evaluatedAt: new Date().toISOString(),
    baselineMetrics,
    variantMetrics,
    statisticalTests: { primaryMetric: primaryTest },
    guardrailsOk: meetsGuardrails(winner, exp),
    winner: exp.variants[0].name,
    recommendation,
  };
}
```

---

## 3. Guardrails: Zero Regression

### Technical Guardrails

#### 3.1. Baseline Snapshots

Every baseline has an immutable snapshot:
- Code commit SHA
- Prompt files (versioned)
- Config values
- Recorded metrics (for comparison)

Stored in: `experiments/baselines/v1-snapshot.json`

#### 3.2. Promotion Gates in CI

```bash
# In cloudbuild.yaml or .github/workflows/promote.yaml
validate-experiment-promotion:
  - name: "Validate Experiment Config"
    script: |
      # 1. Schema validation
      python3 validate_experiment_schema.py experiments/registry/*.yaml

      # 2. Require evaluation result
      grep -q "evaluation_result:" experiments/registry/h*.yaml || exit 1

      # 3. Re-run evaluator on recorded metrics
      python3 run_evaluator.py --recorded-only --confirm-decision
  - name: "Run Regression Tests"
    script: |
      # Test on golden datasets
      npm run test:regression -- --golden-dataset experiments/fixtures/golden_prs.parquet
```

#### 3.3. Runtime Guardrails

Cloud Run + Cloud Monitoring:
- Metrics published to Cloud Logging with experiment ID
- Cloud Monitoring alert: if error_rate or latency exceed thresholds
- Auto-rollback: if alert triggered, pin Cloud Run service to previous revision

#### 3.4. Precondition Checks (Prevents CC Agent Failures)

Before any automation action:

```typescript
export async function checkPreconditions(action: {
  branch?: string;
  repo?: string;
  path?: string;
}): Promise<PreconditionResult> {
  const errors: string[] = [];

  if (action.branch) {
    const branchExists = await gitBranchExists(action.branch);
    if (!branchExists) {
      errors.push(`Branch does not exist: ${action.branch}`);
    }
  }

  if (action.repo) {
    const repoExists = await ghRepoExists(action.repo);
    if (!repoExists) {
      errors.push(`Repository does not exist: ${action.repo}`);
    }
  }

  if (action.path) {
    const pathExists = await filePathExists(action.path);
    if (!pathExists) {
      errors.push(`Path does not exist: ${action.path}`);
    }
  }

  return {
    ok: errors.length === 0,
    errors,
  };
}
```

Every agent must call `checkPreconditions()` before acting. If any check fails → stop, log diagnostic, request human intervention.

### Organizational Guardrails

Every experiment requires:
1. **Owner name** – who is responsible?
2. **Business metric** – why does this matter?
3. **Acceptance criteria** – what does success look like?
4. **Kill-switch condition** – when should we stop?

If these are missing → experiment rejected at E stage.

---

## 4. Failure Modes & Prevention

### Failure Mode 1: Hallucinated Branches (e.g., CC1–4)

**Problem**: Agent issues `git push` to a non-existent branch.

**Prevention**:
- ✅ Precondition check before any git action
- ✅ Explicit error if branch not found (not silent retry)
- ✅ Agent must stop and request human intervention

### Failure Mode 2: Endless Experiments with No Promotion

**Problem**: Experiments run forever, baseline never improves.

**Prevention**:
- ✅ Max active experiments: `max_concurrent_running: 5`
- ✅ Experiment auto-expires: `max_running_hours: 72`
- ✅ Owner notified at 24h and 48h marks to make S decision
- ✅ Expired experiments auto-pruned (with notification)

### Failure Mode 3: Silent Regressions in Non-Primary Metrics

**Problem**: Primary metric improves, but latency or cost explodes.

**Prevention**:
- ✅ Secondary metrics checked in guardrails
- ✅ Any guardrail violation → auto-prune
- ✅ Promotion requires: primary improved AND all guardrails met

### Failure Mode 4: Overfitting to Offline Golden Set

**Problem**: Variant wins offline but fails in production.

**Prevention**:
- ✅ Two-stage evaluation: offline + 24h online canary
- ✅ Online traffic limited to 5% initially
- ✅ Full rollout only after online evaluation passes

### Failure Mode 5: Agent Scope Creep

**Problem**: A "CD agent" starts editing architecture it doesn't own.

**Prevention**:
- ✅ Each agent has a scope: which files/configs it can modify
- ✅ CI enforces scope: blocks PRs that touch files outside scope
- ✅ Documented in: `agents/AGENT_CAPABILITIES.yaml`

---

## 5. Getting Started: First Experiment

### Step 1: Create Experiment Spec

```bash
mkdir -p experiments/registry experiments/evaluators
cat > experiments/registry/h58-ai-code-review.yaml << 'EOF'
id: H58-ai-code-review
title: "AI Code Review Agent"
owner: "platform"
status: "proposed"

baseline:
  agent: "default-reviewer"
  version: "v1.0.0"

variants:
  - name: "claude-opus"
    agent: "aiCodeReview"
    model: "anthropic/claude-opus"

traffic:
  strategy: "epsilon_greedy"
  epsilon: 0.05

metrics:
  primary: "developer_accept_rate"
  secondary:
    - "latency_ms_p95"

guardrails:
  hard_limits:
    latency_ms_p95: 2000

evaluation:
  offline:
    enabled: true
    dataset: "gs://aican-ml/golden_prs_100.parquet"
  online:
    enabled: true
    duration_hours: 24

promotion_rules:
  require:
    - "no_guardrail_violations"
    - "primary_metric_improved"
EOF
```

### Step 2: Implement Agent

```typescript
// src/experiments/agents/ai-code-review.ts
import { Agent, AgentResult, EvaluationContext } from "../../core/Agent";

export class AiCodeReviewAgent implements Agent {
  name = "aiCodeReview";

  async run(ctx: EvaluationContext): Promise<AgentResult> {
    // Implementation here
    return {
      output: "Code review analysis",
      tokensIn: 100,
      tokensOut: 200,
      latencyMs: 1500,
    };
  }
}
```

### Step 3: Wire into Runner

```typescript
// In your API handler, instead of direct agent call:
import { runExperiment } from "./experiments/runner";

app.post("/review", async (req, res) => {
  const result = await runExperiment("H58-ai-code-review", {
    requestId: req.id,
    inputs: req.body,
    metadata: { userId: req.user.id },
  });
  res.json(result);
});
```

### Step 4: Deploy & Run

```bash
# Change status to "running" in experiment spec
sed -i 's/status: "proposed"/status: "running"/' experiments/registry/h58-ai-code-review.yaml

# Commit
git add experiments/registry/h58-ai-code-review.yaml
git commit -m "chore(experiments): start H58 AI Code Review experiment"
git push origin feature/h58

# Create PR, merge to main
```

### Step 5: Evaluate (After 24h or min_samples reached)

```bash
# Evaluator job (Cloud Scheduler → Cloud Function or Cloud Run job)
npm run evaluate -- h58-ai-code-review --output experiments/registry/h58-ai-code-review.yaml
```

### Step 6: Promote (If Winner)

```bash
# Update status in YAML to "selected"
# Create PR with title: "chore(experiments): promote H58 to baseline"
# CI validates & re-runs evaluator
# Merge → deployment updates baseline
```

---

## 6. SOP Compliance Checklist

Before ANY agent or automation acts:

- [ ] **Anti-Hallucination**: Precondition checks pass (branch/repo/path exist)
- [ ] **Evidence-Based**: All claims backed by metrics (not assumptions)
- [ ] **Config Over Chat**: Experiment details in versioned YAML, not transcripts
- [ ] **Guardrails First**: No guardrail violations allowed
- [ ] **Human Approval**: Promotion requires human review + CI gates
- [ ] **Scope Enforcement**: Agent only touches assigned files/configs
- [ ] **Metrics Recorded**: Every variant has timestamped metrics
- [ ] **Failures Documented**: If experiment fails, reason is clear (not hidden)

---

## 7. References

- **Experiment Registry**: `experiments/registry/`
- **Agent Implementations**: `src/experiments/agents/`
- **Evaluator Code**: `src/experiments/evaluators/`
- **Guardrails**: `src/experiments/guards/`
- **Agent Capabilities**: `agents/AGENT_CAPABILITIES.yaml` (TBD)
- **SOP v25.2**: `/Users/nguythe/.claude/CLAUDE.md`

---

**Last Review**: 2025-11-15
**Next Review**: 2025-12-15
