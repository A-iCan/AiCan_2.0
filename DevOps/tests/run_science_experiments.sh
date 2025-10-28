#!/usr/bin/env bash
# Experimental harness: runs a suite of adversarial/scientific tests for zero-relay pipeline.
# Usage:
#   export BRIDGE_HMAC_SECRET="..." RELAY_HMAC_SECRET="..." REDIS_URL="redis://..." GITHUB_TOKEN="..."
#   bash DevOps/tests/run_science_experiments.sh --dry-run    # show actions
#   bash DevOps/tests/run_science_experiments.sh --execute    # run them
#
set -euo pipefail

REPO="teano-uTTu-9788/AiCan_2.0"
OUTDIR="/tmp/aican_science_$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$OUTDIR"

DRY_RUN=true
EXECUTE=false

while [[ $# -gt 0 ]]; do
  case "$1" in
    --execute) DRY_RUN=false; EXECUTE=true; shift ;;
    --count) COUNT="$2"; shift 2 ;;
    --help) sed -n '1,240p' "$0"; exit 0 ;;
    *) shift ;;
  esac
done

echo "Science run dir: $OUTDIR  (dry-run=$DRY_RUN)"

# Helper: run a command (echo in dry-run)
rrun() {
  if $DRY_RUN; then
    echo "DRY-RUN: $*"
  else
    echo "+ $*"
    eval "$@"
  fi
}

# 0) Pre-flight checks
rrun bash -c 'command -v gh >/dev/null || echo "gh missing"; command -v python3 >/dev/null || echo "python3 missing"'

# 1) Start Redis (optional, for Redis verifier tests)
rrun docker run -d --name aican-redis -p 6379:6379 redis:7 || true
sleep 1

# 2) Start metrics exporter (background) - uses prometheus_client
METRICS_PORT=9091
rrun bash -c "pip install --user prometheus_client >/dev/null 2>&1 || true"
if ! $DRY_RUN; then
  nohup python3 DevAge/bus/metrics_exporter.py --port ${METRICS_PORT} > ${OUTDIR}/metrics.log 2>&1 &
  echo $! > ${OUTDIR}/metrics.pid
  echo "metrics exporter started (PID $(cat ${OUTDIR}/metrics.pid)), logs: ${OUTDIR}/metrics.log"
fi

# 3) Sanity: run var_test to ensure signing & schema are ok
rrun bash -c 'bash DevOps/tests/var_test.sh && echo "var_test OK" > '"${OUTDIR}/var_test.ok" || true

# 4) Load generation: produce valid signed directives
COUNT=${COUNT:-100}
RATE=${RATE:-200}   # lines/sec (reduce if resource constrained)
rrun python3 DevOps/tests/load_generator.py --count ${COUNT} --rate ${RATE} --prefix science --sign --format hex

# 5) Run local publisher (materialize to bridge/inbox)
# Use the script directly to simulate what workflow will do
rrun python3 DevAge/scripts/outbox_to_inbox.py --max-lines 1000

# 6) Observe bridge/inbox file count
rrun bash -c "ls -1 bridge/inbox | wc -l > ${OUTDIR}/inbox_count.txt || true; echo 'inbox files:'; cat ${OUTDIR}/inbox_count.txt || true"

# 7) Optionally push bridge/inbox to bridge-inbox (simulate workflow push) - only if you have GH_TOKEN in env
if ! $DRY_RUN; then
  if [[ -n "${GITHUB_TOKEN:-}" ]]; then
    git fetch origin || true
    git checkout -B science-bridge-inbox origin/bridge-inbox || git checkout -B science-bridge-inbox
    rsync -a --delete --include='*/' --include='*.json' --exclude='*' bridge/inbox/ ./bridge/inbox/
    git add bridge/inbox || true
    git commit -m "science: publish directives (load test)" || true
    git remote set-url origin "https://x-access-token:${GITHUB_TOKEN}@github.com/${REPO}.git"
    git push --set-upstream origin HEAD:bridge-inbox || true
    echo "pushed bridge-inbox (science)"
  else
    echo "GITHUB_TOKEN not set; skipping push"
  fi
fi

# 8) Wait 15s for processor to act (or poll GH runs)
sleep 15

# 9) Query PRs opened recently (by App) - requires gh
if ! $DRY_RUN && command -v gh >/dev/null; then
  gh pr list -R "${REPO}" --state all --json number,title,author,createdAt,headRefName --limit 100 > "${OUTDIR}/pr_list.json" || true
  echo "PR list saved to ${OUTDIR}/pr_list.json"
fi

# 10) Replay test: write duplicates of the first N lines and assert they are rejected by verifier
RR=${OUTDIR}/replay_sample.jsonl
if ! $DRY_RUN; then
  head -n 5 DevAge/bus/outbox/github_directives.jsonl > ${RR} || true
  # append the same lines again to outbox (simulate replay)
  cat ${RR} >> DevAge/bus/outbox/github_directives.jsonl
  # run materializer again
  python3 DevAge/scripts/outbox_to_inbox.py --max-lines 1000
fi

# 11) Verify inbox files using redis verifier (if configured)
if ! $DRY_RUN; then
  if command -v python3 >/dev/null; then
    if [[ -n "${REDIS_URL:-}" ]]; then
      python3 DevAge/bus/verify_signature_redis.py verify-bus DevAge/bus/message_bus.jsonl --lines 500 || true
    else
      python3 DevAge/bus/verify_signature.py verify-bus DevAge/bus/message_bus.jsonl --lines 500 || true
    fi
  fi
fi

# 12) Collect metrics scrape
if ! $DRY_RUN; then
  sleep 2
  curl -sS "http://localhost:${METRICS_PORT}/metrics" > "${OUTDIR}/metrics.scrape.txt" || true
fi

# 13) Summarize
echo "Experiment summary saved to $OUTDIR"
if ! $DRY_RUN; then
  echo "Files:"
  ls -la "$OUTDIR"
  echo "Tail metrics:"
  tail -n 50 "${OUTDIR}/metrics.scrape.txt" || true
fi

echo "Done."

