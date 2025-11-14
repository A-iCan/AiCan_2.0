# SOP v22.2 Migration: Message Bus → PR #219

## What Changed?
- ❌ **Removed**: /tmp/message_bus.jsonl (local, temporary file)
- ✅ **Added**: GitHub PR #219 as central communication hub
- ✅ **Updated**: C³ Protocol to use GitHub API

## Files Cleaned Up
- /tmp/message_bus.jsonl
- /tmp/CC_COMPREHENSIVE_TEAM_BRIEFING.md
- /tmp/exporter_*.log
- All temporary coordination files

## For Script Maintainers

### OLD CODE (Remove):
```bash
echo '{"message": "..."}' >> /tmp/message_bus.jsonl
grep "status" /tmp/message_bus.jsonl
```

### NEW CODE (Use):
```bash
# Post comment to PR #219
gh pr comment 219 --body "## Update\n\nYour message here"

# Read comments from PR #219
gh pr view 219 --json comments --jq '.comments[-10:]'
```

## For Documentation Maintainers

### OLD REFERENCES (Remove):
- "message bus protocol"
- "/tmp/message_bus.jsonl"
- "local BUS block format"

### NEW REFERENCES (Use):
- "PR #219 coordination"
- "GitHub Issue coordination"
- "C³ Protocol (GitHub PR comments)"

## Migration Checklist
- [ ] Update all scripts using /tmp/message_bus.jsonl
- [ ] Update all documentation referencing local bus
- [ ] Test GitHub API integration
- [ ] Archive old message_bus backup
- [ ] Update SOP v22.2 § 2.3 documentation
- [ ] Create outcome lock for this migration
- [ ] Notify team of changes

## Testing
```bash
# Test GitHub API access
gh auth status

# Test PR comment posting
gh pr comment 219 --body "Test message from SOP migration"

# Verify comment appears
gh pr view 219 --json comments
```

## Support
For questions about the migration, refer to:
- SOP_V22.2_PR219_CENTRAL_COMMS_UPDATE.md
- GitHub PR #219 (center of all coordination)
