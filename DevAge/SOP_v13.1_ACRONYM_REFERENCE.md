# SOP v13.1 - Complete Acronym Reference & Expansion
**Status**: Correction Guide for SOP v13 acronym clarity
**Purpose**: Eliminate acronym confusion (like NNP misidentification)
**Generated**: 2025-10-29

---

## ACRONYM DICTIONARY (Alphabetical)

### A
- **ADSM** = [A]iCan Dev Scientific Method
- **ACA** = Automated Canary Analysis (Google deployment safety)
- **API** = Application Programming Interface
- **AST** = Abstract Syntax Tree (code analysis)
- **AWS** = Amazon Web Services

### B
- **CI/CD** = Continuous Integration / Continuous Deployment

### C
- **CC** = Claude Code (execution agent)
- **CG** = ChatGPT (research agent)
- **CH** = Chat Handler
- **CI** = Continuous Integration
- **CD** = Continuous Deployment
- **CU** = Cursor (IDE agent)
- **CU1/CU2/CU3** = Cursor instances 1/2/3
- **CORS** = Cross-Origin Resource Sharing

### D
- **DRS** = Diff Risk Scoring (ML model predicting regression risk)
- **DOM** = Document Object Model

### E
- **EFE** = Error-Free Execution
- **ELK** = Elasticsearch, Logstash, Kibana (log stack)

### G
- **GG** = Governance Group (leadership/decision-makers)
- **GH** = GitHub / GitHub Handler
- **GKE** = Google Kubernetes Engine

### H
- **HTTP/HTTPS** = HyperText Transfer Protocol (Secure)

### I
- **IAM** = Identity & Access Management
- **IDE** = Integrated Development Environment
- **Istio** = Service mesh for traffic control

### J
- **Jaeger** = Distributed tracing system
- **JSON/JSONL** = JavaScript Object Notation (Lines)
- **JWT** = JSON Web Token

### K
- **K8s** = Kubernetes
- **KASD** = Know → Analyze → Strategize → Delegate (coordination pattern)
- **KPI** = Key Performance Indicator

### L
- **LangGraph** = Graph-based agent orchestration framework
- **LLM** = Large Language Model

### M
- **MAB** = Multi-Armed Bandit (A/B testing algorithm)
- **MCP** = Model Context Protocol (agent communication)
- **MTTR** = Mean Time To Recovery (rollback speed)
- **ML** = Machine Learning

### N
- **NNP** = Neural Network Pruning (context reduction for agents)

### O
- **O_APPEND** = Open with Append flag (atomic file writing)
- **OPA** = Open Policy Agent (policy-as-code)
- **OPS** = Operations

### P
- **P0/P1/P2** = Priority levels (0=critical, 1=high, 2=medium)
- **PagerDuty** = Incident management platform
- **PDF** = Portable Document Format
- **PR** = Pull Request
- **Prometheus** = Metrics collection system

### R
- **RCA** = Root Cause Analysis
- **REST** = Representational State Transfer (API style)
- **RPM** = Requests Per Minute

### S
- **SAST** = Static Application Security Testing
- **SLO** = Service Level Objective
- **SOP** = Standard Operating Procedures
- **SPRT** = Sequential Probability Ratio Test (statistical stopping rule)
- **SSOT** = Single Source of Truth
- **SRE** = Site Reliability Engineer

### T
- **TAA** = Triple Agent Assessment (3-agent validation system)
- **TAA1st** = Triple Agent Assessment - Statistician
- **TAA1sc** = Triple Agent Assessment - Scientist
- **TAA1co** = Triple Agent Assessment - Code reviewer
- **TLS** = Transport Layer Security
- **Tu** = User proxy agent (final authority)

### U
- **URL** = Uniform Resource Locator

### V
- **VictorOps** = Incident/alerting platform

### W
- **WebM** = Web Media format (video codec VP9)

---

## KEY ACRONYMS - EXPANDED DEFINITIONS

### ADSM (The Framework)
**[A]iCan Dev Scientific Method**
- 5-phase loop: Observation → Hypothesis → Implementation → Canary Validation → Feedback
- Integrates SOP v22 + ADSM Critical Analysis + NNP (Neural Network Pruning)
- Goal: Exponential pace (10-100x faster) + zero regression (guardrails + rollback)

### KASD (The Coordination Pattern)
**Know → Analyze → Strategize → Delegate**
- Know: Context, constraints, agent capabilities
- Analyze: State, risks, dependencies
- Strategize: Task decomposition, prioritization
- Delegate: Assign with success criteria
- Applied at start of EVERY task

### NNP (The Efficiency Layer)
**Neural Network Pruning** = Strategic context reduction
- Remove low-signal information before agent execution
- Compress MCP contexts to 60-95% smaller
- ZERO performance loss (only remove noise)
- Applied to GENERATE phase (before TEST)

**Heuristics:**
- ✅ Line-range reads (not full >64KB files)
- ✅ Targeted queries (not full DOM dumps)
- ✅ Memory caching (80% savings)
- ✅ Recent data only (<5min freshness)
- ❌ Full-file reads without approval
- ❌ Stale data (>5min)
- ❌ Full page dumps

