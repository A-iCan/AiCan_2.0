#!/bin/bash
# DevAge Enterprise Recovery Script
set -euo pipefail

BACKUP_ROOT="/Users/nguythe/AiCan_2.0/.devage/backups"
DEVAGE_ROOT="/Users/nguythe/AiCan_2.0/.devage"

# Recovery function
recover_from_backup() {
    local backup_file="$1"
    local recovery_type="$2"
    
    if [ ! -f "$backup_file" ]; then
        echo "❌ Backup file not found: $backup_file"
        exit 1
    fi
    
    echo "🔄 Starting recovery from $backup_file..."
    
    case "$recovery_type" in
        "configs")
            echo "🔄 Recovering configurations..."
            tar -xzf "$backup_file" -C "$DEVAGE_ROOT"
            echo "✅ Configuration recovery completed"
            ;;
        "redis")
            echo "🔄 Recovering Redis data..."
            sudo systemctl stop redis 2>/dev/null || brew services stop redis 2>/dev/null || true
            sleep 2
            cp "$backup_file" /opt/homebrew/var/db/redis/dump.rdb
            sudo systemctl start redis 2>/dev/null || brew services start redis 2>/dev/null || true
            echo "✅ Redis recovery completed"
            ;;
        *)
            echo "❌ Unknown recovery type: $recovery_type"
            exit 1
            ;;
    esac
}

# List available backups
list_backups() {
    echo "📋 Available backups:"
    echo "Configurations:"
    ls -la "$BACKUP_ROOT/configs/" 2>/dev/null || echo "  No config backups found"
    echo "Redis Data:"
    ls -la "$BACKUP_ROOT/data/" 2>/dev/null || echo "  No data backups found"
}

# Main recovery function
main() {
    if [ "$#" -eq 0 ]; then
        list_backups
        echo ""
        echo "Usage: $0 <backup_file> <recovery_type>"
        echo "Recovery types: configs, redis"
        exit 1
    fi
    
    recover_from_backup "$1" "$2"
}

main "$@"
