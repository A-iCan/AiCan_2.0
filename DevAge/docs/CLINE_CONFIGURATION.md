# Cline Configuration Guide

This guide configures Cline (VS Code/JetBrains agentic extension) to work with our repository's `CLAUDE.md` rules and bus coordination protocol.

## Setup Steps

1. **Install Cline** in your IDE (VS Code or JetBrains)
2. **Point Cline to CLAUDE.md** as the project context file
3. **Configure command allowlist** (see below)
4. **Enable interactive approvals** for file edits and command execution
5. **Work in branches/worktrees** for agentic tasks

## Cline Settings (VS Code)

Add to `.vscode/settings.json` or your user settings:

```json
{
  "cline.commandAllowlist": [
    "poetry run pytest -q",
    "poetry run ruff .",
    "poetry run black .",
    "npm test -s",
    "npm run build -s",
    "bash scripts/pre-commit-approval-check.sh",
    "gh issue comment",
    "gh api"
  ],
  "cline.commandDenylist": [
    "rm -rf",
    "sudo",
    "chmod +x",
    "curl.*-X.*DELETE",
    "git push --force",
    "git reset --hard"
  ],
  "cline.contextFiles": [
    "CLAUDE.md",
    "docs/SOP_AGENTIC_DEV.md"
  ],
  "cline.requireApproval": true,
  "cline.showPlan": true,
  "cline.showDiff": true,
  "cline.autoCommit": false,
  "cline.branchPrefix": "feat/cline-",
  "cline.commitMessageFormat": "conventional"
}
```

## Cline Settings (JetBrains)

Create `.idea/cline.xml` or configure via Cline plugin settings:

```xml
<component name="ClineSettings">
  <option name="commandAllowlist">
    <list>
      <option value="poetry run pytest -q" />
      <option value="poetry run ruff ." />
      <option value="poetry run black ." />
      <option value="npm test -s" />
      <option value="npm run build -s" />
      <option value="bash scripts/pre-commit-approval-check.sh" />
      <option value="gh issue comment" />
      <option value="gh api" />
    </list>
  </option>
  <option name="requireApproval" value="true" />
  <option name="showPlan" value="true" />
  <option name="showDiff" value="true" />
  <option name="autoCommit" value="false" />
  <option name="branchPrefix" value="feat/cline-" />
</component>
```

## Command Allowlist Rationale

**Allowed Commands:**
- `poetry run pytest -q` — Run tests (Python)
- `poetry run ruff .` — Lint (Python)
- `poetry run black .` — Format (Python)
- `npm test -s` — Run tests (Node)
- `npm run build -s` — Build (Node)
- `bash scripts/pre-commit-approval-check.sh` — Security check
- `gh issue comment` — Post to Team Bus #525
- `gh api` — Trigger repository_dispatch

**Blocked Patterns:**
- Destructive operations (`rm -rf`, `sudo`, force pushes)
- Arbitrary shell execution
- Secret access (`.env`, credential files)
- Direct commits to `main` branch

## Workflow Integration

1. **Create feature branch:** `git checkout -b feat/cline-<task>`
2. **Chat task to Cline:** "Add healthcheck endpoint + tests"
3. **Review plan & diff:** Cline shows proposed changes
4. **Approve execution:** Cline runs allowlisted commands
5. **Verify tests pass:** `poetry run pytest -q`
6. **Create PR:** Follow conventional commit format
7. **Post STATUS to Team Bus:** Use `gh issue comment 525`

## Guardrails

- **No broad exceptions:** Cline must catch specific exceptions only
- **No phantom deps:** Only use declared libraries
- **Diff-first workflow:** Always preview before applying
- **Branch discipline:** Never commit directly to `main`
- **Secrets protection:** Never approve commands that read `.env` or credential files

## Best-of-N Pattern

For complex tasks, instruct Cline to:
1. Generate N candidate solutions
2. Evaluate each against criteria
3. Select best option with rationale
4. Apply selected solution

Example prompt: "Generate 3 approaches to implement X. Compare them on: performance, maintainability, test coverage. Select best and implement."

## Parallelization

Use `git worktree` for parallel Cline tasks:

```bash
git worktree add ../repo-task1 feat/task1
git worktree add ../repo-task2 feat/task2
```

Each worktree = isolated Cline task. Merge back via PRs.

---

**Reference:** See `CLAUDE.md` for full rules and `docs/SOP_AGENTIC_DEV.md` for SOP details.

