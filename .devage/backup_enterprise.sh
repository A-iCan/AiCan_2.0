#!/bin/bash
# DevAge Enterprise Backup Script
set -euo pipefail

BACKUP_ROOT="/Users/nguythe/AiCan_2.0/.devage/backups"
DEVAGE_ROOT="/Users/nguythe/AiCan_2.0/.devage"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")

# Backup configurations
backup_configs() {
    echo "🔄 Backing up configurations..."
    tar -czf "$BACKUP_ROOT/configs/devage_configs_$TIMESTAMP.tar.gz"         -C "$DEVAGE_ROOT"         --exclude="*.pyc"         --exclude="__pycache__"         --exclude="logs/*"         --exclude="pids/*"         --exclude="backups/*"         .
    echo "✅ Configuration backup completed"
}

# Backup Redis data
backup_redis_data() {
    echo "🔄 Backing up Redis data..."
    if command -v redis-cli &> /dev/null; then
        redis-cli BGSAVE
        sleep 5  # Wait for background save
        cp /opt/homebrew/var/db/redis/dump.rdb "$BACKUP_ROOT/data/redis_dump_$TIMESTAMP.rdb" 2>/dev/null || echo "⚠️ Redis dump not found"
    fi
    echo "✅ Redis backup completed"
}

# Backup service logs
backup_logs() {
    echo "🔄 Backing up service logs..."
    if [ -d "$DEVAGE_ROOT/logs" ]; then
        tar -czf "$BACKUP_ROOT/daily/service_logs_$TIMESTAMP.tar.gz" -C "$DEVAGE_ROOT/logs" .
    fi
    echo "✅ Logs backup completed"
}

# Cleanup old backups
cleanup_old_backups() {
    echo "🔄 Cleaning up old backups..."
    # Keep last 7 daily backups
    find "$BACKUP_ROOT/daily" -name "*.tar.gz" -mtime +7 -delete 2>/dev/null || true
    # Keep last 4 weekly backups  
    find "$BACKUP_ROOT/weekly" -name "*.tar.gz" -mtime +28 -delete 2>/dev/null || true
    # Keep last 12 monthly backups
    find "$BACKUP_ROOT/monthly" -name "*.tar.gz" -mtime +365 -delete 2>/dev/null || true
    echo "✅ Backup cleanup completed"
}

# Main backup function
main() {
    echo "🚀 Starting DevAge Enterprise Backup - $TIMESTAMP"
    
    backup_configs
    backup_redis_data
    backup_logs
    cleanup_old_backups
    
    echo "✅ DevAge Enterprise Backup completed successfully - $TIMESTAMP"
    
    # Log backup completion
    echo "$TIMESTAMP: Backup completed successfully" >> "$DEVAGE_ROOT/logs/backup.log"
}

main "$@"
