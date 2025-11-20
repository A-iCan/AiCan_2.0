# Contribution Guidelines - Monetization-First Regime

**Status:** Crisis Mode (3 months rent overdue)  
**Priority:** MergeProof revenue > Everything else

---

## 🚨 Core Principle

**Every change must justify itself in EV (Expected Value) toward MergeProof revenue.**

If it doesn't directly:
- Reduce time to onboard a paying MergeProof customer, or
- Increase price / close rate / capacity

**It's a distraction for the next 60-90 days.**

---

## 📋 Branch Categories

### `monetization/*` - Highest Priority

**Purpose:** Direct MergeProof revenue work

**Examples:**
- `monetization/linkedin-dms-experiment`
- `monetization/update-conversion-rates`
- `monetization/customer-onboarding-flow`

**Rules:**
- Auto-merge if Scientific Gate passes
- No blocking reviews required
- Must include measurement/logging

---

### `ci/*` - Supporting Infrastructure

**Purpose:** CI/infra that unblocks monetization

**Examples:**
- `ci/fix-scientific-gate`
- `ci/monetization-config-validation`
- `ci/improve-pruner`

**Rules:**
- Require review + Scientific Gate
- Must justify: "This unblocks monetization work"
- Cap at 5 hours/week total infra time

---

### `experimental/*` - Everything Else

**Purpose:** All other work

**Examples:**
- `experimental/new-agent-orchestrator`
- `experimental/presence-brain`
- `experimental/dashboard-refactor`

**Rules:**
- **NO auto-merge**
- Require explicit approval
- Must include:
  - Clear metric
  - Clear owner
  - Proven relevance to MergeProof
- **FROZEN until MRR >= $X**

---

## 🏷️ PR Labels (Required)

Every PR **must** have exactly one of these labels:

### `MonetizationCritical`

- Directly impacts MergeProof revenue
- Takes priority over everything
- Auto-merge if Scientific Gate passes

### `InfraSupporting`

- Unblocks monetization work
- Requires justification
- Review required

### `Experimental`

- Everything else
- Requires explicit approval
- May be auto-closed if stale

---

## 🔬 Scientific Gate Requirements

All PRs must pass:

1. **Static Analysis** (`flake8` - critical errors only)
2. **Regression Tests** (`pytest` - if tests exist)
3. **Monetization Config Check** (if touching monetization)
4. **Anti-Hallucination Verification** (if making claims)

**No exceptions.**

---

## 📊 Daily Operating Loop

**Before touching code each day:**

1. Run monetization sprint:
   ```bash
   python scripts/monetization_sprint.py
   ```

2. Choose 1-3 experiments based on:
   - EV/hour
   - Available time

3. **Block off time and execute outreach** (HN, Reddit, LinkedIn, email)

4. Log results in CSV

5. **Only then** work on infra

---

## 🛡️ Guardrails

### Time Cap

**Infra time:** Max 5 hours/week until:
- At least N committed MergeProof customers, or
- Rent buffer secured for next X months

### Branch Protection

- `main` branch:
  - Require Scientific Gate to pass
  - Require PR (no direct pushes)
  - Require label (`MonetizationCritical`, `InfraSupporting`, or `Experimental`)

### Experimental Quarantine

- Branches starting with `experimental/`:
  - No production deploy triggers
  - Scientific Gate still runs
  - Auto-close after N days of inactivity

---

## ✅ What to Keep

1. **Scientific Gate workflow** - CI loss function
2. **Scientific Pruner** - Batch optimizer over PRs
3. **MergeProof monetization engine** - Money printer
4. **Core MergeProof product surface** - Simple > Fancy

---

## ❌ What to Freeze/Kill

1. **Horizontal agents** (95+ agents not in MergeProof sales loop)
2. **New features** that don't expose MergeProof to real users
3. **Sprawling configs** with no owners

**Rule:** Move to `DevAge/archive` or `DevAge/experimental` with header:
```yaml
# FROZEN – do not extend until MergeProof MRR >= $X
```

---

## 📝 PR Template

```markdown
## Category
- [ ] MonetizationCritical
- [ ] InfraSupporting
- [ ] Experimental

## Justification
[How does this directly impact MergeProof revenue?]

## Measurement
[What metrics will you track?]

## Scientific Gate
- [ ] Passes flake8
- [ ] Passes pytest (if applicable)
- [ ] Passes monetization config check (if applicable)
```

---

**Last Updated:** 2025-11-18  
**Owner:** @nguythe  
**Review Cycle:** Weekly (until rent buffer secured)
