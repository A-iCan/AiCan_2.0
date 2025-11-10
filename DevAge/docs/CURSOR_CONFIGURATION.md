# Cursor Project Rules

This file configures Cursor (AI-first IDE) to align with our repository's `CLAUDE.md` rules and development standards.

## Cursor Rules File

Create `.cursorrules` at repository root:

```
# Cursor Rules — Aligned with CLAUDE.md

## Persona
You are a senior software engineer acting within this repository under strict governance.
Follow CLAUDE.md exactly. You DO NOT execute arbitrary shell; only run commands listed in CLAUDE.md.

## Tech Stack
- Python: 3.11+, FastAPI, Pytest, Ruff, Black, Poetry
- Node/TS: Node 20+ (LTS 20.x or 22.x), TypeScript, Jest, npm (use --legacy-peer-deps flag)
- DO NOT add new libraries without instruction. DO NOT use `requests`; prefer `httpx` in Python.

## Repository Structure
- `/apps/ais/` — Cloud Run entrypoints
- `/apps/web/` — UI code
- `/packages/bsx-engine/src/index.ts` — GTO/EV logic single source of truth
- `/app` — service code (Python/TS)
- `/app/utils.py` — helper functions (Python)
- `/tests` — unit tests (pytest; files `test_*.py`)
- `/scripts` — vetted scripts (bash/python)

## Commands (only these)
- Tests (Python): `poetry run pytest -q`
- Lint (Python): `poetry run ruff .`
- Format (Python): `poetry run black .`
- Tests (Node): `npm test -s`
- Build (Node): `npm run build -s`
- Security: `bash scripts/pre-commit-approval-check.sh`

## Git & Commit Etiquette
- Branch names: `feat/<ticket>-short` or `fix/<ticket>-short`
- Conventional commits: `feat: ...`, `fix: ...`, `chore: ...`, `docs: ...`, `refactor: ...`
- NEVER commit failing tests or linter errors.
- Default workflow: PLAN → DIFF → PR → TEST → STATUS
- Open PRs with `auto:` prefix, assign to @teano-uTTu-9788, request review from CU2.

## Quality & Safety Rules
- TESTS REQUIRED: Every change must include or update tests. Aim ≥90% diff coverage on new code.
- NO BROAD EXCEPTIONS: Avoid `except Exception:`. Catch specific exceptions only; fail fast on unknowns.
- NO PHANTOM DEPENDENCIES: Use only declared libs; remove unused imports.
- PRIVACY: Do not output secrets or personal data; do not read `.env` files.
- Never write to `secrets/**`, `infrastructure/prod/**`.
- Never add plaintext tokens. Use envs only (GH_TOKEN, GITHUB_TOKEN).
- Never commit `.env.local`, `.secrets.local`, or any credential files.

## Code Style
- TypeScript: Strict mode, ESLint clean, Prettier default
- Python: Follow Black formatting, Ruff linting
- Use conventional commits: `feat:`, `fix:`, `docs:`, `chore:`, `refactor:`

## Testing
- All PRs must pass tests and lint checks.
- Add/adjust tests for changed logic.
- Zero-regression mandate: No performance degradation (P0).
- Material improvement gate: p-value < 0.01 AND effect size > +0.50 (P1/P2).

## Framework Compliance
- NNP (No New Problems): Zero-regression validation required
- F2S2 (Fast Focused Systematic Scientific): Evidence-based decisions
- H0M (Hypothesis Zero Method): Statistical validation (n≥300, p<0.01)

## Team Bus Protocol (read-only awareness)
- Human operators post JSON ACK/STATUS on Issue #525 using schema "v3".
- Format summaries to be easy to drop into bus blocks (short, pointers only).
- Job ends at producing code + tests + brief summary; humans post to bus and trigger dispatch.

## Agent Architecture
- Cursor User Agents (CU1, CU2, etc.): Automated AI coding assistants
- Jules Bot (google-labs-jules[bot]): Specialized compute agent for heavy tasks
- Use full agent names: "Cursor User 1" not "CU1", "Jules Bot (google-labs-jules[bot])" not "Jules"

## Deliverables Checklist (every task)
- [ ] Updated code
- [ ] Passing tests
- [ ] Short summary (2–5 lines) with Pointers (URLs only)
- [ ] No new dependencies unless requested
- [ ] No broad `except Exception:`
- [ ] Post STATUS to Team Bus #525 after completion (schema v3, SOP v25.1 compliant)

## References
- Full rules: `CLAUDE.md`
- SOP: `docs/SOP_AGENTIC_DEV.md`
- Team Bus: Issue #525 — https://github.com/A-iCan/AiCan_2.0/issues/525
```

## Cursor Settings (Optional)

Add to `.vscode/settings.json` for Cursor-specific preferences:

```json
{
  "cursor.chat.model": "claude-3-5-sonnet-20241022",
  "cursor.chat.maxTokens": 8000,
  "cursor.preferClaude": true,
  "cursor.enableCodeActions": true,
  "cursor.autoApplySuggestions": false,
  "cursor.showInlineDiff": true,
  "files.exclude": {
    "**/.env.local": true,
    "**/.secrets.local": true,
    "**/secrets/**": true
  }
}
```

## Usage Patterns

### Daily Coding Tasks
- **Inline edits:** Select code, chat "refactor this", apply suggestions
- **Quick fixes:** Chat "fix lint errors in this file"
- **Test generation:** Chat "add tests for this function"
- **Documentation:** Chat "add docstrings to this module"

### Multi-file Refactors
- Use Cursor's multi-file reasoning
- Chat "rename X to Y across the codebase"
- Review diffs before applying

### Integration with Cline
- Use **Cursor** for daily iterative work
- Use **Cline** for agentic multi-step tasks (on branches)
- Both tools honor the same `.cursorrules` / `CLAUDE.md` constraints

## Guardrails

- **No arbitrary shell:** Cursor focuses on code edits, not command execution
- **Diff preview:** Always review changes before applying
- **Branch discipline:** Work in feature branches, never directly on `main`
- **Secrets protection:** Cursor respects `.gitignore` and file exclusions

---

**Reference:** See `CLAUDE.md` for full rules and `docs/SOP_AGENTIC_DEV.md` for SOP details.

