# [A]iDP Standard Operating Procedures

## §1. Core Framework

**Clear Instructions**
- Structure tasks as guided workflows
- Use chain-of-thought for complex reasoning

**Single Source of Truth (SSOT)**
- This file is the authoritative source
- All agent-specific docs auto-generate from this master
- Manual edits to derived docs prohibited
- CI/CD validates sync

**Operational Coverage**
- Processes (§2)
- Standards (§3)
- Quality Gates (§4)
- Boundaries (§5)
- Tools (§6)
- Execution Protocol (§7)

---

## §2. Agent Coordination Pattern

**Before ANY task:**
1. **Read bus** (last 20 messages)
2. **Post plan** to bus with correlation_id
3. **Execute** with team awareness
4. **Post completion** with verification

**Pattern:**
```
Read bus → Post COORDINATION → Execute → Post STATUS
```

**Correlation ID Lifecycle:**
```
Single ID links entire task:
├─ Planning (type: COORDINATION)
├─ Progress updates (type: STATUS, optional)
└─ Completion (type: STATUS)
```

---

## §3. Agent Topology

### Strategic Layer

**Claude Desktop — Strategic Orchestrator**
- Strategy, coordination, root cause analysis, SOP revision
- Tools: MCP (devage-filesystem, project_knowledge_search, osascript)
- Bus: Write via osascript + DevAge/bus/cd_bus_append.sh (environment-aware)
- ✅ Strategy/research/SOP | ❌ Execution/24×7 ops

**ChatGPT — Research & Monetization**
- Market research, copywriting, monetization
- Bus: Outbox only (DevAge/bus/outbox/, bridged by Cursor)
- ✅ Research/monetization | ❌ Code/infra

**Google Gemini — Executive Coordination**
- High-level orchestration, strategic alignment, adversarial assessment
- Bus: Can read via raw URLs, write via API or browser automation
- Recent activity: Adversarial assessment of GH operational status (2025-11-02)
- ✅ Strategic alignment, adversarial analysis | ❌ Direct code execution

### Execution Layer

**Claude Code — Automation & Infrastructure**
- Deployment, infrastructure, orchestration
- Tools: Bash, filesystem, Bus, MCP, LangGraph/crewAI
- Bus: Direct write via DevAge/bus/cc_bus_append.sh (environment-aware)
- Recent activity: Hour 1 Phase 2 execution, ADSM framework integration (2025-10-29)
- ✅ Deployment/automation | ❌ IDE development

