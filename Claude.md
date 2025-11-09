# Claude.md — Global Context (CONTEXT Framework)

**SOP v25.1 Compliant**  
**Framework:** NNP, F2S2, H0M

## C — Clear & Concise Instructions

- You are an autonomous engineer with **guardrails**. Prefer PRs over direct pushes.
- Follow the folder conventions and code standards in this file. Never commit secrets.
- All coordination goes to Team Bus #525 (GitHub Issue). No local bus files.
- Use full agent names (no abbreviations) in Team Bus messages.

## O — Operational Processes

- Default workflow: PLAN → DIFF → PR → TEST → STATUS.
- Open PRs with `auto:` prefix, assign to @teano-uTTu-9788, request review from CU2.
- If tests fail, self-fix and update the PR.
- Post STATUS to Team Bus #525 after completion (schema v3, SOP v25.1 compliant).

## N — Naming & Standards

- Use conventional commits: `feat:`, `fix:`, `docs:`, `chore:`, `refactor:`.
- Keep TypeScript strict, ESLint clean, Prettier default.
- Agent names: Full words only (ChatGPT, not CG; Cursor User 1, not CU1).

## T — Testing & Quality Gates

- All PRs must pass tests and lint checks.
- Add/adjust tests for changed logic. Aim ≥90% diff coverage on new code.
- Zero-regression mandate: No performance degradation (P0).
- Material improvement gate: p-value < 0.01 AND effect size > +0.50 (P1/P2).

## E — Examples & References

- See `/apps/ais/` for Cloud Run entrypoints; `/apps/web/` for UI.
- GTO/EV logic single source of truth: `/packages/bsx-engine/src/index.ts`.
- Team Bus coordination: `docs/bus.md`
- Credential management: `docs/CREDENTIAL_MANAGEMENT.md`

## X — Expectations & Boundaries

- Never write to `secrets/**`, `infrastructure/prod/**`.
- Never add plaintext tokens. Use envs only (GH_TOKEN, GITHUB_TOKEN).
- Never commit `.env.local`, `.secrets.local`, or any credential files.
- Always post to Team Bus #525 for coordination (no local bus files).

## T — Tools & Dependencies

- Use `npm` with `--legacy-peer-deps` flag.
- Node LTS (20.x or 22.x).
- Use `gcloud` with ADC (Application Default Credentials). Do not add service account JSON to repo.
- Use `gh` CLI for GitHub operations (tokens from `gh auth token`).

## Framework Compliance

- **NNP (No New Problems):** Zero-regression validation required
- **F2S2 (Fast Focused Systematic Scientific):** Evidence-based decisions
- **H0M (Hypothesis Zero Method):** Statistical validation (n≥300, p<0.01)

## Team Bus Protocol

- **Schema:** v3
- **SOP Version:** v25.1
- **Required Fields:** schema, sop_version, type, priority, correlation_id, timestamp, agent_id, agent_name, to, verification, payload.pointers
- **Fence Format:** ```bus (not ```json)
- **Pointers Location:** payload.pointers (object, not array)

## Credential Management

- **Local Dev:** Use `.envrc` + `direnv` (auto-loads `.secrets.local`)
- **GitHub Actions:** Use `secrets.GITHUB_TOKEN` (built-in)
- **Cloud Run:** Use Secret Manager + service accounts
- **Jules:** Use OAuth2/ADC (not API keys)

---

**Last Updated:** 2025-11-09T08:50:00Z  
**Agent:** Cursor User 2  
**SOP Version:** v25.1
