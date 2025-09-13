#!/usr/bin/env bash
set -Eeuo pipefail

# DevLab TTL Cleanup Script
# Automatically removes expired DevLab environments

DEVLAB_STATE_DIR="state/devlab"

cleanup_expired_labs() {
    echo "[$(date)] Running DevLab TTL cleanup..."

    if [[ ! -d "$DEVLAB_STATE_DIR" ]]; then
        echo "No DevLab environments found."
        return
    fi

    for lab_dir in "$DEVLAB_STATE_DIR"/*; do
        if [[ -d "$lab_dir" ]]; then
            lab_name=$(basename "$lab_dir")
            compose_file="$lab_dir/docker-compose.yml"

            # Check if lab is older than 24 hours
            if [[ -f "$compose_file" ]]; then
                age_hours=$(( ($(date +%s) - $(stat -f %m "$compose_file")) / 3600 ))
                if [[ $age_hours -gt 24 ]]; then
                    echo "Cleaning up expired DevLab: $lab_name (${age_hours}h old)"
                    (cd "$lab_dir" && docker compose down -v --remove-orphans 2>/dev/null || true)
                    rm -rf "$lab_dir"
                fi
            fi
        fi
    done

    echo "[$(date)] DevLab cleanup complete."
}

cleanup_expired_labs