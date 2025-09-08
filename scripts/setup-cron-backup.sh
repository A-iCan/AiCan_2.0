#!/bin/bash
# Setup automated backup cron job for AiCan 2.0

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKUP_SCRIPT="$SCRIPT_DIR/automated-backup.sh"

echo "🔄 Setting up automated backup cron job..."

# Create cron entry for daily backups at 2 AM
CRON_ENTRY="0 2 * * * CRON_MODE=true $BACKUP_SCRIPT >> /var/log/aican-backup.log 2>&1"

# Add to crontab
(crontab -l 2>/dev/null || true; echo "$CRON_ENTRY") | crontab -

echo "✅ Automated backup scheduled for daily execution at 2:00 AM"
echo "📝 Logs will be written to /var/log/aican-backup.log"
echo "🔍 View current cron jobs: crontab -l"
