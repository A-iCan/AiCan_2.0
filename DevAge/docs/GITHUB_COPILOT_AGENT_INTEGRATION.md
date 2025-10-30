# GitHub Copilot Agent Integration with SOP v22/v23

**Date**: 2025-10-29  
**Status**: ✅ Integrated (Issue Template + PR Gate + Team Commands + MCP Guide)

---

## Overview

**GitHub Copilot coding agent** workflows are integrated with **SOP v22/v23** and **MergeProof** to enable autonomous task execution on GitHub.com, all PR-gated.

**Key Features**:
- **Copilot coding agent** - Assign issues, get draft PRs back (ephemeral VM)
- **Agents panel** - Mission control on GitHub.com for ad-hoc delegation
- **Copilot Chat** - Across GitHub.com, IDEs, MCP, Raycast
- **Enterprise features** - Knowledge Bases (RAG), Spaces (context), org-wide controls

**Current State**: AiCan Organization has Enterprise Trial (limitations vs paid).

---

## Workflows Integrated

### 1. Assign Issues to Copilot

**Template**: `.github/ISSUE_TEMPLATE/copilot-agent-task.md`

**Usage**:
1. Create issue using Copilot Agent Task template
2. Fill in: Task description, acceptance criteria, constraints, testing requirements
3. Assign to **Copilot** (Assignees → Copilot)
4. Optional: Add detailed instructions in issue body or initial comment

**Example**:
```
Title: [COPILOT] Fix extension 413 error with chunked streaming
Labels: copilot-agent, agent-first
Assign: Copilot
Body: Use streaming upload to avoid 413. Test with 10MB payload. Run MergeProof gates.
```

**Outcome**: Copilot spins ephemeral dev environment, runs tests, opens draft PR.

---

### 2. Agents Panel (Ad-Hoc Delegation)

**Purpose**: Delegate tasks without creating issues (quick wins).

**Access**: GitHub.com → Open Agents panel → Describe task → Delegate

**Team Command**: `copilot:panel <task_description> [repo] [branch]`

**Use Cases**:
- Quick fixes (<30min)
- Exploratory tasks
- Documentation updates
- Ad-hoc debugging

**Outcome**: Copilot creates draft PR when ready.

---

### 3. PR Validation & Iteration

