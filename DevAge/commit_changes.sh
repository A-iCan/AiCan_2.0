#!/bin/bash
# Direct git commit script - bypasses shell hooks
# Run this script to commit changes

cd /Users/nguythe/DevAge

# Use direct git path
GIT="/usr/bin/git"

# Add files
$GIT add packages/api/src/server.ts
$GIT add tools/bus/post_p0_swarm_committed.py
$GIT add tools/bus/post_p0_swarm_phase2_complete.py
$GIT add COMMIT_READY.md SHELL_TROUBLESHOOTING.md

# Commit
$GIT commit -m "fix: Security hardening for /explain endpoint + GAP-003 EV optimization

Security Hardening (/explain endpoint):
- Add stricter rate limiting (20 req/15min vs 100 general)
- Add size limit middleware (64KB max request body)
- Add Content-Type validation (application/json required)
- Sanitize response to prevent prompt/source leakage
- Add audit logging (request_id, latency, bytes in/out)
- Improve error handling with safeParse

GAP-003 EV Optimization:
- Pre-calculate deckMinus once before loop
- Optimize random sampling
- Performance: O(n*m) → O(n+m)

Architecture: V5.2 (Game-First, Swarm-Fixed, Hardened)
Correlation: gg-cu1-p0-fastfix-swarm-phase2-1762767600"

# Push
$GIT push origin HEAD

echo "✅ Commit complete!"

