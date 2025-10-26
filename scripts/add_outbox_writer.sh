#!/usr/bin/env bash
#
# add_outbox_writer.sh - Idempotent installer for outbox_writer integration
#
# This script injects the outbox_writer import and smoke test call into
# top agent entrypoints. It's designed to be safe and idempotent:
# - Only adds imports if not already present
# - Uses minimal diffs
# - Validates Python syntax after changes
# - Can be run multiple times safely
#
# Usage:
#   ./scripts/add_outbox_writer.sh [--dry-run] [--agent AGENT_FILE]
#
# Environment:
#   AICAN_OUTBOX_PATH - Override default outbox path (optional)
#

set -euo pipefail

# Configuration
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
AGENTS_DIR="$REPO_ROOT/aican/agents"
OUTBOX_PATH="${AICAN_OUTBOX_PATH:-/Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl}"

# Default top agents to wire
TOP_AGENTS=(
    "execution_agent.py"
    "deployment_agent.py"
    "ceo_task_handler.py"
    "master_orchestrator_tu.py"
)

# Parse arguments
DRY_RUN=0
SPECIFIC_AGENT=""

while [[ $# -gt 0 ]]; do
    case $1 in
        --dry-run)
            DRY_RUN=1
            shift
            ;;
        --agent)
            SPECIFIC_AGENT="$2"
            shift 2
            ;;
        *)
            echo "Unknown option: $1"
            echo "Usage: $0 [--dry-run] [--agent AGENT_FILE]"
            exit 1
            ;;
    esac
done

# Override agent list if specific agent provided
if [[ -n "$SPECIFIC_AGENT" ]]; then
    TOP_AGENTS=("$SPECIFIC_AGENT")
fi

log() {
    echo "[add_outbox_writer] $*"
}

check_and_add_import() {
    local agent_file="$1"
    local agent_path="$AGENTS_DIR/$agent_file"

    if [[ ! -f "$agent_path" ]]; then
        log "SKIP: $agent_file not found"
        return 0
    fi

    log "Processing: $agent_file"

    # Check if import already exists
    if grep -q "from aican.agents.io import write_to_outbox" "$agent_path" 2>/dev/null; then
        log "  ✓ Import already present in $agent_file"
        return 0
    fi

    if [[ $DRY_RUN -eq 1 ]]; then
        log "  [DRY-RUN] Would add import to $agent_file"
        return 0
    fi

    # Create backup
    cp "$agent_path" "$agent_path.bak"

    # Add import after existing imports (look for last import line)
    local import_line
    import_line=$(grep -n "^import\|^from" "$agent_path" | tail -1 | cut -d: -f1)

    if [[ -z "$import_line" ]]; then
        # No imports found, add after shebang/docstring
        import_line=1
    fi

    # Insert import
    {
        head -n "$import_line" "$agent_path"
        echo "from aican.agents.io import write_to_outbox"
        tail -n +"$((import_line + 1))" "$agent_path"
    } > "$agent_path.tmp"

    mv "$agent_path.tmp" "$agent_path"

    # Validate Python syntax
    if python3 -m py_compile "$agent_path" 2>/dev/null; then
        log "  ✓ Added import to $agent_file"
        rm -f "$agent_path.bak"
    else
        log "  ✗ Syntax error after edit, reverting $agent_file"
        mv "$agent_path.bak" "$agent_path"
        return 1
    fi
}

add_smoke_test_call() {
    local agent_file="$1"
    local agent_path="$AGENTS_DIR/$agent_file"

    if [[ ! -f "$agent_path" ]]; then
        return 0
    fi

    # Check if smoke test already called in main
    if grep -q "outbox_smoke_test()" "$agent_path" 2>/dev/null; then
        log "  ✓ Smoke test already present in $agent_file"
        return 0
    fi

    # Check if file has a main block
    if ! grep -q 'if __name__ == "__main__"' "$agent_path" 2>/dev/null; then
        log "  - No main block in $agent_file, skipping smoke test"
        return 0
    fi

    if [[ $DRY_RUN -eq 1 ]]; then
        log "  [DRY-RUN] Would add smoke test call to $agent_file"
        return 0
    fi

    # Add smoke test import
    if ! grep -q "from aican.agents.io.outbox_writer import outbox_smoke_test" "$agent_path" 2>/dev/null; then
        cp "$agent_path" "$agent_path.bak"

        local import_line
        import_line=$(grep -n "^import\|^from" "$agent_path" | tail -1 | cut -d: -f1)

        {
            head -n "$import_line" "$agent_path"
            echo "from aican.agents.io.outbox_writer import outbox_smoke_test"
            tail -n +"$((import_line + 1))" "$agent_path"
        } > "$agent_path.tmp"

        mv "$agent_path.tmp" "$agent_path"

        # Validate
        if ! python3 -m py_compile "$agent_path" 2>/dev/null; then
            log "  ✗ Syntax error adding smoke test import, reverting"
            mv "$agent_path.bak" "$agent_path"
            return 1
        fi
        rm -f "$agent_path.bak"
    fi

    log "  ✓ Smoke test import added to $agent_file"
}

# Main execution
log "Starting outbox_writer installation"
log "Dry-run: $DRY_RUN"
log "Outbox path: $OUTBOX_PATH"
log "Agents to process: ${TOP_AGENTS[*]}"
echo

# Ensure outbox_writer module exists
if [[ ! -f "$REPO_ROOT/aican/agents/io/outbox_writer.py" ]]; then
    log "ERROR: outbox_writer.py not found at expected location"
    exit 1
fi

# Process each agent
SUCCESS=0
FAILED=0

for agent in "${TOP_AGENTS[@]}"; do
    if check_and_add_import "$agent"; then
        add_smoke_test_call "$agent"
        ((SUCCESS++))
    else
        ((FAILED++))
    fi
done

echo
log "Installation complete"
log "  Success: $SUCCESS"
log "  Failed: $FAILED"

if [[ $FAILED -gt 0 ]]; then
    exit 1
fi

exit 0
