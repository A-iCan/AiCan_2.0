# Bounded Autonomy Sandbox — Option C

**Goal.** Safely enable automated PR creation and auto-merge for low-risk changes (docs/tests/formatting/small generated updates), with strict whitelisting and high confidence thresholds. No PATs. All actions occur as the **AiCan-Orchestrator GitHub App** with short-lived tokens.

## What this adds
- `aican/policies/autonomy_policy.py`: whitelist + thresholds + helper gates.
- `scripts/auto_merge_safe_prs.py`: evaluates a PR against policy, checks CI, merges if safe.
- `scripts/mint_installation_token.py`: mints App installation token inside Actions.
- `.github/workflows/autonomy_sandbox.yml`: runs on PR events and via cron (every 15m).

## How it works
1. Agents (or the Bridge) create PRs. Ideally, PR body includes:
   ```
   <!--AGENT_META-->{"confidence":0.98,"lines_changed":45}<!--/AGENT_META-->
   ```
2. The Action mints a short-lived App token, evaluates the PR:
   - changed files must all be in whitelisted paths,
   - thresholds must pass (`confidence >= 0.95`, `lines_changed <= 200`),
   - all checks/CI must be green.
3. If all gates pass, the Action **merges the PR automatically** (squash).

## Configure
1. **Install** AiCan-Orchestrator App on this repo (Settings → Installations).
2. **Secrets** (repo → Settings → Secrets and variables → Actions):
   - `ORCHESTRATOR_APP_ID`
   - `ORCHESTRATOR_PRIVATE_KEY` (full PEM)
3. Optional: tweak whitelist/thresholds in `aican/policies/autonomy_policy.py`.

## Test plan (SVC)
1. Open a PR changing only `docs/` with ≤ 40 changed lines; omit meta the first time.
2. Wait for checks; verify the Action auto-merges it.
3. Add AGENT_META in later runs to raise/signal confidence when appropriate.

## Governance
- Forbidden prefixes include infra/workflows/secrets; these never auto-merge.
- Everything is auditable as the App identity. Human review remains for risky paths.

## Security considerations
- The workflow only runs with GitHub App installation tokens (short-lived, scoped)
- No Personal Access Tokens (PATs) are used
- Forbidden paths include `.github/workflows/` to prevent workflow manipulation
- All auto-merge actions are auditable in the PR history
- Whitelisted paths are limited to low-risk areas (docs, tests, scripts)

## Monitoring and observability
- All auto-merge attempts are logged in workflow runs
- Failed merge attempts include reason (policy block, checks not green, author restriction)
- PR comments can be added for transparency (future enhancement)

## Future enhancements
- Add PR comment notifications when auto-merge is blocked
- Integrate with existing approval workflows
- Add metrics/telemetry for auto-merge success rate
- Support for custom policy configuration via YAML
