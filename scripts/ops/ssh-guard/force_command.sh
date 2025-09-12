#!/usr/bin/env bash
# Enhanced SSH forced command wrapper with telemetry logging
# Configure via authorized_keys: command="/path/to/force_command.sh",no-pty,from="127.0.0.1" <pubkey>
# See OpenSSH docs for authorized_keys options and ForceCommand in sshd_config.

set -Eeuo pipefail
REPO_ROOT="${REPO_ROOT:-$HOME/AiCan_2.0}"
source "$REPO_ROOT/scripts/lib/ssh_telemetry.sh"

# Allowed commands (extend cautiously):
ALLOWED_PREFIXES=("bin/tu" "scripts/lib/devarch.sh" "scripts/lib/devage.sh" "scripts/obs/dora_metrics.sh" "ls" "cat")
cmd="$SSH_ORIGINAL_COMMAND"

if [[ -z "$cmd" ]]; then 
  log_ssh "T4.DevOps" "REJECTED: empty command"
  echo "Restricted shell. Provide a whitelisted command."; exit 1; 
fi

for p in "${ALLOWED_PREFIXES[@]}"; do
  if [[ "$cmd" == "$p"* ]]; then
    log_ssh "T4.DevOps" "ALLOWED: $cmd"
    exec bash -lc "$cmd"
    exit $?
  fi
done

log_ssh "T4.DevOps" "REJECTED: $cmd"
echo "Command not permitted by ssh-guard: $cmd"
exit 126