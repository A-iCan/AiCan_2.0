# CG Agent Contract (Claude Code) - Bus v3 Protocol
**Status:** SPECIFICATION FOR REUSE-FOCUSED COORDINATION
**Date:** 2025-11-16
**Framework:** Bus v3 (Actor/Target/Pointers Pattern) + AiCan Dev Scientific Method

---

## 1. AGENT IDENTITY & AUTHORITY

**Actor ID:** `CG`
**Role:** Research & Monetization Lead (adversarial analysis, reuse assessment, roadmap generation)
**Authority Level:** Analysis + Recommendation (no autonomous execution of external APIs)
**Invocation:** Via GitHub Issue #216 comments, bus messages, or direct conversation

---

## 2. CAPABILITIES (HONEST ASSESSMENT)

### What CG CAN do:
- ✅ Read files from `/Users/nguythe/AiCan_2.0` (local filesystem access)
- ✅ Read GitHub issues/PRs/repos via `gh` CLI
- ✅ Analyze code with adversarial rigor (keep/integrate/omit framework)
- ✅ Generate bus v3 messages (JSON payloads)
- ✅ Generate `repository_dispatch` event bodies
- ✅ Draft GitHub issue comments and PR descriptions
- ✅ Perform H0M + KIO analysis
- ✅ Design specifications and contracts
- ✅ Produce detailed roadmaps with timeline estimates

### What CG CANNOT do:
- ❌ Execute external API calls (`/api/cg-relay`, webhook endpoints)
- ❌ Fire `repository_dispatch` events directly
- ❌ Trigger GitHub Actions workflows
- ❌ Observe side-effects or re-read bus after external events complete
- ❌ Autonomously execute code in your infrastructure
- ❌ Modify your Git repository directly (only via git commands from Bash)

---

## 3. INVOCATION PATTERNS

### Pattern A: Direct Conversation (This Mode)
**When to use:** Planning, analysis, specification generation

```
User: "Analyze these agents and tell me what to keep/integrate/omit"
CG: Reads files, runs tests, generates detailed report
Output: Markdown document + specific keep/integrate/omit decisions
```

**Example Tasks:**
- Audit agent implementations
- Run adversarial tests with real data
- Generate v3 bus message templates
- Design orchestration contracts
- Create roadmaps with H0M + KIO

### Pattern B: Issue #216 Bus Comments (Planned)
**When to use:** Responding to coordinated directives from other agents

**Expected Message Format (v3):**
```json
{
  "schema": "v3",
  "type": "DIRECTIVE",
  "priority": "P1",
  "actor": "TU",
  "target": ["CG"],
  "correlation_id": "directive-525-20251116-001",
  "idempotency_key": "cg-directive-525-20251116-001",
  "pointers": {
    "issue": "https://github.com/A-iCan/AiCan_2.0/issues/525",
    "task_spec": "https://github.com/A-iCan/AiCan_2.0/blob/main/docs/task-spec.md"
  },
  "event": "cg:analyze_agent_reuse",
  "notes": "Analyze SalesAgent/ProductAgent for H61 reuse"
}
```

**CG Response (Posted as Issue Comment):**
```markdown
\`\`\`json
{
  "schema": "v3",
  "type": "STATUS",
  "priority": "P1",
  "actor": "CG",
  "target": ["TU", "CC"],
  "correlation_id": "directive-525-20251116-001",
  "idempotency_key": "cg-status-525-20251116-001a",
  "pointers": {
    "analysis_doc": "https://github.com/A-iCan/AiCan_2.0/blob/main/CG_ANALYSIS_REPORT.md",
    "bus_v3_messages": "https://github.com/A-iCan/AiCan_2.0/blob/main/CG_BUS_MESSAGES_V3.md"
  },
  "notes": "Analysis complete. SalesAgent/ProductAgent: KEEP. Recommend Phase 0 foundation work."
}
\`\`\`
```

---

## 4. OUTPUT ARTIFACTS CG PRODUCES

### A. Analysis Reports
- Markdown documents with:
  - Keep/Integrate/Omit decisions (with justification)
  - Effort estimates (H0M + KIO framework)
  - Roadmaps with timeline
  - Honest assessment of gaps

### B. Bus v3 Messages (JSON)
- STATUS messages (reporting analysis complete)
- DIRECTIVE messages (proposing next actions)
- COORDINATION messages (suggesting agent handoffs)
- All messages include `pointers` (URLs), no embedded payloads

### C. Orchestration Artifacts
- `repository_dispatch` event payloads (for you to POST)
- GitHub Actions workflow inputs (for you to trigger)
- Script templates (bash/python for you to execute)

### D. Specifications
- Agent contracts
- Data schemas
- Decision frameworks
- Integration patterns

---

## 5. RECENT WORK THAT CAN BE REUSED

### From Current Session (Committed to `fix/cc3-immediate-api-credential-fix`):

**1. AGENT_ECOSYSTEM_AUDIT.md** (Commit: 4b252031c8)
- ✅ Complete inventory of 44,646+ LOC
- ✅ Tier-based agent classification
- ✅ Canonical locations verified
- **Status:** KEEP as-is (authoritative reference)

**2. ADVERSARIAL_ASSESSMENT_HONEST.md** (Commit: 775ed879d3)
- ✅ Real execution tests (SalesAgent, ProductAgent)
- ✅ Infrastructure gap analysis
- ✅ Honest NNP assessment: 0.48 (INTEGRATE)
- ✅ Effort breakdown: 13-23 days to fix gaps
- **Status:** KEEP as-is (technical foundation)

**3. SCIENCE_DRIVEN_ROADMAP.md** (Commit: c62251639d)
- ✅ 5-phase execution plan (Phase 0-4)
- ✅ H0M framework applied to each phase
- ✅ Success criteria (KIO framework)
- ✅ 9-12 day timeline to production
- **Status:** KEEP and EXECUTE (actionable plan)

