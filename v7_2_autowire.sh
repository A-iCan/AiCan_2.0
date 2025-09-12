#!/usr/bin/env bash
# S² v7.2 AutoWire — Cursor SSH + Observer Metrics + Webhook hooks
# Paste the ENTIRE script into Terminal 3 (TERM_ROLE=cursor) and Terminal 4 (TERM_ROLE=observer)
# Requires v6/v7 already set up on T1 (Tu)

set -Eeuo pipefail
umask 022

REPO_ROOT="${REPO_ROOT:-$HOME/AiCan_2.0}"
cd "$REPO_ROOT" 2>/dev/null || { echo "Repo root $REPO_ROOT not found. Run T1 bootstrap first."; exit 1; }

ROLE="${TERM_ROLE:-undefined}"
echo "🚀 S² v7.2 AutoWire starting for ROLE=${ROLE}"

# ---------- helpers ----------
say(){ printf "%s\n" "$*"; }
append_once(){ # append a block once to a file if missing
  local file="$1"; shift; local marker="$1"; shift; local content="$*"
  touch "$file"
  if ! grep -q "$marker" "$file" 2>/dev/null; then
    printf "%s\n" "$content" >> "$file"
  fi
}

# ---------- shared sanity ----------
if ! command -v jq >/dev/null 2>&1; then echo "jq required"; exit 1; fi

# ==================== ROLE: Cursor Agent (T3) ====================
if [[ "$ROLE" == "cursor" ]]; then
  say "🔐 [Cursor] Applying SSH keep-alives and workspace optimizations..."

  # 1) OpenSSH keep-alives (industry standard)
  SSHCFG="$HOME/.ssh/config"
  mkdir -p "$HOME/.ssh" && chmod 700 "$HOME/.ssh"
  append_once "$SSHCFG" "# S2-KEEPALIVE-BEGIN" \
"# S2-KEEPALIVE-BEGIN
Host *
  ServerAliveInterval 60
  ServerAliveCountMax 3
  TCPKeepAlive yes
  ControlMaster auto
  ControlPersist 5m
# S2-KEEPALIVE-END"
  chmod 600 "$SSHCFG"
  say "✅ OpenSSH keep-alives configured (~/.ssh/config)."

  # 2) Cursor/VSCode-compatible remote SSH settings to reduce churn
  mkdir -p .cursor
  # Use atomic write to avoid partial files
  TMP=".cursor/config.json.tmp.$"
  cat > "$TMP" <<'JSON'
{
  "remote.SSH.keepAliveInterval": 60,
  "remote.SSH.enableTCPForwarding": true,
  "editor.experimental.largeWorkspaceOptimization": true,
  "files.exclude": {
    "**/node_modules": true,
    "**/.git": true,
    "**/apps/*/build": true,
    "**/apps/*/dist": true
  }
}
JSON
  mv "$TMP" .cursor/config.json
  say "✅ .cursor/config.json written (keepAlive + excludes)."

  # 3) Optional: clean stale Cursor server state (commented by default)
  if [[ -d "$HOME/.cursor-server" ]]; then
    say "ℹ️ Found ~/.cursor-server (stale state can cause stalls). If needed, run: rm -rf ~/.cursor-server"
  fi

  say "🧪 Tip: Ensure Cursor is on a recent build (Remote Tunnels + robust SSH)."

  # 4) Quick webhook trigger helper for inner-loop testing from Cursor tasks
  mkdir -p scripts/local
  cat > scripts/local/trigger_flow.sh <<'SH'
#!/usr/bin/env bash
set -euo pipefail
ROOT="${REPO_ROOT:-$HOME/AiCan_2.0}"
PORT="${PORT:-5678}"
TOKEN_FILE="$ROOT/.s2_secrets/relay_token"
TOKEN="$(cat "$TOKEN_FILE" 2>/dev/null || true)"
if [[ -z "${TOKEN:-}" ]]; then echo "Relay token missing at $TOKEN_FILE"; exit 1; fi
PROMPT="${1:-Build a Python FastAPI app with a DB.}"
curl -s -X POST "http://127.0.0.1:${PORT}/api/v1/flows/start" \
  -H "Content-Type: application/json" \
  -H "X-AICAN-TOKEN: ${TOKEN}" \
  -d "{\"prompt_text\":\"${PROMPT//\"/\\\"}\"}"
echo
SH
  chmod +x scripts/local/trigger_flow.sh
  say "✅ scripts/local/trigger_flow.sh ready (use in Cursor Task to fire flows)."

  say "🎉 [Cursor] Done. Open the repo in Cursor via SSH and enjoy fewer stalls."

# ==================== ROLE: DevOps Observer (T4) ====================
elif [[ "$ROLE" == "observer" ]]; then
  say "📊 [Observer] Polishing DORA metrics & ops notes..."

  # 1) Ensure metrics script exists
  if [[ -f scripts/obs/dora_metrics.sh ]]; then
    # Standardize labels: Lead Time for Changes, Change Failure Rate
    sed -i '' 's/Average Flow Duration/Average Flow Lead Time/' scripts/obs/dora_metrics.sh || true
    sed -i '' 's/Flow Failure Rate/Change Failure Rate/' scripts/obs/dora_metrics.sh || true
    # Add a Deployment Frequency hint line (non-breaking)
    if ! grep -q "Deployment Frequency" scripts/obs/dora_metrics.sh; then
      printf "\necho \"- Deployment Frequency: (flows per week — compute via SQLite GROUP BY strftime('%Y-%W', started_at))\"\n" >> scripts/obs/dora_metrics.sh
    fi
    say "✅ DORA naming aligned; DF hint added."
  else
    say "⚠️ scripts/obs/dora_metrics.sh not found (run T1 bootstrap if missing)."
  fi

  # 2) Prometheus dashboard notes
  mkdir -p docs/ops
  cat > docs/ops/prometheus-dashboard-notes.md <<'MD'
# S² Observer Dashboard Notes
Panels to create:
- Average Flow Lead Time (p50/p95) — use histogram_quantile on execution duration buckets
- Change Failure Rate — (FAILED / (FAILED+COMPLETE)) over time
- Deployment Frequency — flows per week
- Active Flows Gauge — current RUNNING flows
MD
  say "✅ docs/ops/prometheus-dashboard-notes.md written."

  # 3) Quick status alias
  append_once "$HOME/.zshrc" "# S2-ALIAS-STATUS" \
'# S2-ALIAS-STATUS
alias s2dx="cd $REPO_ROOT && bin/tu metrics dx"
alias s2status="cd $REPO_ROOT && bin/tu status"
'
  say "✅ Observer shell aliases added (reload shell to use s2dx, s2status)."

  say "🎉 [Observer] Done. Use: s2dx  |  bin/tu status <FLOW_ID>"

# ==================== unknown role ====================
else
  say "❌ TERM_ROLE is not set. In Terminal 3: export TERM_ROLE=cursor; in Terminal 4: export TERM_ROLE=observer; then re-run."
  exit 1
fi

echo "🏁 S² v7.2 AutoWire complete for ROLE=${ROLE}"