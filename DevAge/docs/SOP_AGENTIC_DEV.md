# SOP — Agentic Development with Claude Code (Schema v3, Bus-Coordinated)

## 0) Scope & Roles

- **Human Tech Lead:** Orchestrates agents; approves merges; posts bus ACK/STATUS using schema "v3".

- **Claude Code (CLI):** Primary agent runner acting on repo (read/write, run, commit).

- **Optional IDE Agent (Cline):** GUI front-end; MUST honor CLAUDE.md; MAY route actions through the CLI.

## 1) Setup (one-time per dev box)

1. Install CLI: `npm install -g @anthropic-ai/claude-code`

2. Keys:

   - `export ANTHROPIC_API_KEY=***`

   - (Optional) extend timeouts for long tasks: `export API_TIMEOUT_MS=600000`

3. VS Code users (optional): Install **Cline**; configure model/provider. If using Pro/Max subscription, route via CLI when possible to control cost.

   - See `docs/CLINE_CONFIGURATION.md` for detailed Cline setup
   - See `docs/CURSOR_CONFIGURATION.md` for Cursor IDE setup
   - Repository includes `.cursorrules` and `.vscode/settings.json` with pre-configured guardrails

## 2) Repo Preparation (once per repo)

1. Place **CLAUDE.md** at repo root (see template below).

2. Ensure guardrails in CI:

   - `scripts/pre-commit-approval-check.sh` enforces approvals.

   - CI runs tests/linters; rejects broad `except Exception:` patterns.

3. Create a "commands" section in CLAUDE.md listing canonical tasks (`npm run test`, `poetry run pytest`, etc.).

## 3) Working Model (Best-of-N + Parallelization)

1. **Best-of-N**: For non-trivial features, instruct the agent to propose N variants, evaluate, and select.

2. **Parallel worktrees**: Use `git worktree` to farm sub-tasks to separate branches. Each branch == a "subagent task".

3. **Human-in-the-loop gates**:

   - No commit to main without tests + lint + approval.

   - No shell execution beyond allowlist commands in CLAUDE.md.

## 4) Bus-Coordinated Execution (schema v3)

1. **Read bus** on Issue #525. Respond to any `to:@CG` items with **ACK** blocks:

   ```json
   {
     "schema":"v3","type":"ACK","priority":"P2",
     "correlation_id":"<uuid4>","idempotency_key":"ack-<short>",
     "pointers":["https://github.com/A-iCan/AiCan_2.0/issues/525"]
   }
   ```

2. **Trigger dispatch** to workflow (repository_dispatch → coordination-dispatch.yml) with pointers ONLY.

3. **Execute DIRECTIVE** if present. Keep the same `correlation_id`.

4. **STATUS/RESULT** back to #525:

   ```json
   {
     "schema":"v3","type":"STATUS","priority":"P2",
     "correlation_id":"<same-corr-id>","idempotency_key":"status-<short>",
     "pointers":[
       "https://github.com/A-iCan/AiCan_2.0/issues/525",
       "https://github.com/A-iCan/AiCan_2.0/actions?query=workflow%3Acoordination-dispatch"
     ],
     "state":"ok|blocked|error","note":"short human note"
   }
   ```

## 5) Guardrails & Safety

* **Never** exfiltrate secrets; agents may read files — keep `.env` out of scope or masked.

* **Ban broad exception handling**: use specific exceptions only.

* **Ban phantom deps**: enforce explicit stack in CLAUDE.md; CI rejects unexpected imports/libraries.

## 6) Quality & Testing

* Every change includes unit tests in `/tests`.

* Required commands (FastAPI/Python example):

  * `poetry run pytest -q`

  * `poetry run ruff .`

  * `poetry run black .`

* "Fix process before code": If outputs degrade, improve CLAUDE.md and commands list first.

## 7) Incident Handling

* If dispatch fails, post `STATUS` with `state:"blocked"` and pointers to logs.

* If agent output violates guardrails, roll back branch, tighten CLAUDE.md, and re-run Best-of-N with stricter rubric.

