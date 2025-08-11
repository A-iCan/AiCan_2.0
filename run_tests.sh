#!/bin/bash
# Run pytest with PYTHONPATH set to workspace root for AiCan_2.0
set -euo pipefail
# Ensure a valid TMPDIR (some shells may have a stale TMPDIR path)
if [ -n "${TMPDIR:-}" ] && [ ! -d "$TMPDIR" ]; then
	export TMPDIR=/tmp
fi
export PYTHONPATH="$(pwd)"
# Restrict test discovery to stable suite
pytest aican/testing --maxfail=88 --disable-warnings --tb=short "$@"
