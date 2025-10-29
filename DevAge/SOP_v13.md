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
- Bus: Write via osascript + cd_bus_append.sh
- ✅ Strategy/research/SOP | ❌ Execution/24×7 ops

**ChatGPT — Research & Monetization**
- Market research, copywriting, monetization
- Bus: Outbox only (Cursor bridges)
- ✅ Research/monetization | ❌ Code/infra

**Google Gemini — Executive Coordination**
- High-level orchestration, strategic alignment
- Bus: Read-only
- ✅ Strategic alignment | ❌ Direct execution

### Execution Layer

**Claude Code — Automation & Infrastructure**
- Deployment, infrastructure, orchestration
- Tools: Bash, filesystem, Bus, MCP, LangGraph/crewAI
- Bus: Direct write
- ✅ Deployment/automation | ❌ IDE development

**Cursor — Lead Developer & Validator**
- Code implementation, debugging, validation
- Tools: Workspace context, integrated terminal
- Bus: Direct write, monitors delegations, bridges outbox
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

**Claude Desktop (osascript):**
```bash
osascript -e 'do shell script "/Users/nguythe/DevAge/bus/cd_bus_append.sh '\''{...}'\'' "'
```

**Claude Code/Cursor (bash):**
```bash
/Users/nguythe/DevAge/bus/cc_bus_append.sh '{...}'
```

**ChatGPT (outbox):**
```bash
echo '{...}' >> /Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl
```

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
├─ /Users/nguythe/DevAge/bus/message_bus.jsonl
├─ /Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl
├─ /Users/nguythe/DevAge/bus/cd_bus_append.sh
├─ /Users/nguythe/DevAge/bus/cc_bus_append.sh
└─ O_APPEND, rotation handshake

Environment:
export BUS=/Users/nguythe/DevAge/bus/message_bus.jsonl
export OUTBOX=/Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl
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
