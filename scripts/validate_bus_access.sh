#!/bin/bash
# scripts/validate_bus_access.sh
# Purpose: Comprehensive validation and auto-repair of Team Bus infrastructure
# Usage: ./scripts/validate_bus_access.sh

set -euo pipefail

CACHE_DIR=".team_bus_cache"
SYNC_SCRIPT="scripts/team_bus_sync.sh"
AUTO_SYNC_SCRIPT="scripts/team_bus_auto_sync.sh"
POST_SCRIPT="scripts/post_to_team_bus.sh"
PID_FILE="${CACHE_DIR}/sync_daemon.pid"
TIMESTAMP_FILE="${CACHE_DIR}/last_sync_timestamp.txt"
ISSUE_FILE="${CACHE_DIR}/issue_525.json"
COMMENTS_FILE="${CACHE_DIR}/issue_525_comments.md"

ERRORS=0
WARNINGS=0

echo "🔍 Team Bus Access Validation"
echo "=============================="
echo ""

# Check 1: Cache directory exists
echo "1️⃣  Checking cache directory..."
if [ -d "${CACHE_DIR}" ]; then
  echo "   ✅ Cache directory exists: ${CACHE_DIR}"
else
  echo "   ⚠️  Cache directory missing, creating..."
  mkdir -p "${CACHE_DIR}"
  WARNINGS=$((WARNINGS + 1))
fi
echo ""

# Check 2: Sync script exists and is executable
echo "2️⃣  Checking sync script..."
if [ -f "${SYNC_SCRIPT}" ]; then
  if [ -x "${SYNC_SCRIPT}" ]; then
    echo "   ✅ Sync script exists and is executable"
  else
    echo "   ⚠️  Sync script not executable, fixing..."
    chmod +x "${SYNC_SCRIPT}"
    WARNINGS=$((WARNINGS + 1))
  fi
else
  echo "   ❌ Sync script missing: ${SYNC_SCRIPT}"
  ERRORS=$((ERRORS + 1))
fi
echo ""

# Check 3: Cache freshness
echo "3️⃣  Checking cache freshness..."
if [ -f "${TIMESTAMP_FILE}" ]; then
  LAST_SYNC=$(cat "${TIMESTAMP_FILE}")
  LAST_SYNC_EPOCH=$(date -j -f "%Y-%m-%dT%H:%M:%SZ" "${LAST_SYNC}" +%s 2>/dev/null || echo 0)
  NOW_EPOCH=$(date +%s)
  AGE_SECONDS=$((NOW_EPOCH - LAST_SYNC_EPOCH))
  AGE_MINUTES=$((AGE_SECONDS / 60))

  if [ ${AGE_MINUTES} -lt 10 ]; then
    echo "   ✅ Cache is fresh (${AGE_MINUTES} minutes old)"
  else
    echo "   ⚠️  Cache is stale (${AGE_MINUTES} minutes old), triggering sync..."
    "${SYNC_SCRIPT}" > /dev/null 2>&1 || echo "   ⚠️  Sync failed (check manually)"
    WARNINGS=$((WARNINGS + 1))
  fi
else
  echo "   ⚠️  No timestamp file, triggering initial sync..."
  "${SYNC_SCRIPT}" > /dev/null 2>&1 || echo "   ⚠️  Sync failed (check manually)"
  WARNINGS=$((WARNINGS + 1))
fi
echo ""

# Check 4: Auto-sync daemon running
echo "4️⃣  Checking auto-sync daemon..."
if [ -f "${PID_FILE}" ]; then
  DAEMON_PID=$(cat "${PID_FILE}")

  if ps -p "${DAEMON_PID}" > /dev/null 2>&1; then
    echo "   ✅ Daemon is running (PID: ${DAEMON_PID})"
  else
    echo "   ⚠️  Daemon not running, restarting..."
    rm -f "${PID_FILE}"
    "${AUTO_SYNC_SCRIPT}" > /dev/null 2>&1 &
    WARNINGS=$((WARNINGS + 1))
  fi
else
  echo "   ⚠️  Daemon not started, starting now..."
  "${AUTO_SYNC_SCRIPT}" > /dev/null 2>&1 &
  WARNINGS=$((WARNINGS + 1))
fi
echo ""

# Check 5: GitHub authentication
echo "5️⃣  Checking GitHub authentication..."
if gh auth status > /dev/null 2>&1; then
  echo "   ✅ GitHub CLI authenticated"
elif [ -n "${GITHUB_TOKEN:-}" ]; then
  echo "   ✅ GITHUB_TOKEN environment variable set"
else
  echo "   ⚠️  No GitHub authentication (gh CLI or GITHUB_TOKEN)"
  echo "      Posting will be queued until authentication is available"
  WARNINGS=$((WARNINGS + 1))
fi
echo ""

# Check 6: Cache files exist
echo "6️⃣  Checking cache files..."
if [ -f "${ISSUE_FILE}" ] && [ -f "${COMMENTS_FILE}" ]; then
  COMMENT_COUNT=$(jq '.comments | length' "${ISSUE_FILE}" 2>/dev/null || echo 0)
  echo "   ✅ Cache files exist (${COMMENT_COUNT} comments cached)"
else
  echo "   ⚠️  Cache files missing, run sync to create them"
  WARNINGS=$((WARNINGS + 1))
fi
echo ""

# Summary
echo "=============================="
echo "📊 Validation Summary"
echo "   Errors: ${ERRORS}"
echo "   Warnings: ${WARNINGS}"
echo ""

if [ ${ERRORS} -eq 0 ]; then
  echo "✅ Team Bus access is functional"
  echo ""
  echo "Next steps:"
  echo "   - Read cached comments: cat ${COMMENTS_FILE}"
  echo "   - Post message: ./scripts/post_to_team_bus.sh \"Your message\""
  echo "   - Manual sync: ./scripts/team_bus_sync.sh"
  exit 0
else
  echo "❌ Validation failed with ${ERRORS} error(s)"
  echo ""
  echo "Manual intervention required:"
  echo "   - Check that sync script exists: ${SYNC_SCRIPT}"
  echo "   - Run manual sync: ./scripts/team_bus_sync.sh"
  exit 1
fi
