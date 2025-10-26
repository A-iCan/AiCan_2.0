# GitHub Copilot Instructions - AiDP Repository

## Core Operating Framework (SOP v13)

This repository follows the **AiDP Standard Operating Procedures v13**. All code changes, commits, and pull requests must adhere to these principles.

---

## 🎯 **Decision Framework: KASD → H0M → KIO**

### **KASD (Know → Assess → Strategize → Delegate)**
Before implementing any change:
1. **KNOW:** Context, constraints, current state, running processes
2. **ASSESS:** State, risks, dependencies, impact
3. **STRATEGIZE:** Decompose, prioritize, plan
4. **DELEGATE:** Assign to correct agent with success criteria

### **H0M (Hypothesis-Outcome-Measurement)**
Every change must:
1. State a clear hypothesis
2. Define success criteria
3. Measure actual outcomes
4. Compare against baseline (H0M)

### **KIO (Keep / Integrate / Omit)**
Rate changes on NNP score (0.0-1.0):
- **≥0.70:** KEEP (deploy, strengthen, scale)
- **0.40-0.69:** INTEGRATE (adapt, test, merge)
- **<0.40:** OMIT (prune, document)

---

## 📊 **Quality Gates (Zero Regression)**

### **P0: Security (Zero Tolerance)**
- No secrets in code
- No API keys in files
- Exploit success rate = 0.0%

### **P1: Performance**
- Hypothesis testing required (n ≥ 30 for alpha, power analysis for production)
- p < 0.05
- Effect size ≥ 20%

### **P2: Quality**
- Hallucination ratio ≤ 5%
- Zero-Fake principle: Never fabricate metrics
- All claims require verification

---

## 🔧 **Git Workflow Boundaries**

### **Agent Roles:**
- **GH (GitHub Copilot):** Create PRs, commit, push, manage branches
- **CU (Cursor):** Code review, validation, staging
- **CC (Claude Code):** Bash scripts, deployment, automation

### **Commit Standards:**
```
feat(component): description
fix(component): description
chore(component): description
docs(component): description

Must include:
- Correlation ID if part of coordination
- Verification command/output
- Issue resolution summary
```

### **Before Committing:**
1. Lint checks pass
2. Type checks pass (TypeScript)
3. No "WIP" commits to main
4. No files >100MB (use LFS)
5. Sensitive data check

---

## 🚨 **Golden Signals (Required Telemetry)**

All changes affecting performance must measure:
1. **Latency** (P95)
2. **Errors** (rate %)
3. **Traffic** (throughput)
4. **Saturation** (CPU/memory %)

**Zero-Fake Policy:** If metric is unknown, set to `null`. Never fabricate values.

---

## 🎯 **Model Allocation (SCALPEL)**

Default to most efficient model:
- **Haiku 4.5:** Default for all operations
- **Sonnet:** Only for complex reasoning (user approval)
- **Opus:** Never without explicit authorization

Budget violations require immediate rollback.

---

## 📁 **Repository Structure**

```
Repository Root: /Users/nguythe
Project Directory: /Users/nguythe/DevAge

Key Paths:
- .github/workflows/        → GitHub Actions (repo root only!)
- DevAge/bus/              → Message bus (JSONL)
- DevAge/coordination/     → Agent coordination files
- DevAge/chrome-extension/ → AiCan Rec Extension
- DevAge/serverless/       → Vercel API endpoints
```

**Critical:** GitHub Actions workflows MUST be at `.github/workflows/` from repository root, NOT in subdirectories.

---

## 🔄 **Coordination Pattern (Mandatory)**

Before executing any multi-step task:
1. **Read bus** (last 20 messages)
2. **Post COORDINATION** with correlation_id
3. **Execute** with verification
4. **Post STATUS** with completion

---

## 🎯 **Track B Monetization Priority**

Current P0 focus: Chrome Extension launch
- Gumroad product setup
- CWS resubmission
- License verification
- MV3 compliance (activeTab, minimal permissions)

**Success Metric:** First dollar of revenue

---

## ⚠️ **What NOT to Do**

❌ Commit secrets or API keys
❌ Use broad `host_permissions` in manifest
❌ Fabricate metrics or telemetry
❌ Skip hypothesis testing for production changes
❌ Push to main without verification
❌ Create workflows in subdirectories (must be at repo root)
❌ Commit "WIP" to main branch
❌ Skip correlation IDs in coordinated work

---

## 📚 **Reference Documents**

- **SOP v13:** `/Users/nguythe/DevAge/SOP_v13.md`
- **Bus Protocol:** `/Users/nguythe/DevAge/bus/message_bus.jsonl`
- **Live Feed:** https://teano-uttu-9788.github.io/AiCan_2.0/

---

**This file encodes the operating principles for all agents working in this repository. Violations trigger automatic rollback and review.**

