# Copilot Instructions — SOP v13 (AiDSM)

## Optimize for
- Stabilize → Execute → Scale. Monetization-first. Golden Signals.
- Rigor: KASD / RCA / KIO / NNP. Zero-fabrication.

## Coordination Loop (MANDATORY)
Read bus → STATUS:ACK (with telemetry, measured or null) → COORDINATION (plan/dependencies/eta_min/display_names) → STATUS:COMPLETE.

## MV3 Least-Privilege
- Prefer `activeTab` + popup for generic sites.
- Only add `host_permissions` for specific origins that require auto-inject.
- Attempt Region Capture (`CropTarget.fromElement`) when available; fall back gracefully.

## Boundaries
- **Do not** `git push` from IDE agents. Use GH CLI in terminal (User-approved).
- Bus writes: JSONL, canonical field order, atomic append.

## Definition of Done
- n≥10 E2E runs, ≥90% pass; attach logs/artifacts; Golden Signals populated or null with reason.
