# Deprecated Workflows

## bridge_outbox_publisher.yml Family

**Deprecated:** 2025-10-30  
**Reason:** Legacy architecture from Desktop CG era  
**Replaced by:** Direct bus writes via cc_bus_append.sh

### Context
CG previously wrote to outbox/, which these workflows bridged to the main bus.
CG now writes directly to bus via osascript integration, making these workflows redundant.

### Decision Authority
- **CU2 Strategic Coordination** (correlation_id: cu2-workflow-cleanup-20251030T094600Z)
- **Rationale:** "CC3 evidence: failing consistently, user said 'CG now writes directly to bus instead of outbox'"
- **SOP:** v22.1 §2 (Agent Coordination Pattern)

### Files Moved
- bridge_outbox_publisher.yml
- bridge_outbox_publisher_app.yml  
- bridge_outbox_publisher.yml.adversarial.backup

### Restoration
If needed, these can be restored from this directory or from git history (commit: TBD).

### Related
- coordination-dispatch.yml (ACTIVE - 80% success rate for browser agents)
- comment_intake_to_outbox.yml (ACTIVE - handles PR/issue comments)
