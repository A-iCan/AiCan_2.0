# H66-DEMO: Improve email template reply rate with personalization

**HID:** H66-DEMO
**Created:** 2025-11-16T14:17:56.594299
**Target Surface:** Platform

## Problem
Improve email template reply rate with personalization

## Proposed Change
Modified: aican/email_maintenance_features.py

## Files Changed
- aican/email_maintenance_features.py

## Expected Signal
- **reply_rate**: higher_is_better (tolerance: 0.0)
- **spam_rate**: lower_is_better (tolerance: 0.01)
- **cost_usd**: lower_is_better (tolerance: 0.05)

## Risk / Regression Concerns
- Regression prevention enforced through guardrails
- Statistical validation (n ≥ 30, p < 0.05)
- Zero tolerance for metric degradation

## Guardrails
- test_imports_work
- test_no_secrets_in_code

## Guardrail Owner
AiCan Platform Team (automated via CC)

---

**Status:** PENDING
**Next Step:** Run experiment with rapid_experiment_runner.py
