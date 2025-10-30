# branch:hypothesis

**Purpose**: Create isolated git worktree for hypothesis testing in HDD (Evolution) framework.

**Usage**: `branch:hypothesis <ticket_number> <hypothesis_name>`

**Behavior**:
1. Creates git worktree at `.worktrees/exp/hypo-{n}-{hypothesis_name}`
2. Checks out branch `exp/hypo-{n}/ticket-{ticket_number}`
3. Initializes test harness + metrics collection
4. Posts to bus: `{type: "HYPOTHESIS_BRANCH_CREATED", correlation_id: ...}`

**Example**:
```
branch:hypothesis 216 memory-optimization
```

**Output**: Worktree path + branch name for agent isolation.

