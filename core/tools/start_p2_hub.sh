#!/usr/bin/env bash
cd ~/DevAge

echo "═══════════════════════════════════════"
echo "    P2 EXECUTION & LOGGING HUB"
echo "═══════════════════════════════════════"
echo ""
echo "Monitoring:"
echo "  • Coordination files (s23g/coordination/)"
echo "  • Agent activity (s23g/monitoring/)"
echo "  • Background processes"
echo ""

# Start activity monitor
echo "Starting coordination monitor..."
if command -v fswatch >/dev/null 2>&1; then
    fswatch -0 s23g/coordination/ | while read -d "" file; do
        if [[ "$file" == *.json ]]; then
            echo "[$(date '+%H:%M:%S')] 📄 $(basename "$file")"
            # Show key info if jq available
            if command -v jq >/dev/null 2>&1; then
                jq -r '[.from_agent, .to_agent, .coordination_type] | "  " + .[0] + " → " + .[1] + ": " + .[2]' "$file" 2>/dev/null || true
            fi
        fi
    done
else
    echo "⚠️  fswatch not installed. Install with: brew install fswatch"
    echo "Falling back to periodic checks..."
    while true; do
        ls -t s23g/coordination/*.json 2>/dev/null | head -5
        sleep 5
    done
fi