**Automatic Checks** (in Copilot's ephemeral VM):
- Tests/linters run automatically
- CodeQL checks (if enabled)
- SOP v22 gates (P0/P1/P2)

**PR Template Updated**: `.github/PULL_REQUEST_TEMPLATE.md` includes Copilot agent section

**Iteration**:
1. Review draft PR
2. Comment: `@copilot please add error handling here`
3. Copilot updates PR
4. Repeat until all gates pass
5. Squash-merge

---

### 4. MCP Integration (Advanced Tools)

**Purpose**: Wire external tools (bus, docs, APIs) so Copilot can use them during sessions.

**Setup**: Expose tools via Model Context Protocol (MCP)

**Examples**:
- Bus coordination (read/write messages)
- Documentation lookups (SOP, runbooks)
- Internal APIs (deployment, monitoring)

**Guide**: See `docs/MCP_INTEGRATION_GUIDE.md` (coming soon)

---

### 5. Enterprise Features (When Available)

#### Knowledge Bases (RAG)
- Point Copilot to org docs/runbooks
- Keep versioned, permissioned, updated
- Use for context-aware code generation

#### Spaces
- Bundle context for recurring task types
- Example: "Extension E2E test" space includes test patterns, browser config, validation rules

#### Org-Wide Controls
- Model policy management (avoid surprise deprecations)
- Usage tracking and governance
- Admin controls for seat assignment

**Requirement**: Enterprise subscription (beyond trial)

---

## Team Commands Added

**Location**: `.cursor/commands/*.cursor.md`

**Commands**:
1. **`delegate:copilot`** - Assign issue to Copilot coding agent
2. **`copilot:panel`** - Access Agents panel for ad-hoc delegation

**Usage**: Reference in Cursor Composer or via `@commands`

---

## PR Gate Integration

**Workflow**: `.github/workflows/cursor-pr-gate.yml` (already handles `from:cursor`)

**For Copilot PRs**:
- Copilot agent runs checks in its VM
- PR shows Copilot agent badge
- All SOP v22 gates must pass
- Iteration via `@copilot` comments

**Merge Criteria**: Same as any PR (all gates pass + human review)

---

## Current Limitations (Trial)

**Enterprise Trial Includes**:
- ✅ Copilot Business (not Enterprise)
- ✅ Advanced Security
- ✅ Basic agent features

**Not Included** (requires Enterprise subscription):
- ❌ Knowledge Bases (RAG)
- ❌ Spaces (context bundling)
- ❌ Full org-wide governance
- ❌ All Enterprise agent features

**Action**: Evaluate with Business tier; upgrade to Enterprise if Knowledge Bases/Spaces needed.

---

## Quick Enablement Checklist

### For Org Owner:
- [x] Issue template created (`.github/ISSUE_TEMPLATE/copilot-agent-task.md`)
- [x] PR template updated (Copilot agent section)
- [x] Team Commands added (delegate-copilot, copilot-panel)
- [ ] Start Copilot Business trial (if not active)
- [ ] Assign Copilot seats to team members
- [ ] Enable Copilot coding agent on target repos
- [ ] Add repo custom instructions (SOP, style guide)
- [ ] Pilot Agents panel on real backlog item

### For Developers:
- [ ] Install Copilot extension (IDE)
- [ ] Access Agents panel on GitHub.com
- [ ] Try delegating one task via issue assignment
- [ ] Iterate on draft PR with `@copilot` comments

---

## Acceptance Criteria ✅

- [x] Issue template for Copilot agent tasks created
- [x] PR template includes Copilot agent validation section
- [x] Team Commands for delegation added (2 commands)
- [x] Copilot instructions updated (`.github/copilot-instructions.md`)
- [x] Integration documentation created (`docs/GITHUB_COPILOT_AGENT_INTEGRATION.md`)
- [ ] Copilot Business trial activated (org owner action)
- [ ] First pilot task delegated and completed (pending)

---

## Files Created/Modified

**Created**:
- `.cursor/commands/delegate-copilot.cursor.md`
- `.cursor/commands/copilot-panel.cursor.md`
- `.github/ISSUE_TEMPLATE/copilot-agent-task.md`
- `docs/GITHUB_COPILOT_AGENT_INTEGRATION.md`

**Modified**:
- `.github/PULL_REQUEST_TEMPLATE.md` (added Copilot agent section)
- `.github/copilot-instructions.md` (added agent workflows + Cursor 2.0 integration)

---

## Next Steps

1. **Activate Copilot Business Trial** (if not active)
   - Org owner: GitHub.com → Settings → Copilot → Start trial
   - Assign seats to team members

2. **Enable Copilot Coding Agent** on target repos
   - Repo Settings → Copilot → Enable coding agent

3. **Pilot First Task**
   - Create issue using Copilot Agent Task template
   - Assign to Copilot
   - Monitor progress via Agents panel
   - Iterate on draft PR

4. **Measure & Iterate**
   - Track lead-time (issue → merged PR)
   - Measure PR rework (iterations needed)
   - Refine instructions based on results

5. **Scope Enterprise** (if Knowledge Bases/Spaces needed)
   - Contact GitHub sales
   - Evaluate Enterprise features
   - Plan migration from trial

---

## Integration with Existing Systems

### MergeProof
- Copilot PRs must pass all P0/P1/P2 gates
- Gates run in Copilot's ephemeral VM
- Merge only after validation

### Cursor 2.0
- Multi-Agents can coordinate with Copilot assignments
- Browser E2E (`verify:chrome-ui`) validates extension alongside Copilot PRs
- Team Commands unified (both Cursor and Copilot)

### Bus Coordination
- Copilot agent actions can post to bus (via MCP or CI hooks)
- Track Copilot task progress in coordination loop
- Link correlation_ids between GitHub and bus

---

## References

- [GitHub Copilot Coding Agent Docs](https://docs.github.com/en/copilot/using-github-copilot/coding-agent/about-assigning-tasks-to-copilot)
- [Agents Panel Guide](https://www.itpro.com/software/development/github-just-launched-a-new-mission-control-center-for-developers-to-delegate-tasks-to-ai-coding-agents)
- [Copilot Enterprise Features](https://docs.github.com/en/copilot/github-copilot-enterprise/overview/about-github-copilot-enterprise)
- [GitHub Enterprise Cloud Trial](https://docs.github.com/admin/overview/setting-up-a-trial-of-github-enterprise-cloud)
- SOP v22 (`.cursorrules`)

