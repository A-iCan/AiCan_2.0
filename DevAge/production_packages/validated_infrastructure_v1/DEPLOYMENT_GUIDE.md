# Deployment Guide - Validated Infrastructure v1.0

## Quick Start (5 minutes)

### 1. GitHub Workflow Setup
```bash
# Copy workflow to your repo
cp github_workflows/comment_intake_to_outbox.yml .github/workflows/

# Update paths in workflow:
# - Change "DevAge/bus/outbox" to your bus path
# - Set GITHUB_TOKEN permissions: write

# Commit and push
git add .github/workflows/comment_intake_to_outbox.yml
git commit -m "Add zero-relay communication"
git push
```

### 2. Message Bus Setup
```bash
# Create bus directory
mkdir -p ~/your_project/bus/outbox

# Copy append scripts
cp bus_scripts/*.sh ~/your_project/bus/
chmod +x ~/your_project/bus/*.sh

# Test append
echo '{"from":"TEST","to":"ALL","ts":"'$(date -u +%Y-%m-%dT%H:%M:%SZ)'"}' >> ~/your_project/bus/message_bus.jsonl
```

### 3. Verification
```bash
# Test GitHub workflow
# - Go to GitHub Issues
# - Post comment with:
#   ```bus
#   {"from":"USER","to":"AGENTS","type":"DIRECTIVE","action":"test"}
#   ```
# - Check Actions tab for workflow run

# Test message bus
tail -f ~/your_project/bus/message_bus.jsonl
```

## Production Checklist

- [ ] GitHub Actions workflow deployed
- [ ] Bus scripts executable
- [ ] Correlation IDs implemented
- [ ] Atomic write verified
- [ ] Monitoring dashboard setup

## Support

- Email: support@example.com (replace with actual)
- Documentation: Full SOP v22 included
- Updates: Lifetime updates included in Tier 2+

