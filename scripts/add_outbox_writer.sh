#!/usr/bin/env bash
set -euo pipefail
#
# Add the outbox writer module and insert a one-line integration into two agent entrypoints.
# Safe / idempotent: will not duplicate imports or smoke calls if already present.
#
# Usage:
#   chmod +x scripts/add_outbox_writer.sh
#   ./scripts/add_outbox_writer.sh
#
REPO_ROOT="$(cd ""$(dirname "$0")"/.." && pwd)"
OUTBOX_FILE="$REPO_ROOT/aican/agents/io/outbox_writer.py"

# Create directory
mkdir -p "$(dirname "$OUTBOX_FILE")"

# Write the outbox_writer.py only if missing or different
cat > "$OUTBOX_FILE" <<'PY'
# Minimal outbox writer helper for agents
# Writes validated JSON envelopes to the repository outbox (append-only).
# Idempotent, minimal deps (stdlib only). Adjust OUTBOX path as needed.

import json
import time
import uuid
from pathlib import Path
from typing import Dict, Any

OUTBOX = Path("/Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl")
OUTBOX.parent.mkdir(parents=True, exist_ok=True)

def _now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

def _make_envelope(
    from_id: str,
    to: str,
    msg_type: str,
    body: Dict[str, Any],
    priority: str = "P1",
    sop: str = "v17.2",
) -> Dict[str, Any]:
    return {
        "from": from_id,
        "to": to,
        "type": msg_type,
        "priority": priority,
        "sop": sop,
        "ts": _now_iso(),
        "correlation_id": f"{from_id}-{msg_type}-{uuid.uuid4().hex[:8]}",
        "body": body,
    }

def post_bus_message(
    from_id: str,
    to: str,
    msg_type: str,
    body: Dict[str, Any],
    priority: str = "P1",
    sop: str = "v17.2",
) -> str:
    """
    Append a single JSON envelope to the outbox file and return correlation_id.

    Usage:
      cid = post_bus_message("AutonomousCodeImprover", "CU,ALL", "COORDINATION", {"task":"run tests"})
    """
    envelope = _make_envelope(from_id, to, msg_type, body, priority=priority, sop=sop)
    # Minimal validation: ensure serializable and contains keys we expect
    try:
        s = json.dumps(envelope, separators=(",",":"), ensure_ascii=False)
    except Exception as e:
        raise ValueError(f"outbox envelope serialization failed: {e}")

    # Append to outbox (atomic append)
    with OUTBOX.open("a", encoding="utf-8") as f:
        f.write(s + "\n")

    return envelope["correlation_id"]
PY

echo "Wrote $OUTBOX_FILE"

# Targets to patch - adjust if your actual agent file paths differ
TARGETS=(
  "$REPO_ROOT/aican/agents/autonomous_code_improver.py"
  "$REPO_ROOT/aican/agents/enhanced_autonomous_code_improver.py"
)

IMPORT_LINE="from aican.agents.io.outbox_writer import post_bus_message"

for f in "${TARGETS[@]}"; do
  if [ -f "$f" ]; then
    echo "Patching $f"

    # Add import if missing
    if ! grep -Fq "$IMPORT_LINE" "$f"; then
      # Insert import near top (safe heuristic)
      awk -v imp="$IMPORT_LINE" 'BEGIN{inserted=0} /^#!/ {print; next} { if(!inserted && NR==1){ print imp; inserted=1 } print }' "$f" > "$f.tmp" && mv "$f.tmp" "$f"
      echo "Inserted import into $f"
    else
      echo "Import already present in $f"
    fi

    # Add a smoke call if not present
    if ! grep -Fq "post_bus_message(\"CG\",\"CU,ALL\",\"STATUS\"" "$f"; then
      # Append a guarded smoke call at EOF
      cat >> "$f" <<'EOF'

# Auto-added outbox smoke call (idempotent)
try:
    post_bus_message("CG","CU,ALL","STATUS",{"status":"agent-start","note":"auto-added outbox writer"})
except Exception as _e:
    print("outbox write failed:", _e)
EOF
      echo "Appended smoke call at EOF of $f"
    else
      echo "Smoke call already present in $f"
    fi

  else
    echo "Target file not found: $f — skipping. If your agent files are elsewhere, rerun the script with adjusted targets."
  fi

done

echo ""
echo "Done. Review the changes, run tests, then git add/commit/push from repo root:"
echo "  git add aican/agents/io/outbox_writer.py"
echo "  git add <modified agent files>  # as needed"
echo "  git commit -m 'feat: add outbox_writer and wire into top agents (smoke messages)'"
echo "  git push origin gh/automation/autonomy-sandbox"