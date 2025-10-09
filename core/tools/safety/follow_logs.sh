#!/usr/bin/env bash
set -euo pipefail
log=${1:-"logs/relay_v2.log"}
echo "[VIEW] less +F $log   (Shift-F to follow; 'q' to quit)"
less +F "$log"
