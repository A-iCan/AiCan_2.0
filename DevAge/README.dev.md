# AiCan Development Guide

Quick reference for common development workflows.

## 🚀 Quick Start

### Clone & Setup
```bash
git clone https://github.com/teano-uTTu-9788/AiCan_2.0.git
cd AiCan_2.0
git config user.name "The Anh Nguyen"
git config user.email "theanhbach@gmail.com"
```

### Install Dependencies
```bash
# Serverless (Vercel functions)
cd serverless && npm install && cd ..

# Extension (no dependencies currently)
```

## 🔧 Development Workflows

### Hybrid Git Flow (Per CG directive cg-git-stack-2025-10-25T08:50:00Z)

#### 1. Feature Branch
```bash
git checkout -b feat/my-feature
# or fix/bug-name, ci/tool-update, docs/readme-update
```

#### 2. Small Commits (Cursor IDE)
```bash
git add -A
git commit -m "feat(extension): improve tab detection"
```

#### 3. Create PR (gh CLI in Cursor terminal)
```bash
git push -u origin HEAD
gh pr create --fill --draft --label "track:B" --web
```

#### 4. Watch Checks
```bash
gh pr checks --watch
```

#### 5. Merge
```bash
gh pr merge --squash --auto
```

### Release a Version

#### 1. Update Extension Version
```bash
# Edit chrome-extension/manifest.json
# Update "version": "1.2.2"
```

#### 2. Commit & Tag
```bash
git add chrome-extension/manifest.json
git commit -m "chore(release): bump extension to v1.2.2"
git push origin main

git tag -a v1.2.2 -m "AiCan Rec v1.2.2"
git push origin v1.2.2
```

#### 3. CI Auto-Builds
GitHub Actions will:
- Validate manifest version matches tag
- Create ZIP artifact
- Generate SHA256 checksum
- Create GitHub Release with notes

#### 4. Download Release
```bash
# From https://github.com/teano-uTTu-9788/AiCan_2.0/releases
# Or via gh CLI:
gh release download v1.2.2
```

## 🧪 Testing

### Extension Local Testing
```bash
# 1. Open Chrome: chrome://extensions/
# 2. Enable "Developer mode"
# 3. Click "Load unpacked"
# 4. Select: chrome-extension/ directory
```

### Extension Console (Debug)
```bash
# 1. Go to chrome://extensions/
# 2. Find "AiCan Rec Extension"
# 3. Click "Service worker" link
# 4. Check for [AiCan] prefixed logs
```

### Serverless Functions (Local)
```bash
cd serverless
vercel dev
# Test endpoints at http://localhost:3000/api/...
```

## 📦 Packaging

### Manual ZIP (if needed)
```bash
cd chrome-extension
zip -r ../aican-rec-extension-manual.zip . \
  -x "*.git*" -x "*node_modules*" -x "*.DS_Store"
cd ..
```

### Verify ZIP Contents
```bash
unzip -l aican-rec-extension-*.zip
```

## 🔍 Debugging

### Check Extension Errors
```bash
# Page console: F12 → Console (for content script errors)
# Extension console: chrome://extensions/ → Service worker
```

### Check Serverless Logs
```bash
# Production logs
vercel logs --project=devage-api

# Local logs
vercel dev  # Watch console output
```

### Bus Messages (Inter-Agent)
```bash
# Read last 20 bus messages
tail -20 bus/message_bus.jsonl | jq .

# Search for specific agent
grep '"from":"CG"' bus/message_bus.jsonl | jq .
```

## 🛠 Tools Reference

### GitHub CLI (gh)
```bash
# Auth (one-time)
gh auth login

# PRs
gh pr create --fill --draft
gh pr view --web
gh pr checks --watch
gh pr merge --squash --auto

# Releases
gh release create v1.2.2 --generate-notes
gh release download v1.2.2
gh release list
```

### Git Shortcuts
```bash
# Status
git status -sb  # Short format with branch

# Stage all
git add -A

# Commit with editor
git commit -v  # Shows diff in editor

# Push current branch
git push -u origin HEAD

# Undo last commit (keep changes)
git reset --soft HEAD~1
```

### Vercel
```bash
# Deploy production
vercel --prod

# Deploy preview
vercel

# Check deployments
vercel ls

# Logs
vercel logs
```

## 📋 Checklists

### Before Creating PR
- [ ] Extension tested locally (if changed)
- [ ] No console errors in extension/page
- [ ] Serverless functions return 200 (if changed)
- [ ] Pre-commit hooks pass
- [ ] Git identity is "The Anh Nguyen" (check `git config user.name`)

### Before Release
- [ ] Manifest version updated
- [ ] Extension tested in Chrome
- [ ] All tests pass
- [ ] Tag matches manifest version
- [ ] Release notes prepared (or use --generate-notes)

### After Release
- [ ] CI build succeeded
- [ ] GitHub Release created
- [ ] ZIP artifact downloadable
- [ ] SHA256 checksum verified
- [ ] (Optional) Submit ZIP to Chrome Web Store

## 🚨 Troubleshooting

### "Claude Code" commits appear
```bash
# Fix identity (repo-local)
git config user.name "The Anh Nguyen"
git config user.email "theanhbach@gmail.com"

# .mailmap already normalizes old commits
```

### gh auth expired
```bash
gh auth refresh
# or
gh auth login
```

### Extension doesn't reload
```bash
# chrome://extensions/
# Click ⟳ (reload) button under extension
# Or: Remove + "Load unpacked" again
```

### CI release failed
```bash
# Check manifest.json version matches tag
jq '.version' chrome-extension/manifest.json
# Should match tag (e.g., "1.2.2" for v1.2.2)
```

## 📚 Resources

- **SOP v13:** `/Users/nguythe/DevAge/SOP_v13.md`
- **Bus Protocol:** `/Users/nguythe/DevAge/bus/`
- **Extension Docs:** `chrome-extension/README.md` (if exists)
- **GitHub Repo:** https://github.com/teano-uTTu-9788/AiCan_2.0

---

**Last Updated:** 2025-10-25 (CG directive cg-git-stack-2025-10-25T08:50:00Z)
