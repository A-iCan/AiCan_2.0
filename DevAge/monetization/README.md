# MergeProof Monetization Engine

**Single Source of Truth** for MergeProof revenue experiments and daily planning.

---

## 🚀 Quick Start

### Daily Monetization Sprint

```bash
# Run the monetization sprint engine
python scripts/monetization_sprint.py

# Or use the daily wrapper
./scripts/mergeproof_daily.sh
```

This generates:
- `_generated/monetization_plan_*.json` - Ranked experiments by EV/hour
- `_generated/monetization_log_*.csv` - CSV template for logging results

---

## 📊 Reading the Plan

### View Top P0 Tasks

```bash
cat DevAge/monetization/_generated/monetization_plan_*.json | \
  jq -r '.experiments_ranked[] | "[\(.channel)] EV: $\(.ev_per_hour)/hr | Revenue: $\(.expected_revenue)"'
```

### Example Output

```
[LinkedIn DMs – warm] EV: $720.0/hr | Revenue: $1080.0
[Hacker News – Show HN] EV: $567.0/hr | Revenue: $1134.0
[Email – warm leads] EV: $500.0/hr | Revenue: $1000.0
```

---

## 📝 Logging Results

### CSV Log Template

After executing experiments, log results in:
- `_generated/monetization_log_*.csv`

**Required fields:**
- `date` - Execution date
- `experiment_id` - Experiment ID (e.g., `LINKEDIN_DMS`)
- `channel` - Channel name
- `time_spent_hours` - Actual time spent
- `leads_contacted` - Number of leads contacted
- `responses_received` - Number of responses
- `calls_booked` - Number of calls booked
- `deals_closed` - Number of deals closed
- `revenue_realized` - Actual revenue ($)
- `notes` - Any additional notes

---

## 🔄 Updating Probabilities

### Automatic Updates (After n≥30 Samples)

```bash
# Run measurement tracker
python scripts/measure_monetization_experiments.py
```

This will:
1. Load all CSV logs
2. Calculate actual conversion rates
3. Update `EXPERIMENTS_MERGEPROOF.yaml` with validated probabilities (n≥30)
4. Re-run `monetization_sprint.py` to get updated rankings

### Manual Updates

Edit `EXPERIMENTS_MERGEPROOF.yaml` directly:

```yaml
experiments:
  - id: LINKEDIN_DMS
    prob_lead_to_call: 0.25  # Update based on actual data
    prob_call_to_deal: 0.25  # Update based on actual data
```

**⚠️ Scientific Note:** Current probabilities are optimistic (2-3× industry average). Use conservative estimates until n≥30 samples collected. See [`SCIENTIFIC_VALIDATION_REPORT.md`](SCIENTIFIC_VALIDATION_REPORT.md).

---

## 📋 Experiment Configuration

### File: `EXPERIMENTS_MERGEPROOF.yaml`

**Structure:**
```yaml
mergeproof:
  avg_deal_revenue: 1200  # Default deal revenue

experiments:
  - id: EXPERIMENT_ID
    channel: "Channel Name"
    description: "Experiment description"
    time_cost_hours: 2.0
    expected_leads: 6
    prob_lead_to_call: 0.35  # Probability lead → call
    prob_call_to_deal: 0.45  # Probability call → deal
    avg_deal_revenue: 1200    # Revenue per deal
```

**Required Fields:**
- `id` - Unique experiment identifier
- `channel` - Channel name
- `description` - Experiment description
- `time_cost_hours` - Time investment (hours)
- `expected_leads` - Expected number of leads
- `prob_lead_to_call` - Probability (0-1)
- `prob_call_to_deal` - Probability (0-1)
- `avg_deal_revenue` - Revenue per deal ($)

---

## 🔬 Scientific Method

### n≥30 Rule

**Statistical validity requires n≥30 samples per experiment.**

The measurement tracker (`scripts/measure_monetization_experiments.py`) will:
- Calculate actual conversion rates from CSV logs
- Only update probabilities after n≥30 samples
- Provide warnings for experiments with n<30

### Hypothesis Testing

After collecting n≥30 samples:
- H0: Actual conversion rates = assumed probabilities
- H1: Actual conversion rates ≠ assumed probabilities
- α = 0.05

If H0 rejected: Update probabilities, re-forecast  
If H0 accepted: Continue with current probabilities

---

## 📊 Current Experiments

| Experiment | Channel | EV/Hour | Status |
|------------|---------|---------|--------|
| LINKEDIN_DMS | LinkedIn DMs – warm | $720/hr | ⚠️ Optimistic probabilities |
| HN_SHOW_MERGEPROOF | Hacker News – Show HN | $567/hr | ✅ More realistic |
| WARM_EMAIL | Email – warm leads | $500/hr | ⚠️ Optimistic probabilities |

**Note:** Rankings may shift with realistic probabilities (see `SCIENTIFIC_VALIDATION_REPORT.md`).

---

## 🛡️ Guardrails

### CI Validation

The Scientific Gate workflow automatically validates:
- YAML structure
- Required fields
- Numeric ranges (probabilities 0-1, non-negative values)

**Run manually:**
```bash
python scripts/check_monetization_config.py
```

---

## 📚 Related Files

- `SCIENTIFIC_VALIDATION_REPORT.md` - Adversarial analysis of probabilities
- `EXPERIMENTS_MERGEPROOF.yaml` - Experiment configuration
- `scripts/monetization_sprint.py` - Sprint engine
- `scripts/measure_monetization_experiments.py` - Measurement tracker
- `scripts/mergeproof_daily.sh` - Daily wrapper

---

## 🎯 Daily Operating Loop

1. **Run sprint engine:**
   ```bash
   python scripts/monetization_sprint.py
   ```

2. **Choose 1-3 top EV/hour experiments**

3. **Block off time and execute outreach**

4. **Log results in CSV**

5. **Run measurement tracker** (after n≥30 samples)

6. **Re-run sprint engine** to get updated rankings

---

**Last Updated:** 2025-11-18  
**Owner:** @nguythe  
**Status:** Monetization-First Regime (Crisis Mode)
