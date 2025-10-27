# Quarantined Workflows

These workflows were moved out of the active CI path to prevent cascade failures
blocking the v22 rollout.

Policy:
- Keep only v22 guardrails + Pages publisher active:
  - .github/workflows/adversarial-assessment-gate.yml
  - .github/workflows/sop-v22-conformance.yml
  - .github/workflows/vap-run-and-log.yml
  - .github/workflows/publish-bus.yml (if present)
- Reintroduce legacy workflows one-by-one with explicit justification and owners.

