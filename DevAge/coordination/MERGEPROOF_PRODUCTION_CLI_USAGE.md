# MergeProof Production CLI Usage Guide
**Date:** 2025-11-21  
**Status:** PRODUCTION-READY  
**Authority:** CG (Production Lead)

---

## Executive Summary

**Single Command Workflow:**
```bash
python -m scripts.mergeproof_production \
    --project-id P001_MERGEPROOF \
    --experiment-id HN_SHOW_MERGEPROOF \
    --url https://customer.com \
    --repo-name customer_repo \
    --time-hours 3.5
```

**What It Does:**
1. Validates project and experiment configs
2. Runs baseline audit (Lighthouse)
3. Pauses for manual fixes
4. Runs after audit (Lighthouse)
5. Validates claims (performance no regression, improvements)
6. Appends to science notebook (JSONL)
7. Generates customer-facing report (Markdown)

---

## Quick Start

### Prerequisites

1. **Lighthouse installed:**
   ```bash
   npm install -g lighthouse
   # OR use npx (script will auto-detect)
   ```

2. **Monetization configs valid:**
   ```bash
   python3 scripts/check_monetization_config.py
   # Should pass without errors
   ```

3. **Project and experiment exist:**
   - Check `DevAge/monetization/PROJECTS.yaml` for project ID
   - Check `DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml` for experiment ID

---

## Usage Examples

### Example 1: Full Workflow

```bash
# Step 1: Run baseline audit
python -m scripts.mergeproof_production \
    --project-id P001_MERGEPROOF \
    --experiment-id HN_SHOW_MERGEPROOF \
    --url https://example.com \
    --repo-name example_com \
    --time-hours 3.5

# Script will:
# - Run baseline audit
# - Pause for manual fixes
# - Wait for Enter key

# After applying fixes, continue:
# - Script runs after audit automatically
# - Validates claims
# - Appends to science notebook
# - Generates report
```

### Example 2: Using Existing Audits

```bash
# If you already have baseline.json:
python -m scripts.mergeproof_production \
    --project-id P001_MERGEPROOF \
    --experiment-id HN_SHOW_MERGEPROOF \
    --url https://example.com \
    --repo-name example_com \
    --time-hours 3.5 \
    --skip-baseline

# If you already have both audits:
python -m scripts.mergeproof_production \
    --project-id P001_MERGEPROOF \
    --experiment-id HN_SHOW_MERGEPROOF \
    --url https://example.com \
    --repo-name example_com \
    --time-hours 3.5 \
    --skip-baseline \
    --skip-after
```

---

## Output Files

**Generated in `DevAge/mergeproof_evals/<repo-name>/`:**

1. **baseline.json** - Baseline audit metrics (compact JSON)
2. **after.json** - After audit metrics (compact JSON)
3. **MERGEPROOF_AUDIT_REPORT.md** - Customer-facing report (Markdown)
4. **lh_raw_<repo>_<phase>_<timestamp>.json** - Raw Lighthouse output (for debugging)

**Science Notebook:**
- Entry appended to path specified in `PROJECTS.yaml` → `science_notebook`
- Format: JSONL (one experiment per line)

---

## Workflow Steps

### 1. Choose Experiment

```bash
# List available experiments:
cat DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml | grep -A 5 "id:"
```

**Key fields:**
- `id`: Experiment identifier (use with `--experiment-id`)
- `baseline_ev_per_hour`: EV/hour for prioritization
- `status`: Must be `running` or `idea` to be valid

### 2. Run Outbound (Manual)

**Your role:**
- Send warm emails / LinkedIn DMs
- Use high-precision templates
- Target: 10-20 emails to high-probability targets

**Logging:**
- Log every lead via `scripts/api/leads_mergeproof.py`
- Events go to `bus/events.jsonl`

### 3. For Each "Yes" → Run Production CLI

**When customer agrees to pilot:**

```bash
python -m scripts.mergeproof_production \
    --project-id P001_MERGEPROOF \
    --experiment-id HN_SHOW_MERGEPROOF \
    --url <CUSTOMER_URL> \
    --repo-name <CUSTOMER_REPO_NAME> \
    --time-hours <ACTUAL_HOURS_SPENT>
```

**Script workflow:**
1. ✅ Validates configs
2. ✅ Runs baseline audit (saves to `DevAge/mergeproof_evals/<repo>/baseline.json`)
3. ⏸️  Pauses for manual fixes (prints instructions)
4. ✅ Runs after audit (saves to `DevAge/mergeproof_evals/<repo>/after.json`)
5. ✅ Validates claims (performance no regression, improvements)
6. ✅ Appends to science notebook (calls `append_science_notebook.py`)
7. ✅ Generates customer report (Markdown)

### 4. Use Real Data in Conversations

**Instead of promises, show:**
- "Here's our protocol" (link to `MERGEPROOF_PRODUCTION_PROTOCOL.md`)
- "Here's an example before/after" (from `DevAge/mergeproof_evals/<repo>/MERGEPROOF_AUDIT_REPORT.md`)
- "Here's the science notebook entry" (anonymized metrics from JSONL)

**First 1-3 case studies become gold** for future conversations.

---

## Integration with Existing System

**This CLI uses:**

1. **PROJECTS.yaml** - Project registry (science notebook path)
2. **EXPERIMENTS_MERGEPROOF.yaml** - Experiment definitions (EV/hour, probabilities)
3. **check_monetization_config.py** - Config validator (Guardrail 7)
4. **append_science_notebook.py** - Science notebook writer (JSONL)
5. **audit_wrapper.py** - Lighthouse wrapper (new)
6. **validate_mergeproof_claims.py** - Claim validator (new)

**All integrated into:**
- `.github/workflows/aican-scientific-gate.yml` (Guardrail 11)
- Fails if any critical artifact is missing

---

## Troubleshooting

### Error: "Lighthouse not found"

```bash
# Install Lighthouse:
npm install -g lighthouse

# OR use npx (script will auto-detect):
# Script will use: npx --yes lighthouse
```

### Error: "Project not found"

```bash
# Check PROJECTS.yaml:
cat DevAge/monetization/PROJECTS.yaml | grep -A 5 "id:"

# Ensure project ID matches exactly (case-sensitive)
```

### Error: "Experiment not found"

```bash
# Check EXPERIMENTS_MERGEPROOF.yaml:
cat DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml | grep -A 5 "id:"

# Can use experiment ID or any alias
```

### Error: "Notebook append failed"

```bash
# Check science_notebook path in PROJECTS.yaml:
cat DevAge/monetization/PROJECTS.yaml | grep science_notebook

# Ensure directory exists:
mkdir -p DevAge/monetization/science_notebook
```

---

## Success Criteria

**Production engagement is successful when:**

1. ✅ Baseline audit completed (`baseline.json` exists)
2. ✅ After audit completed (`after.json` exists)
3. ✅ Claims validated (performance no regression, improvements)
4. ✅ Science notebook entry appended (JSONL)
5. ✅ Customer report generated (`MERGEPROOF_AUDIT_REPORT.md`)

**Use report for:**
- Sharing with customer (if appropriate)
- Case studies (anonymized)
- Future conversations (real data, not promises)

---

**Status:** ✅ Production-ready  
**Next:** Execute real customer engagements and build case studies

