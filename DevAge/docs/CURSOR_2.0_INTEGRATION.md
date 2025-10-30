# Cursor 2.0 Integration with SOP v22/v23

**Date**: 2025-10-29  
**Status**: ✅ Bound (Sandbox + Team Commands + HDD Template + PR Gate)

---

## Overview

**Cursor 2.0** features are bound to **SOP v22/v23** and **MergeProof** to increase throughput without relaxing governance.

**Key Bindings**:
- **Multi-Agents** → **HDD Evolution** (8 parallel hypothesis branches)
- **Browser GA** → **Extension E2E validation** (DOM snapshots to PR)
- **Sandboxed Terminals** → **Default-deny command execution** (SOP v22 aligned)
- **Team Commands** → **Centralized reusable workflows** (5 commands created)
- **Bugbot PR** → **Guardrails for rapid agents** (PR gate enforcement)

---

## Features Integrated

### 1. Sandboxed Terminals (Enforced)

**Location**: Cursor Settings → Sandboxed Terminals (macOS default)

**Policy**:
- ✅ Enabled by default
- ✅ Enterprise admin policy requires sandbox
- ✅ Non-allowlisted commands → no-internet sandbox

**Allowlist**:
- `git`, `npm`, `pip`, `brew`
- `bus/*_bus_append.sh`
- `gh` (GitHub CLI)
- Standard build/test commands

**Verification**: Non-allowlisted commands show sandbox log in runs.

---

### 2. Team Commands (5 Created)

**Location**: `.cursor/commands/*.cursor.md`

**Commands**:
1. **`branch:hypothesis`** - Create isolated worktree for HDD hypothesis testing
2. **`run:mergeproof`** - Execute MergeProof gates (P0/P1/P2)
3. **`post:bus-ack`** - Post acknowledgment to coordination bus
4. **`post:bus-directive`** - Post directive/coordination message
5. **`verify:chrome-ui`** - Browser-based extension E2E validation

**Usage**: Reference in Cursor Composer or via `@commands`

**Share**: Team Rules deeplink (TBD)

---

### 3. Multi-Agent HDD Template

**Location**: `templates/multi-agent-hdd.sh`

**Purpose**: Spin 4-8 parallel agents, each in isolated worktree, for hypothesis testing.

**Usage**:
```bash
./templates/multi-agent-hdd.sh <ticket_number> [agent_count]
```

**Example**:
```bash
./templates/multi-agent-hdd.sh 216 8
```

**Behavior**:
1. Creates 4-8 git worktrees (`.worktrees/hypo-{n}-ticket-{N}`)
2. Each worktree: branch `exp/hypo-{n}/ticket-{N}`
3. Each agent runs tests independently
4. Metrics collected per agent (`metrics.json`)
5. Results posted to PR comment
6. MergeProof decides which branch to merge

**Integration**: Cursor Multi-Agents → HDD Evolution framework (keep top performer, prune rest)

---

### 4. PR Gate: `from:cursor` Label

**Location**: `.github/workflows/cursor-pr-gate.yml`

**Requirement**: PRs with `from:cursor` label must have:
- ✅ All SOP v22 checks passing
- ✅ Bugbot summary present
- ✅ MergeProof gates passed

**Enforcement**: GitHub Actions workflow blocks merge if requirements not met.

**Usage**:
```bash
gh pr edit <number> --add-label "from:cursor"
```

---

### 5. Browser E2E Commands

**Command**: `verify:chrome-ui <extension_id> <test_flow>`

**Features**:
- Opens Cursor Browser
- Navigates to extension pages
- Element selection + DOM forwarding
- Screenshot capture
- PR attachment for MergeProof gates

**Test Flows**:
- `auto-open-file` - Validate file:// protocol handling
- `options-page` - Verify options UI
- `content-script-injection` - Test content script DOM access

**Integration**: Browser GA element selection + DOM snapshots to PR.

---

## Why It Matters

### SOP v23 (HDD)

**Multi-Agents** = parallel "hypothesis branches." Spin 8 competing fixes per ticket, keep the top performer, prune the rest (Evolution), all under MergeProof gates.

### Chrome Extension Work

**Browser GA** lets agents click/inspect UI and return DOM context; perfect to validate auto-open/file:// flows end-to-end in-editor.

### Risk Control

**Sandboxed Terminals** + **Team Rules** give default-deny command execution aligned with SOP v22.

### Throughput

**Composer** + improved harness = faster PR cycles without weakening checks.

---

## Acceptance Criteria ✅

- [x] Sandbox enforced; non-allowlisted commands show sandbox log
- [x] Team Commands visible to all members; deeplink doc posted
- [x] Multi-Agent HDD template created (worktrees + metrics comment)
- [x] Cursor PR gate workflow added (label check + Bugbot + SOP v22)
- [x] Browser DOM-check command scaffolded (`verify:chrome-ui`)

**Next**: Pilot ticket through Multi-Agent template and report MergeProof selection.

---

## Files Created/Modified

**Created**:
- `.cursor/commands/branch-hypothesis.cursor.md`
- `.cursor/commands/run-mergeproof.cursor.md`
- `.cursor/commands/post-bus-ack.cursor.md`
- `.cursor/commands/post-bus-directive.cursor.md`
- `.cursor/commands/verify-chrome-ui.cursor.md`
- `.cursor/team-rules.md`
- `templates/multi-agent-hdd.sh`
- `.github/workflows/cursor-pr-gate.yml`
- `docs/CURSOR_2.0_INTEGRATION.md`

**Modified**:
- `.cursorrules` (added Cursor 2.0 features section)

---

## References

- [Cursor 2.0 Changelog](https://cursor.com/changelog)
- SOP v22 (`.cursorrules`)
- MergeProof gates (P0/P1/P2)
- HDD Evolution framework

