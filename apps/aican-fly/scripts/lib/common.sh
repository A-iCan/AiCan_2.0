#!/usr/bin/env bash
set -euo pipefail
log() { printf "%s %s\n" "$(date -Iseconds)" "$*"; }
die() { echo "❌ $*" >&2; exit 1; }
require() { command -v "$1" >/dev/null 2>&1 || die "missing tool: $1"; }
