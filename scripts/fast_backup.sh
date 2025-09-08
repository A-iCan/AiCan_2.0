#!/bin/bash

# AiCan 2.0 Fast Backup System
# Quick backup of essential files only

set -e

# Configuration
BACKUP_BASE_DIR="/Users/nguythe/AiCan_2.0/backups"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_DIR="$BACKUP_BASE_DIR/fast_backup_$TIMESTAMP"

echo "🔄 Starting Fast Backup"
echo "📁 Target: $BACKUP_DIR"

# Create backup directory
mkdir -p "$BACKUP_DIR"

# Backup essential files only (under 5MB total)
echo "📋 Backing up configuration files..."
find . -name "*.json" -maxdepth 2 -size -1M -exec cp {} "$BACKUP_DIR/" \; 2>/dev/null || true

echo "📄 Backing up logs (recent only)..."
mkdir -p "$BACKUP_DIR/logs"
find logs -name "*.log" -mtime -1 -size -1M -exec cp {} "$BACKUP_DIR/logs/" \; 2>/dev/null || true

echo "🔧 Backing up scripts..."
mkdir -p "$BACKUP_DIR/scripts"
cp scripts/*.py "$BACKUP_DIR/scripts/" 2>/dev/null || true
cp scripts/*.sh "$BACKUP_DIR/scripts/" 2>/dev/null || true

# Create backup info
echo "timestamp: $TIMESTAMP" > "$BACKUP_DIR/backup_info.txt"
echo "type: fast_backup" >> "$BACKUP_DIR/backup_info.txt"
echo "size: $(du -sh "$BACKUP_DIR" | cut -f1)" >> "$BACKUP_DIR/backup_info.txt"

echo "✅ Fast backup completed: $BACKUP_DIR"

# Keep only last 5 fast backups
cd "$BACKUP_BASE_DIR"
ls -t | grep "fast_backup_" | tail -n +6 | xargs -r rm -rf

echo "🧹 Cleanup completed - keeping 5 most recent fast backups"
