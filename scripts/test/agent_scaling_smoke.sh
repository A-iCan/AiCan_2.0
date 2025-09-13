#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="${REPO_ROOT:-$(pwd)}"
echo "[SMOKE] agent_scale CLI availability..."
test -x "$ROOT/bin/agent_scale"

echo "[SMOKE] policy present..."
test -s "$ROOT/configs/agent_scaling_policy.yaml"

echo "[SMOKE] running sample decision..."
"$ROOT/bin/agent_scale" "$ROOT/.s2_metrics/sample_team_metrics.json" --print | tee "$ROOT/.s2_logs/analysis/last_scale_decision.json" >/dev/null

echo "[SMOKE] running current system decision..."
"$ROOT/bin/agent_scale" "$ROOT/.s2_metrics/current_system_metrics.json" --print

echo "[SMOKE] receipt written..."
test -s "$ROOT/.s2_logs/analysis/scale_decisions.jsonl"

echo '{"receipt":"S2_SCALE_SMOKE_PASS","ts":"'$(date -u +%FT%TZ)'"}'
