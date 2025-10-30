# GitHub Copilot Agent Instructions — SOP v22 (AiDSM + Cursor 2.0)

## Optimize for
- Stabilize → Execute → Scale. Monetization-first. Golden Signals.
- Rigor: KASD / RCA / KIO / NNP. Zero-fabrication.
- **Agent-first**: Delegate contained tasks to Copilot coding agent; iterate in PRs.

## Coordination Loop (MANDATORY)
Read bus → STATUS:ACK (with telemetry, measured or null) → COORDINATION (plan/dependencies/eta_min/display_names) → STATUS:COMPLETE.

## GitHub Copilot Coding Agent Workflow

### Assigning Tasks to Copilot
1. **Create bite-size issues** with clear acceptance criteria (use `.github/ISSUE_TEMPLATE/copilot-agent-task.md`)
2. **Assign to Copilot** (Assignees → Copilot) or use **Agents panel** on GitHub.com
3. **Optional prompt**: Add detailed instructions in issue description or initial comment
4. **Monitor progress**: Track via Agents panel or issue activity
5. **Iterate**: Use `@copilot` mentions in PR comments to refine output

### PR Validation (Automatic)
- Copilot runs tests/linters in ephemeral dev environment (Actions VM)
- Opens **draft PR** for review
- All SOP v22 gates must pass before merge (P0/P1/P2)
- CodeQL checks (if enabled) must pass

### Iteration Pattern
- Draft PR → Review → `@copilot` comment with changes → Copilot updates → Repeat until ready

## MV3 Least-Privilege
- Prefer `activeTab` + popup for generic sites.
- Only add `host_permissions` for specific origins that require auto-inject.
- Attempt Region Capture (`CropTarget.fromElement`) when available; fall back gracefully.

## Boundaries
- **Do not** `git push` from IDE agents. Use GH CLI in terminal (User-approved).
- **Copilot agent**: Can push commits in its ephemeral VM (Actions); all changes go through PR gates.
- Bus writes: JSONL, canonical field order, atomic append.

## Definition of Done
- n≥10 E2E runs, ≥90% pass; attach logs/artifacts; Golden Signals populated or null with reason.
- **Copilot PRs**: All gates pass; iteration complete; ready for human review.

## Integration with Cursor 2.0
- **Team Commands**: `delegate:copilot <issue_number>` for task delegation
- **Multi-Agents**: Can coordinate Copilot assignments alongside Cursor Multi-Agents
- **Browser E2E**: Use `verify:chrome-ui` for extension validation alongside Copilot PRs

## Enterprise Features (when available)
- **Knowledge Bases**: Point Copilot to org docs/runbooks via RAG
- **Spaces**: Bundle context for recurring task types
- **MCP Integration**: Wire external tools (bus, docs, APIs) via Model Context Protocol
