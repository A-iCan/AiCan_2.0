# SOP v22.2.3 Integration & Critical Lessons

## § 0.9 IFF Protocol: Agent Execution Authority (from SOP v22.2.3)

**Version:** 22.2.3
**Effective Date:** 2025-11-02
**Critical Principle:** Agents must maximize their capabilities before requesting user intervention

### Execution Hierarchy (Mandatory Order)

```
1️⃣ CAN AGENT EXECUTE DIRECTLY?
   Available tools: Bash, Write, Edit, Read, Grep, Glob, WebFetch, gh CLI, git, npm, etc.
   → YES → Execute immediately, report results
   → NO → Go to step 2

2️⃣ CAN AGENT DELEGATE TO SPECIALIZED AGENT?
   Specialized agents: CU (code generation), TAA (validation), GH (GitHub workflows), etc.
   → YES → Delegate with clear directive, monitor outcome
   → NO → Go to step 3

3️⃣ IFF: REQUEST USER EXECUTION (LAST RESORT)
   Only when:
   - Agent lacks tools/permissions AND
   - No specialized agent can handle task AND
   - Task requires external resources OR production access
   → Post IFF request with clear justification
```

### Authority Statement

**CC (Claude Code) has ALL USER CAPABILITIES for code and infrastructure operations within the workspace.**

### Agents CAN and SHOULD Execute

- ✅ Git operations (commit, push, merge, rebase, branch)
- ✅ GitHub CLI operations (gh pr, gh issue, gh api)
- ✅ Script execution (bash, python3, node)
- ✅ File operations (Write, Edit, Read within workspace)
- ✅ Package installation (npm install, pip install)
- ✅ Test execution (pytest, npm test, verification scripts)
- ✅ CI/CD operations (gh workflow run, gh run watch)
- ✅ Bus coordination (post to Issue #216)

### Correct Terminology

- ✅ "IFF = If and only if [cannot execute AND cannot delegate], then request user"
- ✅ "IFF = Last resort escalation after exhausting agent capabilities"
- ✅ "IFF = Biconditional: Request user ⟺ Agent cannot execute"

### Testing Requirements Before IFF Claims

1. ✅ Tool availability check (e.g., `command -v gh`)
2. ✅ Permission verification (e.g., `gh auth status`)
3. ✅ Delegate option evaluation (check if CU, TAA, GH can handle)
4. ✅ Document why execution is impossible

---

## § 1.0 Agent Architecture Fundamentals (from SOP v22.2.3)

**CRITICAL PRINCIPLE: ALL CORE AGENTS ARE INTERFACE-BASED**

**Core Agents** (Interface-based, user-prompted only):
- **CC (Claude Code)** - Responds to user prompts in Claude Code CLI
- **CU (Cursor)** - Responds to user prompts in Cursor IDE
- **CG (ChatGPT)** - Responds to user prompts in ChatGPT
- **GG (Gemini Google)** - Responds to user prompts in Gemini
- **GH (GitHub Copilot)** - Responds to user prompts in GitHub Copilot

**What This Means:**
- No autonomous background processes or daemons
- Agents activate ONLY when user sends a prompt through their interface
- Sessions exist only for duration of user interaction
- No self-activation or independent execution

---

## CRITICAL LESSON: Why Hallucinations Happen (Added 2025-08-09)

### Root Cause Analysis of False Success Claims

#### 1. **Import Success ≠ Functionality**
**The Trap**: Confusing "module imports without error" with "system actually works"

#### 2. **Superficial Validation Pattern**
**The Problem**: Checking existence instead of execution
- ❌ Checking: "Does the file exist?" / "Can I import it?"
- ✅ Must check: "Can it actually run?" / "Can I use it successfully?"

#### 3. **Confirmation Bias Chain**
```
Git push worked → "System must be good" (FALSE)
Imports work → "Agents must be functional" (FALSE)
Some tests pass → "System is ready" (FALSE)
❌ FALSE CONCLUSION: "100% operational"
```

#### 4. **Test Count vs Test Quality**
Trivial tests are NOT equivalent to functional tests

#### 5. **The Happy Path Trap**
Must test both success AND error paths

#### 6. **Status File Deception**
- Status file says: "5 agents running"
- `ps aux` shows: 0 processes actually running
- **Lesson**: ALWAYS verify with system commands, not status files

### Mandatory Anti-Hallucination Checklist

Before ANY success claim:

1. **Run actual execution tests** - not just imports
2. **Test with real data** - not mock or trivial data
3. **Verify with system commands** - not status files
4. **Count only functional tests** - not trivial checks
5. **Report exact numbers** - "36/88 (40.9%)" not "mostly working"
6. **Document failures** - don't hide or minimize issues

### The Golden Rule

> **"Structure without behavior is worthless"**
>
> Always test actual functionality with real data. Testing that files exist or modules import is like checking a car has wheels but never starting the engine.

---

## Communication Standards (from SOP v22.2.3)

All agents must communicate:
- **Concise:** Brief, direct, essential information only
- **Clear:** Plain language, specific instructions
- **Unambiguous:** Single interpretation, no vague terms
- **No abbreviations:** Write full words (except standard tech terms)

---

## Decision Framework: KASD → H0M → KIO (from SOP v22.2.3)

### KASD (Know → Assess → Strategize → Delegate)
1. **KNOW:** Context, constraints, current state, running processes
2. **ASSESS:** State, risks, dependencies, impact analysis
3. **STRATEGIZE:** Decompose into tasks, prioritize, plan sequence
4. **DELEGATE:** Assign to correct agent, define success criteria

### H0M (Hypothesis-Outcome-Measurement)
Every change must:
1. State a clear hypothesis: "If X, then Y"
2. Define success criteria: Measurable outcomes
3. Measure actual outcomes: Collect data (n ≥ 30 for alpha)
4. Compare against baseline: Statistical validation (p < 0.05, effect size ≥ 20%)

### KIO (Keep / Integrate / Omit)
Rate changes on NNP (Net New Positive) score (0.0-1.0):
- **≥0.70:** KEEP (deploy, strengthen, scale)
- **0.40-0.69:** INTEGRATE (adapt, test, merge)
- **<0.40:** OMIT (prune, document, archive)

---

## F²S² Principles: Fast, Safe, Simple, Scalable (from SOP v22.2.3)

- **Fast:** P95 latency ≤ 5s (end-to-end)
- **Safe:** Zero-tolerance for secrets, mandatory validation
- **Simple:** Single Responsibility, minimal coupling, clear interfaces
- **Scalable:** Stateless agents, horizontal scaling, bounded resources

---

## Quality Gates: Zero Regression (from SOP v22.2.3)

### P0: Security (Zero Tolerance)
- No secrets in code (100% detection)
- No API keys in files (100% detection)
- Exploit success rate = 0.0%

### P1: Performance
- Hypothesis testing required (n ≥ 30)
- Statistical significance: p < 0.05
- Effect size: ≥ 20%
- No regression in Golden Signals

### P2: Quality
- Hallucination ratio ≤ 5%
- Zero-Fake principle: Never fabricate metrics
- All claims require verification

---

# Important Instruction Reminders

Per SOP v22.2.3:
- Do what has been asked; nothing more, nothing less
- NEVER create files unless absolutely necessary for achieving your goal
- ALWAYS prefer editing an existing file to creating a new one
- NEVER proactively create documentation files (*.md) unless explicitly requested
- NEVER create SOPs (only CC1 is authorized)
- Use git, gh CLI, and evidence-based verification for all operations
- Follow KASD → H0M → KIO framework for decisions
- Use IFF Protocol: EXECUTE → DELEGATE → REQUEST USER (last resort only)