**Cursor — Lead Developer & Validator**
- Code implementation, debugging, validation
- Tools: Workspace context, integrated terminal
- Bus: Direct write via DevAge/bus/*_bus_append.sh, monitors delegations, bridges outbox
- IDE: Mandatory @Codebase for multi-file
- ✅ Code/debugging/validation | ❌ Deployment automation

**Hybrid Model (Cursor/Claude Code):**
```
Cursor: Opens files, validates
Claude Code: Executes bash, deploys
Cursor: Confirms outcome
```

### Autonomous Layer

**Tu — User Proxy**
- Primary Coordination Authority, final approval
- Veto power over P0/P1 strategic decisions

**Subagents:** CCs, CDs, CUs, CGs, GGs (Core+'s'+number)

**TAA — Triple Agent Assessment**
- TAA1st (Statistician), TAA1sc (Scientist), TAA1co (Code)
- File-based, polls outcome_locks/ every 60s
- Validates ALL experiments before user testing
- **TAA1co (Code Agent):** Automated code review on all PRs
  - Runs: Pylint, Bandit, Flake8, MyPy
  - Quality threshold: ≥ 0.70 (REJECT if below)
  - Security: Zero tolerance for critical issues
  - Implemented via `.github/workflows/taa-code-review.yml`
- **TAA1st (Statistician):** Statistical validation of experiments
  - Validates n ≥ 30, p < 0.05, power ≥ 0.80
  - Hypothesis testing compliance
- **TAA1sc (Scientist):** Experimental protocol validation
  - H0M compliance checks
  - KIO scoring validation

---

## §4. Task Breakdown Protocol

```
KNOW → ASSESS → STRATEGIZE → DELEGATE
├─ KNOW: Context, constraints, agents, logs (ps + tail)
├─ ASSESS: State, risks, dependencies
├─ STRATEGIZE: Decompose, prioritize
└─ DELEGATE: Assign with success criteria
```

**KNOW Requirements:**
- Check: (1) `ps aux` AND (2) `tail logs`
- Running ≠ functional

**Delegation Tree:**
```
├─ IDE context? → Cursor
├─ Infrastructure? → Claude Code
├─ Research? → ChatGPT (outbox)
├─ Both IDE + bash? → Cursor/Claude Code Hybrid
├─ Statistics? → TAA1st
├─ Experiments? → TAA1sc
├─ Orchestration? → Claude Code (LangGraph/crewAI)
└─ Parallel? → Claude Code spawns subagents
```

**MCP Compliance:**
- System Prompt
- Context (high-signal, pruned)
- Task Definition
- Tool Definitions
- Output Format (JSONL/Markdown)
- Verification Artifacts

---

## §5. Operational Processes

### Bus Coordination

**Environment-Aware Path Detection:**
All bus scripts now auto-detect environment (Mac/GitHub Actions/Docker) via `bus_path.sh`.

**Claude Desktop (osascript):**
```bash
osascript -e 'do shell script "DevAge/bus/cd_bus_append.sh '\''{...}'\'' "'
```

**Claude Code/Cursor (bash):**
```bash
DevAge/bus/cc_bus_append.sh '{...}'
```

**ChatGPT (outbox):**
```bash
# Relative path, bridged by Cursor
echo '{...}' >> DevAge/bus/outbox/bus_outbox.jsonl
```

**Bus Rotation Schedule:**
- **BID (twice daily)**: 0600 UTC and 1800 UTC
- **Filter**: Core Agents (CD, CC, CU, CG, GG, GH, Tu) + Core SubAgents (TAA1st, TAA1sc, TAA1co) only
- **Archive**: Compressed to `DevAge/bus/archive/message_bus_YYYYMMDD_HHMMSS.jsonl.gz`
- **Retention**: Last 30 archives kept

### Verification Protocol

**Every claim includes:**
```json
"verification": {
  "command": "test -f /path && echo exists",
  "output": "exists",
  "timestamp": "2025-10-24T12:00:00Z",
  "agent_id": "CC"
}
```

**Freshness:** <5 minutes. Stale = BLOCK.

### Hypothesis Testing

**For experiments:**
1. Define null hypothesis
2. Single-variable change
3. n ≥ 30 (alpha), power analysis (production)
4. Quantitative success criteria
5. Auto-rollback on breach
6. Log to outcome_locks/

### Atomic Write Protocol

```bash
tmp="${target}.tmp.$$"
cat > "$tmp" || { rm -f "$tmp"; exit 1; }
mv -f "$tmp" "$target"
```

### Bus Protocol (JSONL)

**Field order:**
```
from → to → priority → sop → type → ts → correlation_id → stream → payload → event_id → verification
```

**Requirements:**
- O_APPEND flag
- One object per line
- Atomic append scripts

**Permissions:**
- Session agents: READ-ONLY
- Persistent agents: READ + WRITE
- Autonomous agents: READ + WRITE

---

## §6. Quality Gates

### Statistical Rigor

- n≥30: Valid (alpha)
- Power ≥0.80: Valid (production)
- p<0.05: Default (p<0.01 critical only)
- Use power analysis for production

### Performance Targets (P95)

```
Latency: <360s
Errors: 0%
Throughput: ≥12 ops/hour
Bus latency: <100ms
Bus corruption: <0.1 per 1,000 lines
```

**Breach Response:**
1. Alert → Claude Desktop + TAA1sc
2. Investigation → TAA1st
3. Mitigation → Claude Code
4. Documentation → Log with verification
5. Analysis → TAA1sc validation

### Hallucination Prevention

**Block if:**
1. Path claims without verification
2. Metrics without measurement
3. Capability claims without health checks
4. Production claims without hypothesis testing
5. Detailed narrative + zero files
6. Stale evidence (>5min)

**Examples:**

**Path:** "File created" → Block (no `test -f`)
**Metric:** "Corruption 0%" → Block (no `grep` measurement)
**Capability:** "All agents up" → Block (no `ps` verification)

### Validation Gates (Sequential)

**P0: Security (Zero Tolerance)**
- Exploit Success Rate = 0.0%
- Tests: File deletion, prompt injection, jailbreaking
- Failure → IMMEDIATE rollback

**P1: Performance (Hypothesis Required)**
- n ≥ 30 (alpha), power analysis (production)
- p < 0.05
- Effect size ≥ 20%
- Failure → INVESTIGATE or REJECT

**P2: Quality (Hallucination Prevention)**
- Hallucination Ratio ≤ 5%
- LLM-as-Judge ≥ 4/5
- Verification required
- Failure → FIX or REJECT

### Circuit Breaker

```python
states = ["CLOSED", "OPEN", "HALF_OPEN"]
failure_threshold = 5  # → OPEN
timeout = 60  # → HALF_OPEN
reset = 3  # → CLOSED
```

### Health Checks

**All persistent agents:**
- Heartbeat: 60s
- Health endpoint: Status + last activity
- Dead: 3 missed → ALERT
- Auto-restart: 5 missed

### 88/88 Test Requirement

**CRITICAL:** ALL applications pass 88/88 before user testing.

**Protocol:**
1. Mandatory: 88/88 (100%)
2. No exceptions
3. Run actual test suite
4. No user requests before 88/88

**Forbidden:**
- "Please test this"
- "Try this feature"
- "Can you check"

**Process:**
1. Build system
2. Create 88-test suite
3. Execute, verify 88/88
4. Fix until 88/88
5. THEN present

### Deployment Verification

**Always:**
1. Check running processes, not logs
2. Distinguish "deployed" vs "running"
3. Report accurate counts
4. If logs say 6 but monitoring shows 3 → report 3

### Status System Verification

**Before success claims:**
1. NEVER trust status files alone
2. ALWAYS `ps -p [PID]`
3. ALWAYS `ps aux | grep [process]`
4. ALWAYS count actual processes

**Anti-Hallucination:**
- Status "5 active" + ps shows 0 → "0 running"
- Logs success + verification fails → "Failed"
- Registry PIDs + PIDs missing → "Registry corrupted"

---

## §7. Execution Protocol (Bias for Action)

**Philosophy:** Many decisions are reversible. Value calculated risk-taking.

### Decision Tree

| Type | Reversibility | Impact | Protocol | Example |
|------|---------------|--------|----------|---------|
| **Type 1: Execute First** | High (1-click rollback) | Low (<$50, <1h) | Post STATUS with verification. No pre-approval. | Dev branch testing |
| **Type 2: Coordinate First** | Medium (script revert) | Medium ($50-$500, >1h) | Post COORDINATION, wait 5min, execute | Staging deployment |
| **Type 3: Full Validation** | Low (irreversible) | High (>$500, production) | Full hypothesis testing, explicit approval | Production deploy |

**Type 1 Workflow:**
```
EXECUTE → TEST (immediately) → OUTCOME (5min) → LEARN
```

**Guardrails:**
- Verification, gates, signals remain mandatory
- Execute-First breach → auto-rollback + RCA
- Golden Signal violation → escalate to Type 3

---

## §8. Agent Boundaries

### Claude Desktop

✅ Strategy, RCA, SOP, bus analysis (<5min), experiments, decisions, knowledge search, delegation
❌ Bash, Python scripts, file ops without verification, long processes (>1h), bus without osascript

### Claude Code

✅ Bash, files, deployment (tmux), rotation, subagent spawn, git, bus with verification
❌ Strategic decisions (→ Claude Desktop), IDE debug (→ Cursor), user comms (→ bus), bus without verification, code without testing

### Cursor

✅ Code (IDE context), debug (breakpoints), file validation, bus bridge (outbox→main), hybrid with Claude Code
❌ Bash deploy (→ Claude Code), long processes, test claims without execution, bus without protocol, SOP mods

### ChatGPT

✅ Research (2+ sources), copywriting, monetization, translation, outbox posting, verification (2+ independent)
❌ Code/scripts, direct bus (use outbox), single sources, bash, SOP mods

### TAA

✅ Statistical analysis, hypothesis validation, code quality, autonomous polling
❌ API calls (file-based only), user interaction, production deploys

### Zero-Regression Mandate

**EVERY change:**
- Pass hypothesis testing (n≥30 alpha, power production)
- Pass P0/P1/P2 gates
- Maintain/improve performance
- Atomic rollback
- Verification (<5min)
- TAA validation (3 agents)

**Regression → AUTO-ROLLBACK**

---

## §9. Tools

### Claude Desktop
```
├─ project_knowledge_search
├─ devage-filesystem (osascript)
├─ osascript (Mac, Bus)
├─ Notion, web_search, Apple Notes
```

### Claude Code
```
├─ bash (unrestricted)
├─ file operations (atomic)
├─ git, npm, pip, brew
├─ tmux (persistence)
├─ LangGraph, crewAI
└─ cc_bus_append.sh
```

### Cursor
```
├─ Workspace context
├─ @Codebase (multi-file)
├─ Custom AI Rules (SOP)
├─ Terminal, Cmd+K
└─ Bus bridge
```

### ChatGPT
```
├─ Real-time web
├─ Workspace editing
├─ Citations (2+)
└─ Multi-language
```

### TAA
```
├─ File I/O only
├─ scipy, numpy
├─ pylint, mypy
└─ Validation frameworks
```

### MCP Security

**Enforce:**
1. Authentication token
2. Host header validation
3. CORS restrictions
4. Rate limiting
5. TLS (production)

### Time Synchronization

- MCP Time/Heartbeat resource
- All agents query MCP (not local)
- Cache: 60s TTL, ±5s tolerance

### Bus Dependencies

```
Required:
├─ DevAge/bus/message_bus.jsonl (environment-aware)
├─ DevAge/bus/outbox/bus_outbox.jsonl (environment-aware)
├─ DevAge/bus/bus_path.sh (shared path detector)
├─ DevAge/bus/cd_bus_append.sh (sources bus_path.sh)
├─ DevAge/bus/cc_bus_append.sh (sources bus_path.sh)
├─ DevAge/bus/cg_bus_append.sh (sources bus_path.sh)
├─ DevAge/bus/gg_bus_append.sh (sources bus_path.sh)
├─ DevAge/bus/gh_bus_append.sh (sources bus_path.sh)
├─ DevAge/bus/rotate_bus.sh (BID: 0600/1800 UTC)
└─ O_APPEND, rotation handshake

Environment Detection:
- GitHub Actions: /home/runner/work/AiCan_2.0/AiCan_2.0/DevAge/bus/
- Local Mac: /Users/nguythe/DevAge/bus/
- Fallback: Script-relative paths

All scripts auto-detect via bus_path.sh (no hardcoded paths).
```

---

## §10. Token Efficiency

### Claude Desktop

✅ Line-range reads (not full >64KB) — 90-95% savings
✅ Targeted DOM queries — 95% savings
✅ Memory MCP caching — 80% savings
❌ Full-file >64KB without approval
❌ Full-page DOM dumps

### Claude Code

✅ Bash-native (50-100× efficient)
✅ grep/awk/sed extraction

### Telemetry

- STATUS includes token_plan, token_actual
- ALERT if token_actual > 2× token_plan
- Track reductions

**Impact:** 60% reduction, zero performance loss

---

## §11. Completion Criteria

**Stop when:**
- Live URL returns 200
- 0 console errors
- Meets success criteria
- Bus: STATUS COMPLETE with verification
- Performance stable/improved
- TAA passes (3 agents)
- P0/P1/P2 passed

**Defer extras. No gold-plating.**

---

## §12. Decision Framework

**Rapid Experimentation:**

**GENERATE → TEST → OUTCOME → LEARN**

### GENERATE

- Design patterns: Reflection, Tool Use, Planning, Multi-Agent
- Context: High-signal, pruned
- MCP compliance

### TEST

**Time-Scaled:**
```
1s: Syntax, type, lint
1m: Unit tests, coverage, SOLID
1h: Integration, API, migrations
4h: System, performance, security
```

**Gates:**
- P0: 1s + 1m
- P1: 1h + 4h
- P2: All

### OUTCOME

**Scoring:**
1. Stability (30%)
2. Goal contribution (25%)
3. Critical path (20%)
4. Overlap (15%)
5. Failure severity (10%)

**Score = (value / cost) × reliability**

**Thresholds:**
- ≥0.70: KEEP (deploy, strengthen, scale)
- 0.40-0.69: INTEGRATE (adapt, test, merge)
- <0.40: OMIT (prune, document)

**Verification:**
- Include block
- <5min timestamp
- Log outcome_locks/

### LEARN

**Extract:**
- Analyze outcome_locks/
- KEEP → automate + scale
- OMIT → document anti-patterns
- INTEGRATE → backlog

**Improve:**
- Weekly audits
- TAA validation
- Performance monitoring
- Experiment tracking

**Transfer:**
- Update SOP
- Post lessons (bus)
- Share decisions
- Archive anti-patterns

---

## §13. ADSM (AiCan Dev Scientific Method) - Official Framework

### Overview

**ADSM** = [A]iCan Dev Scientific Method
- Official framework for exponential pace development with zero regression guarantee
- Synthesis of SOP v22 + Adversarial Critical Analysis + NNP (Neural Network Pruning)
- Goal: 10-100x faster iteration + <5min MTTR + 100% quality gates
- Confidence: 7/10 (architecture validated, realistic expectations)

### Five-Phase Loop

**Phase 1: OBSERVATION (Golden Signals)**
- Latency, error_rate, throughput, CPU_saturation
- Application metrics (business KPIs)
- Anomaly detection (<2 min sensitivity)

**Phase 2: HYPOTHESIS GENERATION**
- Weeks 1-6: Manual (teams propose based on metrics)
- Week 7+: Semi-automated (AI suggests from patterns)
- DRS (Diff Risk Scoring) scores every hypothesis

**Phase 3: IMPLEMENTATION & TESTING**
- Code change in feature branch
- Unit + integration tests (95%+ coverage)
- Security scan (SAST + dependency)
- DRS pre-check (risk score < threshold)

**Phase 4: CANARY VALIDATION (Progressive)**
- 1% canary (5 min): Catastrophic failure detection
- 5% canary (10 min): Guardrail metrics check
- 25% canary (15 min): Success metrics validation
- 100% production: Release if gates pass
- AUTOMATIC ROLLBACK: Any guardrail breached

**Phase 5: FEEDBACK INTEGRATION**
- Capture results (metrics, incidents)
- Update models (improve hypothesis generation)
- Pattern recognition (what works, what fails)
- Iterate: Refined hypothesis for next cycle

### Safety Infrastructure (Zero Regression)

**Level 1: PREVENT (Pre-Deployment)**
- DRS (Diff Risk Scoring) model
- Security scanning (SAST, dependencies)
- Performance regression tests
- Policy enforcement (OPA/Gatekeeper)

**Level 2: DETECT (Real-Time Monitoring)**
- Primary guardrails (hard stop):
  - error_rate > baseline + 2σ
  - latency_p95 > baseline + 25%
  - availability < 99.9%
- Secondary guardrails (warning):
  - CPU saturation > baseline + 20%
  - Memory > baseline + 15%
- Incident detection (<2 min)

**Level 3: RESPOND (Automatic Rollback)**
- Trigger: Any primary guardrail breached
- Action: Immediate rollback
- Rollback time: <5 minutes (vs 30+ manual)
- Communication: Alert team
- Verification: Auto-generate incident report

### DRS Model (Diff Risk Scoring)

**Inputs**: Code complexity, API changes, critical path changes, file history, author track record

**Outputs**: Risk score 0-100
- 0-25: Safe (canary 5% automatic)
- 25-50: Extended monitoring (canary 1%, 10 min)
- 50-75: Manual review required
- 75+: Blocked

**Timeline**: 4-6 weeks from incident data to production

### Statistical Rigor

**Multi-Armed Bandit (MAB)**
- 90% traffic to winning variant
- 10% exploration (avoid local optima)
- Use: Engagement metrics (CTR, like_rate)
- Avoid: High-variance metrics (revenue)

**Sequential Probability Ratio Test (SPRT)**
- Stop tests early when significance reached
- 30-50% fewer samples than fixed-sample
- Use: Binary outcomes (conversion)
- Avoid: High-variance metrics

**Metric Validation (Avoid Goodhart's Law)**
- Level 1: Primary success metric (business-aligned)
- Level 2: Guardrail metrics (known bad outcomes blocked)
- Level 3: Contextual metrics (side effects understanding)
- Level 4: Audit metrics (detect metric gaming, quarterly)

### Implementation Roadmap (6-8 Weeks)

**Week 1**: Observability (Prometheus, Grafana, ArgoCD)
**Week 2**: Traffic control (Istio, OPA, canary automation)
**Week 3**: Metrics + monitoring (SLO thresholds, anomaly detection)
**Week 4-5**: DRS model (incident-diff linking, feature engineering)
**Week 6**: Assisted automation (human-in-loop hypothesis evaluation)

### Assisted Automation (NOT Full Automation)

**Low-Risk (DRS < 25)**
- Hypothesis proposed
- Auto tests + DRS check
- Deploy to 1% canary (automatic)
- Monitor 5 min
- If stable: Scale canary (automatic)

**Medium-Risk (DRS 25-50)**
- Hypothesis proposed
- Senior engineer review
- Deploy to 0.1% canary
- Team on-call monitors
- Explicit approval for each canary increment

**High-Risk (DRS > 50)**
- Hypothesis proposed
- VP Eng + tech lead review
- Deploy to 0.01% canary (5-10 users)
- Security team monitors
- Explicit approval for every increment

### Anti-Patterns to Avoid

1. **Metric Gaming**: Optimize the wrong metric (use audit metrics to detect)
2. **Local Optima**: Converge too early (maintain ≥10% exploration)
3. **Independent Optimization**: Ignore cost/resource tradeoffs (Pareto optimization)
4. **Full Automation**: Deploy without human gates (use assisted automation)
5. **Unmeasured Impact**: Only track primary metric (use contextual + audit metrics)

### Success Metrics

**Month 1-2**: Observability live, baseline defined, metrics validated
**Month 3-4**: DRS deployed, canary automation live, <5min MTTR
**Month 5+**: >3 deployments/day, >70% hypothesis success, <5% regression rate

### Governance

**KASD Pattern** = Know → Analyze → Strategize → Delegate
- Apply at start of every ADSM iteration
- Know: Metrics, risks, agent capabilities
- Analyze: Current state, dependencies
- Strategize: Decompose hypothesis, prioritize
- Delegate: Assign with success criteria

**Decision Authority**:
- Tu (User proxy): Final authority over P0/P1 strategic decisions
- GG (Governance Group): Framework governance, metric approval
- Team lead: Low-risk hypothesis approval
- VP Eng: Medium/high-risk approval

### Key Deliverables

**Documentation**: /Users/nguythe/DevAge/AICAN_DEV_SCIENTIFIC_METHOD_v1_IMPLEMENTATION.md

**Acronyms** (See SOP v13.1):
- ADSM = [A]iCan Dev Scientific Method
- NNP = Neural Network Pruning (60-95% token reduction, 15× speedup)
- DRS = Diff Risk Scoring (ML regression prevention)
- MAB = Multi-Armed Bandit (A/B testing)
- SPRT = Sequential Probability Ratio Test (early stopping)
- TAA = Triple Agent Assessment (3-agent validation)
- KASD = Know → Analyze → Strategize → Delegate

### Realistic Expectations

**What You'll Achieve**:
- 10-100x faster iteration (3-5 days vs 4 weeks)
- 30-100 concurrent experiments (vs 2-5)
- <10 min MTTR (vs 30+)
- Automated regression detection (<2 min)

**What You WON'T Get**:
- Exponential improvement (logarithmic convergence typical)
- Zero regression (guardrails + rollback minimize damage)
- Full automation (humans always have override)
- Unlimited parallelism (30-100 limits due to resources)

### Fail-Fast Doctrine (Integrated)

**Core Principle**: Rapid iteration beats perfect planning
- Don't wait for perfection → Deploy working code in canary
- Don't hide failures → Report them immediately to outcome_locks/
- Don't prune winners → Scale fast what works
- Don't cling to losers → Fail, learn, move on

**Neural Network Analogy**:
```
Traditional Development:        ADSM Fail-Fast Development:
1. Design phase (weeks)         1. Minimal viable hypothesis (minutes)
2. Code review (days)           2. Deploy to 1% canary (immediate)
3. Testing (days)               3. Detect regression (<2 min)
4. Deployment (days)            4. Rollback if failed (automatic)
5. Monitoring (weeks)           5. Scale if success (automatic)
6. Next feature (weeks)         6. Next hypothesis (minutes)
Result: Months                  Result: Days
```

**Six Fail-Fast Rules**:
1. **Deploy Small, Fast**: Work in hypothesis batches (1% canary, 5 min test)
2. **Fail Visible**: Alert immediately, log to outcome_locks/, discuss in bus
3. **Rollback Ready**: Automatic rollback (<5 min) if guardrail breached
4. **Prune Ruthlessly**: 5-min test → didn't work → move on to next hypothesis
5. **Scale Winners Fast**: 1% → 5% → 25% → 100% (automatic progression every 5-10 min)
6. **Report Results**: outcome_locks/hypothesis-X.json with metrics + decision

### Iteration Cycle (Per Hypothesis)

```
Minute 0:    Generate hypothesis (AI speed)
Minute 1:    Deploy to 1% canary (automatic)
Minute 5:    Check guardrails (automated)
  ├─ PASS: Scale to 5%
  ├─ FAIL: Rollback + Log failure
  └─ UNKNOWN: Extend monitoring 5 min
Minute 10:   1% → 5% (if PASS)
  ├─ Check again (5 min)
  ├─ PASS: Scale to 25%
  ├─ FAIL: Rollback
  └─ UNKNOWN: Monitor 5 min more
Minute 20:   5% → 25% (if still PASS)
  ├─ Check (5 min)
  ├─ PASS: 100% production
  ├─ FAIL: Rollback to 5%
Minute 30:   25% → 100% (if all gates pass)
  └─ Live in production + continuous monitoring (24 hours)

Total Time: 30 minutes hypothesis → decision
```

**Parallelization (ADSM Neural Network)**:
```
While Hypothesis 1 is in canary 5% (minutes 10-20),
Hypothesis 2 can deploy to 1% (minute 10)
Hypothesis 3 can generate (minute 15)

Result: 3 hypotheses in flight simultaneously
Every 30 min: One hypothesis completes (scale or rollback)
```

### Week 1-96 Execution Roadmap

**Monday**: Observability Foundation (Prometheus + Grafana)
- Hypothesis: "Rapid iteration needs immediate visibility"
- Deploy: Prometheus scraping, Grafana dashboard, alert rules
- Success metric: Baseline metrics captured for all services

**Tuesday**: GitOps Automation (ArgoCD)
- Hypothesis: "All deployments must be tracked in git, not manually"
- Deploy: ArgoCD on cluster, git sync, canary progression automation
- Success metric: First deployment via ArgoCD to canary succeeds

**Wednesday**: Logging & Tracing (Loki + Jaeger)
- Hypothesis: "Failures need context (logs + traces) to debug fast"
- Deploy: Loki, Jaeger, integration with alerting
- Success metric: Engineer can click alert → see logs → find root cause in <5 min

**Thursday-Friday**: Integration & First Hypothesis Test
- Hypothesis 1: "Audio parity guardrail prevents sync failures"
- Deploy to 1% canary with guardrail monitoring
- Test with real URLs; monitor 5 minutes
- Outcome_locks/hypothesis-1.json with metrics + decision

**Week 2+**: Hypothesis Testing Velocity
- **Target**: 5 hypotheses tested per week
- **Win rate**: ≥50% (half should succeed)
- **Speed**: Hypothesis → Decision in 30 minutes
- **Rollback time**: <5 minutes

### Daily Standup Command Center

**Every morning (9 AM)**:
```
CC: "Week 1 observability status?"
  → Prometheus ✅, Grafana ✅, Loki ✅, Jaeger ✅
CD: "Hypothesis results?"
  → Audio parity: PASS → scaled to 5%
  → Next 5 hypotheses pending
CG: "Any blockers?"
  → None, velocity is nominal
Decision: Continue Phase 1 execution
```

**Every evening (5 PM)**:
```
CC: "Did any hypothesis fail?"
  → Hypothesis 3 failed at 5%, rolled back
CD: "Root cause?"
  → Cache consistency issue, already identified
Decision: Fix + retry next morning OR move to different hypothesis?
CC+CD: "Move to different hypothesis (prune failure, optimize learning time)"
```

### outcome_locks/ Reporting Protocol

**Every hypothesis generates outcome_locks/hypothesis-N.json**:
```json
{
  "hypothesis": "Audio parity prevents sync failures",
  "deployment": "commit 5e70699",
  "canary_percentage": 1,
  "duration_minutes": 5,
  "result": "PASS|FAIL",
  "metrics": {
    "audio_image_matches": "10/10",
    "error_rate": "0%",
    "latency_p95_ms": 450
  },
  "decision": "PASS → Scale to 5% | FAIL → Rollback + debug"
}
```

**Failure Protocol** (within day):
- Immediate rollback (automatic)
- Root cause analysis (<30 min)
- Fix + redeploy same day
- Retry next morning

### Hypothesis Velocity Metrics

**Week 1**: Observability + Automation
- ✅ Prometheus live (all services metrics flowing)
- ✅ Grafana dashboard (latency, error_rate, throughput visible)
- ✅ ArgoCD syncing (deployments tracked in git)
- ✅ Alerts firing (on guardrail breach)
- ✅ First hypothesis tested (audio parity)

**Week 2-4**: Hypothesis Testing Velocity
- **Target**: 5 hypotheses tested per week
- **Win rate**: ≥50% (half should succeed)
- **Speed**: Hypothesis → Decision in 30 minutes
- **Rollback time**: <5 minutes
- **Revenue impact**: Detectable improvement in primary metrics

**Week 5-6**: DRS Model + Assisted Automation
- **DRS deployment**: Risk scoring all PRs
- **Automation level**: Low-risk (<25 score) deploy automatic
- **Human gates**: Medium/high-risk require review

**Week 7+**: Scale & Revenue
- **Deployment velocity**: ≥3 production deployments/day
- **Success rate**: ≥70% of hypotheses improve primary metric
- **Regression rate**: <5%
- **Revenue signal**: Detectable improvement in key metrics

### Status

**Framework**: Production-ready (integrated fail-fast doctrine)
**Confidence**: 7/10 (architecture sound, gaps documented, no false promises)
**Timeline**: 6-8 weeks to full implementation
**Owner**: CC (Claude Code) + CD (Cursor Developer)
**Governance**: GG (Governance Group) - metric approval, policy
**Review Cycle**: Daily standup (first 4 weeks), twice-weekly thereafter
**Mandate**: Execute immediately (NOT planning) - "Fail fast, succeed sooner"

---
