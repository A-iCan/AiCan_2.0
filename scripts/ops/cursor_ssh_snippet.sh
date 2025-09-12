#!/usr/bin/env bash
cat <<CONF
# Add to ~/.ssh/config (example)
Host aican-local
  HostName 127.0.0.1
  User cursor
  IdentityFile ~/.ssh/id_ed25519_aican
  ServerAliveInterval 30
  ServerAliveCountMax 6
  PreferredAuthentications publickey
  IdentitiesOnly yes
# Consider a forced-command wrapper for least privilege.
CONF
