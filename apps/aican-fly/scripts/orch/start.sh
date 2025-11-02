#\!/usr/bin/env bash
set -Eeuo pipefail
echo "🔄 T1→T2: Creating blueprint and validating contracts..."
bash scripts/lib/devarch.sh plan auto-app "Build a modern React chat application with real-time messaging"
bash scripts/lib/devarch.sh validate
echo "🔄 T2→T3: Proceeding to code generation..."
bash scripts/lib/devage_gate.sh blueprints/auto-app.json
echo "✅ Contract-first flow completed T1→T2→T3"
