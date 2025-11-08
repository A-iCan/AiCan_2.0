#!/usr/bin/env bash
set -euo pipefail

IMG="${1:-node:20-slim}"
CMD="${2:-node -e 'console.log(\"ok\")'}"

# Docker sandbox with network disabled
# Note: Requires Docker to be installed and running
docker run --rm --network=none -v "$PWD":/work -w /work "$IMG" sh -lc "$CMD"

