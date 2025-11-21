# Experiment Logging – MergeProof & Monetization

This folder contains **append-only logs** for experiments related to MergeProof and monetization.

## Principles

- No hidden agent state – **all metrics must be reproducible** from these files.
- No schema drift – we keep fixed column sets per experiment.
- No "experiments" sold to customers – we **run experiments internally first**, then only advertise claims backed by data.

## Experiments

We track three core experiment families:

1. `internal_ci` – MergeProof + Scientific Gate on our own PRs  
2. `pilot_customer` – MergeProof pilot customers (friendly / early adopters)  
3. `outbound_funnel` – External outreach (email / LinkedIn / etc.)

These are logged via `log_experiment_event.py` and analyzed via `analyze_experiments.py`.

---

## Files

- `mergeproof_internal_trial.csv` – one row per PR we evaluate internally.
- `mergeproof_pilot_customers.csv` – one row per customer / trial.
- `outbound_funnel_events.csv` – one row per outbound touch.

All files are **append-only**. Do not hand-edit previous rows; if you need to correct, append a new row with a `notes` explanation.

---

## Usage

### Log an internal PR (internal_ci)

```bash
python DevAge/monetization/experiments/log_experiment_event.py internal_ci \
  --file DevAge/monetization/experiments/mergeproof_internal_trial.csv \
  repo=A-iCan/AiCan_2.0 \
  pr_number=1234 \
  branch=feature/mergeproof-gate \
  arm=mergeproof+gate \
  author=teano \
  created_at=2025-11-20T02:15:00Z \
  first_review_started_at=2025-11-20T04:00:00Z \
  first_approval_at=2025-11-20T05:15:00Z \
  merged_at=2025-11-20T06:00:00Z \
  comment_count=5 \
  change_request_count=1 \
  lines_added=350 \
  lines_deleted=120 \
  incident_within_14d=false \
  incident_type=none \
  incident_notes="" \
  mergeproof_used=true \
  mergeproof_version=v0.1.0 \
  gate_status=pass \
  notes="First PR with MergeProof gating"
```

The script will compute `review_duration_hours`, `queue_duration_hours`, and `merge_duration_hours`.

### Log a pilot customer (pilot_customer)

```bash
python DevAge/monetization/experiments/log_experiment_event.py pilot_customer \
  --file DevAge/monetization/experiments/mergeproof_pilot_customers.csv \
  customer_id=acme-001 \
  company_name="Acme Corp" \
  contact_name="Jane Doe" \
  contact_email=jane@acme.com \
  segment=startup \
  source=warm_intro \
  trial_plan=pro \
  trial_start_date=2025-11-25 \
  trial_end_date=2025-12-09 \
  seats_committed=5 \
  sdk_used=true \
  api_calls_total=1200 \
  projects_onboarded=3 \
  decision_outcome=closed_won \
  acv_usd=1500 \
  reason_lost="" \
  will_revisit_in_months=0 \
  notes="Internal friend pilot"
```

### Log an outbound touch (outbound_funnel)

```bash
python DevAge/monetization/experiments/log_experiment_event.py outbound_funnel \
  --file DevAge/monetization/experiments/outbound_funnel_events.csv \
  campaign_id=mp-beta-01 \
  prospect_id=lead-0001 \
  company_name="Bright SaaS" \
  contact_name="Alex Kim" \
  contact_email_or_handle=alex@brightsaas.io \
  channel=email \
  touch_number=1 \
  template_id=case-study-internal-ci \
  subject_or_hook="We used this gate to reduce regressions in our own repo" \
  call_to_action="15-min call to review your CI" \
  response_type=positive \
  meeting_booked=true \
  meeting_date=2025-11-23T17:00:00Z \
  deal_stage=qualified \
  deal_size_estimate_usd=1500 \
  actual_deal_size_usd=0 \
  outcome_notes="Booked intro, pending call"
```

### Analyze results

```bash
python DevAge/monetization/experiments/analyze_experiments.py
```

This prints basic statistics to stdout (conversion rates, average review times by arm, etc.).

---

