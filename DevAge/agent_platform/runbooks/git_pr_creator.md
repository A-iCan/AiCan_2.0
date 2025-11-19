# GitHub PR Creator Runbook

## Summary
The Git PR Creator agent automates generation of pull request descriptions by summarizing git diffs and applying MergeProof testing checklists.

## Health Checks
1. `python -m py_compile DevAge/aican/agents/git_pr_creator.py`
2. `python scripts/agent_platform_validate.py --manifests-dir DevAge/agent_platform/manifests`

## Common Issues
- **Missing GitHub CLI**: Ensure `gh` is authenticated prior to execution.
- **Insufficient context**: Provide branch summaries via orchestrator inputs.

## Escalation
Ping `#mergeproof-dev` with correlation_id from orchestrator logs if the agent fails validation.
