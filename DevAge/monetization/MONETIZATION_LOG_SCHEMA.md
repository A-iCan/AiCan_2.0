# Monetization Log Schema

**Purpose:** Structured logging for all outbound campaigns and client interactions in MergeProof pilot service.

**File Pattern:** `DevAge/monetization/monetization_log_YYYYMM.csv`

## CSV Schema

```csv
ts,experiment_id,lead_id,channel,stage,revenue,time_spent_hours,notes
```

### Field Definitions

- **ts** (ISO 8601): Timestamp of the event (e.g., `2025-11-21T08:31:16Z`)
- **experiment_id** (string): Experiment identifier from `EXPERIMENTS_MERGEPROOF.yaml` (e.g., `mp_ci_starter_399_email_cto`)
- **lead_id** (string): Unique identifier for the lead/contact (email or UUID)
- **channel** (enum): `email`, `linkedin`, `call`, `meeting`, `referral`, `other`
- **stage** (enum): See stage enum below
- **revenue** (float): USD revenue for this event (0.0 if not applicable)
- **time_spent_hours** (float): Hours spent on this interaction
- **notes** (string): Free-form notes (CSV-escaped)

## Stage Enum

**Allowed values (ordered by funnel progression):**

1. **`outbound_sent`**: Initial outbound message sent (email, LinkedIn DM, etc.)
2. **`delivered`**: Message confirmed delivered (not bounced)
3. **`bounced`**: Message bounced (invalid address, etc.)
4. **`opened`**: Email opened (if tracking available)
5. **`clicked`**: Link clicked (if tracking available)
6. **`replied`**: Lead replied to outbound message
7. **`booked_call`**: Call/meeting booked (calendar link clicked, etc.)
8. **`completed_call`**: Call/meeting actually completed
9. **`qualified`**: Lead qualified (meets ICP criteria)
10. **`proposal_sent`**: Proposal/quote sent to lead
11. **`proposal_reviewed`**: Lead confirmed they reviewed proposal
12. **`negotiating`**: Pricing/terms negotiation in progress
13. **`deal_closed`**: Deal closed, contract signed
14. **`audit_delivered`**: Audit sprint delivered to client
15. **`payment_received`**: Payment received for closed deal
16. **`lost`**: Lead explicitly declined or went cold
17. **`nurture`**: Lead moved to nurture sequence (not ready now)

**Validation Rules:**
- Stage must be one of the allowed enum values
- Stage progression should be logical (e.g., cannot go from `outbound_sent` directly to `deal_closed` without intermediate stages)
- Multiple rows per `lead_id` are allowed (one per stage transition)

## Example Entries

```csv
ts,experiment_id,lead_id,channel,stage,revenue,time_spent_hours,notes
2025-11-21T08:31:16Z,mp_ci_starter_399_email_cto,elaine@linear.app,email,outbound_sent,0.0,0.0,First batch: Linear - Design Systems Lead
2025-11-21T08:31:20Z,mp_ci_starter_399_email_cto,elaine@linear.app,email,delivered,0.0,0.0,Delivery confirmed
2025-11-21T09:15:00Z,mp_ci_starter_399_email_cto,elaine@linear.app,email,replied,0.0,0.1,Interested in 30-min call
2025-11-21T09:30:00Z,mp_ci_starter_399_email_cto,elaine@linear.app,email,booked_call,0.0,0.0,Calendar link clicked
2025-11-21T10:00:00Z,mp_ci_starter_399_email_cto,elaine@linear.app,call,completed_call,0.0,0.5,Call completed - qualified
2025-11-21T11:00:00Z,mp_ci_starter_399_email_cto,elaine@linear.app,email,proposal_sent,0.0,0.2,Proposal sent for $399 CI audit sprint
2025-11-21T14:00:00Z,mp_ci_starter_399_email_cto,elaine@linear.app,email,deal_closed,399.0,0.0,Contract signed
2025-11-21T15:00:00Z,mp_ci_starter_399_email_cto,elaine@linear.app,email,payment_received,399.0,0.0,Payment received via Stripe
```

## Integration with Validation Reports

Each validation report YAML (`VALIDATION_REPORT_<experiment_id>_YYYY-MM-DD.yaml`) should aggregate data from the monetization log for the corresponding `experiment_id` and date range.

**Aggregation Example:**
- Count `outbound_sent` → `counts.sent`
- Count `delivered` → `counts.delivered`
- Count `bounced` → `counts.bounced`
- Count `replied` → `counts.replies`
- Count `booked_call` → `counts.booked_calls`
- Count `completed_call` → `counts.completed_calls`
- Sum `revenue` where `stage=deal_closed` → `revenue.gross_revenue`
- Sum `time_spent_hours` → `time_spent.total_hours`

## Maintenance

- This schema is versioned and should be referenced in `EXPERIMENTS_MERGEPROOF.yaml` metadata
- Any changes to stage enum require updating this document and validation scripts
- CSV files should be validated before commit (future: automated validation in CI)
