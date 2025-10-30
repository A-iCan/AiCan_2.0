# Cursor 2.0 Team Rules & Commands

**Version**: v22.0 + Cursor 2.0  
**Last Updated**: 2025-10-29  
**Share**: https://cursor.sh/r/... (deeplink TBD)

---

## Sandbox Policy (Enforced)

**Default**: Sandboxed Terminals enabled (macOS)  
**Enforcement**: Enterprise admin policy requires sandbox  
**Non-allowlisted commands**: Run in no-internet sandbox  

**Allowlist** (CI helpers):
- `git`, `npm`, `pip`, `brew`
- `bus/*_bus_append.sh`
- `gh` (GitHub CLI)
- Standard build/test commands

**Verification**: Non-allowlisted commands show sandbox log in runs.

---

## Team Commands

Five Team Commands available:

1. **`branch:hypothesis`** - Create isolated worktree for HDD hypothesis testing
2. **`run:mergeproof`** - Execute MergeProof gates (P0/P1/P2)
3. **`post:bus-ack`** - Post acknowledgment to coordination bus
4. **`post:bus-directive`** - Post directive/coordination message
5. **`verify:chrome-ui`** - Browser-based extension E2E validation

**Location**: `.cursor/commands/*.cursor.md`  
**Usage**: Reference in Cursor Composer or via `@commands`

---

## Multi-Agent HDD Template

**Template**: `templates/multi-agent-hdd.sh`

**Usage**:
```bash
./templates/multi-agent-hdd.sh <ticket_number> <agent_count>
```

**Behavior**:
1. Creates 4-8 git worktrees (one per agent)
2. Each worktree: `exp/hypo-{n}/ticket-{ticket_number}`
3. Each agent runs tests independently
4. Metrics collected per agent
5. Results posted to PR comment
6. MergeProof decides which branch to merge

**Integration**: Cursor Multi-Agents → HDD Evolution framework

---

## PR Gate: `from:cursor` Label

**Requirement**: PRs with `from:cursor` label must have:
- ✅ All SOP v22 checks passing
- ✅ Bugbot summary present
- ✅ MergeProof gates passed

**Enforcement**: GitHub Actions workflow `.github/workflows/cursor-pr-gate.yml`

---

## Browser E2E Commands

**Purpose**: Validate Chrome extension flows using Cursor Browser GA

**Command**: `verify:chrome-ui <extension_id> <test_flow>`

**Features**:
- Element selection in Browser
- DOM forwarding for agents
- Screenshot capture
- PR attachment for MergeProof gates

**Example Flows**:
- `auto-open-file` - Validate file:// protocol handling
- `options-page` - Verify options UI
- `content-script-injection` - Test content script DOM access

---

## Deeplinks (Coming Soon)

- Team Rules: `cursor.sh/r/team-rules`
- Commands: `cursor.sh/r/commands`
- HDD Template: `cursor.sh/r/hdd-template`
- PR Gate: `cursor.sh/r/pr-gate`

---

## Changelog

**2025-10-29**: Initial Cursor 2.0 integration
- Sandbox policy enforced
- 5 Team Commands created
- Multi-Agent HDD template scaffolded
- PR gate workflow added