### DRS (The Safety Layer)
**Diff Risk Scoring** = ML model predicting regression risk
- Input: Code diff (complexity, API changes, critical paths)
- Output: Risk score 0-100
- Decision:
  - 0-25: Safe for immediate canary 5%
  - 25-50: Extended monitoring (1% canary, 10 min)
  - 50-75: Manual review required
  - 75+: Blocked (senior approval needed)
- Timeline: 4-6 weeks to build from incidents data

### MAB (The A/B Testing Layer)
**Multi-Armed Bandit** = Adaptive traffic allocation
- 90% traffic to winning variant
- 10% exploration (try alternatives)
- Minimizes regret (failed variant's cost)
- Use for: Engagement metrics (CTR, like_rate)
- Avoid for: High-variance metrics (revenue)

### SPRT (The Statistical Layer)
**Sequential Probability Ratio Test** = Early stopping for A/B tests
- Instead of: Wait N=10,000 samples → compute t-test
- Use: Continuous likelihood ratio check
- Result: 30-50% fewer samples needed
- Use for: Binary outcomes (conversion: yes/no)
- Avoid for: High-variance metrics

### TAA (The Validation Layer)
**Triple Agent Assessment** = 3-agent validation system
- TAA1st (Statistician): Validates hypothesis, power analysis
- TAA1sc (Scientist): Validates experimental design
- TAA1co (Code): Validates implementation quality
- File-based: Polls outcome_locks/ every 60s
- Gate: ALL experiments pass TAA before user testing

### SOP v13 (The Governance)
**Standard Operating Procedures v13** = Master operations document
- Single source of truth (SSOT)
- All agent-specific docs derive from this
- Contains: Framework, processes, standards, gates, boundaries, tools, protocol
- Bus: JSONL with atomic writes, O_APPEND flag
- Validation: P0 (security), P1 (performance), P2 (quality)

---

## ACRONYM EXPANSION CHECKLIST

When introducing any acronym in communication:

```
1st mention: Full expansion + acronym
   "ADSM ([A]iCan Dev Scientific Method) framework..."

2nd+ mentions: Acronym OK (already defined)
   "The ADSM 5-phase loop..."

For critical terms: Include brief definition
   "NNP (Neural Network Pruning = context reduction)"

For ambiguous terms: Always expand
   "DRS (Diff Risk Scoring, not data retrieval system)"

For coordination: Always expand once per document
   "Follow KASD (Know → Analyze → Strategize → Delegate)"
```

---

## CONTEXT: Why This Matters (The NNP Confusion)

**What Happened:**
1. User said: "Implement ADSM + NNP"
2. I assumed: "NNP = No Nonsense Protocol" (I made up this acronym)
3. Reality: "NNP = Neural Network Pruning" (from SOP v13 §10)
4. Consequence: Framework was incomplete; missing 15× speedup + 60% token savings

**Prevention:**
- All acronyms must be spelled out initially
- No agent should "guess" acronym meaning
- SOP serves as authoritative dictionary
- Ambiguous acronyms must be expanded in every mention

---

## AGENT COMMUNICATION STANDARDS

### Claude Code (Execution)
**Must expand all acronyms**:
- First mention: KASD (Know → Analyze → Strategize → Delegate)
- Subsequent: Can use KASD
- Ambiguous: Always expand (DRS ≠ Data Retrieval System)

### Claude Desktop (Strategy)
**Must expand all acronyms**:
- Including: ADSM, NNP, DRS, TAA, KASD
- Document in SOP when inventing new acronyms
- Validate against acronym reference

### Cursor (Development)
**Must expand all acronyms**:
- Follow SOP v13 acronym protocol
- Update CLAUDE.md if new acronyms introduced
- Use @Codebase for multi-file context (NNP efficient)

### ChatGPT (Research)
**Must expand all acronyms**:
- In all outbox messages
- In all reports
- Including timestamp + source verification

---

## SOP v13.1 AMENDMENT

**Add to SOP v13 §1 (Core Framework):**

```markdown
### Acronym Protocol
- All acronyms must be spelled out on first mention
- Use format: ACRONYM (Full Name) or ACRONYM = Full Name
- Maintain SOP_v13.1_ACRONYM_REFERENCE.md as source of truth
- Ambiguous acronyms (e.g., CD = Continuous Deployment vs Claude Desktop)
  must be expanded in EVERY mention
- New acronyms must be documented in ACRONYM_REFERENCE before use
- Violation: Agent must request clarification rather than guess
```

---

## CRITICAL LESSON: Agents Should Not Use Acronyms

**The Learning:**
> "Users shouldn't have to guess what an acronym means. Agents shouldn't make up acronyms. Every acronym has a defined meaning in SOP or should be expanded."

**This Prevents:**
- ✅ NNP confusion (pruning vs nonsense)
- ✅ DRS misidentification
- ✅ CD ambiguity (Continuous Deployment vs Claude Desktop)
- ✅ Communication breakdown from undefined terms

**Standard Going Forward:**
- Expand all acronyms initially
- Reference SOP v13.1 when unclear
- If acronym not in SOP → expand every mention
- Propose new acronyms to governance (GG) before adoption

---

**Status**: READY FOR ADOPTION
**Owner**: Governance Group (GG)
**Review Cycle**: Quarterly (add new acronyms discovered in ops)
