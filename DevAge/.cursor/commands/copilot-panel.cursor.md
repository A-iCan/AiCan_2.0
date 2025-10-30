# copilot:panel

**Purpose**: Open GitHub Agents panel for ad-hoc task delegation without creating issues.

**Usage**: `copilot:panel <task_description> [repo] [branch]`

**Behavior**:
1. Opens/accesses Agents panel on GitHub.com
2. Describes task, picks repo/branch
3. Delegates to Copilot without context switching
4. Tracks progress in panel
5. Copilot creates draft PR when ready

**Example**:
```
copilot:panel "Add authentication middleware to /render endpoint" AiCan_2.0 main
```

**Output**: Panel session ID + tracking URL.

**Note**: Requires Copilot Business/Enterprise tier. Access via GitHub.com interface.

