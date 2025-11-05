#!/usr/bin/env bash
set -euo pipefail
python3 -c "from orchestrator.services.bus import rotate_bus; rotate_bus()"

