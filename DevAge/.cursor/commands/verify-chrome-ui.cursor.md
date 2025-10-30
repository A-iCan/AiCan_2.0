# verify:chrome-ui

**Purpose**: Use Cursor Browser to validate Chrome extension UI flows (E2E).

**Usage**: `verify:chrome-ui <extension_id> <test_flow>`

**Behavior**:
1. Opens Cursor Browser
2. Navigates to `chrome-extension://{extension_id}/options.html`
3. Uses element selection to verify DOM structure
4. Tests auto-open/file:// flows
5. Captures DOM snapshots
6. Posts snapshots to PR discussion (if PR open)

**Example**:
```
verify:chrome-ui abc123def456 auto-open-file
```

**Output**: DOM snapshot JSON + screenshots + PR comment URL.

**Integration**: 
- Browser GA element selection
- DOM forwarding for agents
- PR attachment for MergeProof gates

