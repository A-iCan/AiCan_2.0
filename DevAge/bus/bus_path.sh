#!/usr/bin/env bash
# Shared bus path resolution for all agent scripts
# Usage: source ./bus_path.sh

# Detect environment and set BUS_FILE accordingly
detect_bus_path() {
  if [[ -n "${GITHUB_ACTIONS:-}" ]]; then
    # GitHub Actions environment
    echo "/home/runner/work/AiCan_2.0/AiCan_2.0/DevAge/bus/message_bus.jsonl"
  elif [[ -d "/Users/nguythe/DevAge/bus" ]]; then
    # Local Mac environment
    echo "/Users/nguythe/DevAge/bus/message_bus.jsonl"
  else
    # Fallback: relative to calling script location
    local caller_dir="$(cd "$(dirname "${BASH_SOURCE[1]}")" && pwd)"
    if [[ -f "${caller_dir}/message_bus.jsonl" ]]; then
      echo "${caller_dir}/message_bus.jsonl"
    else
      # Last resort: check if we're in the bus directory
      if [[ -f "./message_bus.jsonl" ]]; then
        echo "./message_bus.jsonl"
      else
        echo "ERROR: Cannot locate message_bus.jsonl" >&2
        return 1
      fi
    fi
  fi
}

# Export BUS_FILE for sourcing scripts
export BUS_FILE="$(detect_bus_path)"
