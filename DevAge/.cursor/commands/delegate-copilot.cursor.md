# delegate:copilot

**Purpose**: Delegate task to GitHub Copilot coding agent (opens draft PR in ephemeral VM).

**Usage**: `delegate:copilot <issue_number> [instructions]`

**Behavior**:
1. Assigns issue to Copilot (via `gh api` or GitHub UI)
2. Optional: adds detailed instructions via issue comment or GraphQL mutation
3. Monitors progress via Agents panel
4. Copilot spins ephemeral dev environment (Actions VM)
5. Runs tests/linters, pushes commits, opens draft PR
6. Iterate via `@copilot` mentions in PR comments

**Example**:
```
delegate:copilot 216 "Fix extension 413 error. Add chunked streaming upload. Run MergeProof gates before PR."
```

**Output**: Issue assignment confirmation + PR URL (once draft PR created).

**Integration**: Works with Agents panel (mission control) on GitHub.com for ad-hoc delegation.

