#!/usr/bin/env bash
set -Eeuo pipefail
# Usage: scripts/ops/cursor_vibecode_ssh_helper.sh user host port keyfile
U="${1:-vibeuser}" H="${2:-example.com}" P="${3:-22}" K="${4:-$HOME/.ssh/id_ed25519}"
echo "🔑 To open a Cursor SSH Workspace:"
echo "  1) Ensure your SSH key is allowed on the VibeCodeApp host."
echo "  2) In Cursor: File → Add Folder to SSH… (or 'Open with SSH'), then provide:"
echo "     ssh -p ${P} -i ${K} ${U}@${H}"
echo "  3) Once connected, Cursor runs a server on the remote and uses its CPU/GPU/RAM."
echo "     (Cursor SSH relies on a remote VS Code–style server process on the machine.)"