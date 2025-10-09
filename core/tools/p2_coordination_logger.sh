#!/usr/bin/env bash
tail -f s23g/coordination/*.json 2>/dev/null | while read line; do
    if [[ "$line" =~ \"from_agent\" ]]; then
        echo "[$(date '+%H:%M:%S')] $line"
    fi
done
