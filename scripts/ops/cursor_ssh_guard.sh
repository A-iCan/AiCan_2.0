#!/usr/bin/env bash
set -Eeuo pipefail
# This script guides you to: generate a deploy key, and print a restrictive
# ForceCommand template to confine remote SSH sessions used by Cursor/VibeCodeApp.
KEY_DIR=".s2_secrets/cursor_ssh"; mkdir -p "$KEY_DIR"; chmod 700 "$KEY_DIR"
if [[ ! -f "$KEY_DIR/id_ed25519" ]]; then
  ssh-keygen -t ed25519 -N "" -f "$KEY_DIR/id_ed25519" -C "aican-cursor"
fi
echo "Public key (share with VibeCodeApp remote):"
cat "$KEY_DIR/id_ed25519.pub"
cat > "$KEY_DIR/authorized_keys.snippet" <<EOF
# Drop this into the remote host's ~/.ssh/authorized_keys with ForceCommand:
# command="/usr/local/bin/cursor-server --stdio",no-agent-forwarding,no-port-forwarding,no-pty <PASTE_PUBLIC_KEY_HERE>
# Optionally wrap with a policy shim:
# command="/usr/local/bin/aican-allowed-commands.sh cursor-server --stdio",no-*,restrict <KEY>
EOF
echo "Wrote policy snippet to $KEY_DIR/authorized_keys.snippet"
echo "Tip: on the remote, use OpenSSH ForceCommand to restrict actions."

