#!/usr/bin/env bash
cat <<CONF
# --- Add to ~/.ssh/config (user-managed) ---
Host aican-local
  HostName 127.0.0.1
  User cursor
  IdentityFile ~/.ssh/id_ed25519_aican
  ServerAliveInterval 30
  ServerAliveCountMax 6
  PreferredAuthentications publickey
  IdentitiesOnly yes
# (Use ed25519 keys; avoid ssh-rsa/SHA-1)
# VS Code/Remote-SSH style keepalive settings reduce disconnects in Remote sessions.
CONF