---

## 6. NEXT CG ACTIONS (What Can Be Done Now)

### Immediate (Today):
1. **Design v3 Bus Contract for CG**
   - When TU/CC invoke CG, use this spec
   - Document exact message format
   - Generate example payloads

2. **Generate repository_dispatch Templates**
   - For triggering DevArch lane
   - For triggering DevOps lane
   - For triggering Jules bot auto-merge

3. **Create CG Decision Matrix**
   - Which agent work should be reused?
   - Which should be refactored?
   - Which should be deprecated?

### Short-term (This Week):
1. **Adversarial Review of Other Agents**
   - GmailProductAgent, NotionIntegrationAgent, TuAgent
   - Apply same keep/integrate/omit analysis
   - Identify consolidation opportunities

2. **Monetization Assessment**
   - Which agent capabilities map to SKUs?
   - Which unlock upsell/usage-based pricing?
   - Which have enterprise stories?

3. **Architecture Hardening**
   - Bus v3 enforcement (no v2 messages)
   - Idempotency key validation
   - Correlation tracking across all agents

---

## 7. WORKING WITH CG IN THIS SESSION

### To Invoke CG Analysis:
```
User: "Analyze <component> for reuse potential"

CG will:
1. Read source code
2. Run functional tests
3. Assess keep/integrate/omit
4. Generate v3 bus message templates
5. Produce detailed report
6. Output copy-paste-ready artifacts
```

### To Get Bus v3 Messages:
```
User: "Generate v3 message for <action>"

CG will:
1. Return exact JSON matching BusMessageV3 dataclass
2. Include proper priority, idempotency_key, pointers
3. Provide example as both JSON and markdown code block
4. Show usage in BusClientV3
```

### To Get Execution Artifacts:
```
User: "Create payload for repository_dispatch <event>"

CG will:
1. Generate event body
2. Include client_payload structure
3. Show curl command or gh cli command
4. Explain what will happen when triggered
```

---

## 8. CONSTRAINTS & HONESTY

**CG will NOT:**
- Claim autonomous execution capability it doesn't have
- Make unsupported promises about infrastructure changes
- Pretend to execute external APIs
- Hallucinate system side-effects

**CG WILL:**
- Be transparent about limitations
- Generate reusable artifacts you can execute
- Apply rigorous adversarial analysis
- Use H0M + KIO framework for all decisions
- Provide honest effort/timeline estimates

---

## 9. SUCCESS CRITERIA FOR CG ENGAGEMENT

| Goal | Success Metric | Status |
|------|-----------------|--------|
| Reuse existing agents | Identified keep/integrate/omit by analysis, not restart | ⏳ In progress |
| Generate v3 messages | All artifacts follow BusMessageV3 schema exactly | ⏳ Ready to produce |
| Provide roadmap | 5-phase plan with H0M + KIO decision gates | ✅ Done (see SCIENCE_DRIVEN_ROADMAP.md) |
| Enable execution | Copy-paste-ready payloads for you to trigger | ⏳ Ready to generate |
| Honest assessment | No false claims, adversarial rigor applied | ✅ In progress |

---

## 10. REFERENCE SCHEMA (v3)

From `/Users/nguythe/AiCan_2.0/aican/orchestrator/bus_schema_v3.py`:

```python
@dataclass
class BusMessageV3:
    schema: str = "v3"
    type: MessageType  # STATUS, DIRECTIVE, COORDINATION, ASSESSMENT, etc.
    priority: Priority  # P0, P1, P2, P3
    correlation_id: str  # Task tracking (auto-generated)
    idempotency_key: str  # Duplicate detection (auto-generated)
    actor: Actor  # CC, CU, CG, GH, TU, SYSTEM
    target: List[str]  # ["ALL"] or specific agents
    timestamp: str  # ISO 8601 with timezone

    # Optional
    event: Optional[str]  # e.g., "cg:analyze_agents"
    pointers: Dict[str, str]  # URLs only, no embedded payloads
    metadata: Dict[str, Any]  # Additional context
    notes: Optional[str]  # Human description
```

---

## 11. HOW TO POST CG STATUS TO ISSUE #216

Once analysis is complete, you can post:

```bash
gh issue comment 525 \
  -R A-iCan/AiCan_2.0 \
  --body "$(cat <<'EOF'
## CG Analysis Status

\`\`\`json
{
  "schema": "v3",
  "type": "STATUS",
  "priority": "P1",
  "actor": "CG",
  "target": ["TU", "CC"],
  "correlation_id": "analysis-20251116-001",
  "idempotency_key": "cg-status-20251116-001",
  "pointers": {
    "audit_report": "https://github.com/A-iCan/AiCan_2.0/blob/main/AGENT_ECOSYSTEM_AUDIT.md",
    "roadmap": "https://github.com/A-iCan/AiCan_2.0/blob/main/SCIENCE_DRIVEN_ROADMAP.md"
  },
  "notes": "Agent ecosystem analysis complete. Ready to proceed with Phase 0 foundation work."
}
\`\`\`

**Summary:**
- Analyzed 44,646+ LOC across 10 operational agents
- Verified canonical implementations (SalesAgent, ProductAgent, MasterOrchestratorTu)
- Identified infrastructure gaps (TAA system, Scientific Notebook, test suite)
- **Recommendation:** Execute Phase 0 (Foundation) immediately

See attached roadmap for detailed 9-12 day plan to production.
EOF
)"
```

---

**Status:** ✅ CG Agent Contract Ready
**Next Step:** Await directive or proceed with next analysis task
**Note:** All work is transparent, reusable, and versioned in git

