#!/usr/bin/env bash
NAME="$1"; PATTERN="$2"; CMD="$3"
if pgrep -f "$PATTERN" >/dev/null; then
    echo "[Skip] $NAME running"; exit 0
fi
echo "[Start] $NAME"; eval "$CMD"
