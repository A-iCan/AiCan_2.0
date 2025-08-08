#!/bin/bash

# AiCan 2.0 Automated Backup System - Fast Version
# Creates incremental backups of critical system components

set -euo pipefail

# Configuration
BACKUP_BASE_DIR="/Users/nguythe/AiCan_2.0/backups"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_DIR="$BACKUP_BASE_DIR/backup_$TIMESTAMP"
LOG_FILE="logs/production/backup_$TIMESTAMP.log"
MAX_EXECUTION_TIME=25  # Seconds

# Set timeout for entire script
timeout $MAX_EXECUTION_TIME bash -c '
# Ensure backup directory exists
mkdir -p "'$BACKUP_DIR'"
mkdir -p "$(dirname "'$LOG_FILE'")"

# Logging function
log() {
    echo "$(date '"'"'+%Y-%m-%d %H:%M:%S'"'"') - $1" | tee -a "'$LOG_FILE'"
}

log "🔄 Starting AiCan 2.0 Fast Backup"
log "📁 Backup Directory: '$BACKUP_DIR'"

# 1. Backup Configuration Files
log "📋 Backing up configuration files..."
mkdir -p "$BACKUP_DIR/config"
cp -r config/* "$BACKUP_DIR/config/" 2>/dev/null || log "⚠️  No config files to backup"
cp *.json "$BACKUP_DIR/" 2>/dev/null || log "ℹ️  No JSON config files found"
cp *.env* "$BACKUP_DIR/" 2>/dev/null || log "ℹ️  No environment files found"

# 2. Backup Critical Scripts
log "🛠️  Backing up critical scripts..."
mkdir -p "$BACKUP_DIR/scripts"
cp -r scripts/* "$BACKUP_DIR/scripts/" 2>/dev/null || log "⚠️  No scripts to backup"
cp *.sh "$BACKUP_DIR/" 2>/dev/null || log "ℹ️  No shell scripts found"

# 3. Backup Agent Code
log "🤖 Backing up agent implementations..."
mkdir -p "$BACKUP_DIR/aican"
if [ -d "aican" ]; then
    cp -r aican/* "$BACKUP_DIR/aican/"
    log "✅ Agent code backed up"
else
    log "⚠️  No aican directory found"
fi

# 4. Backup Workflow Templates and Data
log "🔄 Backing up workflows and data..."
mkdir -p "$BACKUP_DIR/workflows"
cp -r workflow_templates "$BACKUP_DIR/workflows/" 2>/dev/null || log "ℹ️  No workflow templates"
if [ -d "data" ]; then
    mkdir -p "$BACKUP_DIR/data"
    cp -r data/* "$BACKUP_DIR/data/"
    log "✅ Data directory backed up"
fi

# 5. Backup Logs (last 7 days)
log "📊 Backing up recent logs..."
mkdir -p "$BACKUP_DIR/logs"
find logs -name "*.log" -mtime -7 -exec cp {} "$BACKUP_DIR/logs/" \; 2>/dev/null || log "ℹ️  No recent logs found"
find logs -name "*.json" -mtime -7 -exec cp {} "$BACKUP_DIR/logs/" \; 2>/dev/null || log "ℹ️  No recent JSON logs found"

# 6. Backup Database Files
log "🗄️  Backing up databases..."
mkdir -p "$BACKUP_DIR/databases"
find . -name "*.db" -exec cp {} "$BACKUP_DIR/databases/" \; 2>/dev/null || log "ℹ️  No database files found"

# 7. Backup Process State
log "⚙️  Capturing process state..."
ps aux | grep -E "(python.*agent|orchestrator|workflow)" | grep -v grep > "$BACKUP_DIR/process_state.txt" 2>/dev/null || true
netstat -tuln > "$BACKUP_DIR/network_state.txt" 2>/dev/null || true
lsof -i :8000-8080 > "$BACKUP_DIR/port_usage.txt" 2>/dev/null || true

# 8. Create metadata file
log "📄 Creating backup metadata..."
cat > "$BACKUP_DIR/backup_metadata.json" << EOF
{
    "backup_timestamp": "$TIMESTAMP",
    "backup_date": "$(date -Iseconds)",
    "system_info": {
        "hostname": "$(hostname)",
        "user": "$USER",
        "working_directory": "$(pwd)"
    },
    "backup_components": [
        "configuration_files",
        "scripts",
        "agent_code",
        "workflows_and_data",
        "recent_logs",
        "databases",
        "process_state"
    ],
    "backup_size_mb": $(du -sm "$BACKUP_DIR" | cut -f1)
}
EOF

# 9. Create compressed archive
log "🗜️  Creating compressed backup archive..."
cd "$BACKUP_BASE_DIR"
tar -czf "aican_backup_$TIMESTAMP.tar.gz" "backup_$TIMESTAMP"
ARCHIVE_SIZE=$(du -h "aican_backup_$TIMESTAMP.tar.gz" | cut -f1)

# 10. Cleanup old backups (keep last 10)
log "🧹 Cleaning up old backups..."
ls -t aican_backup_*.tar.gz | tail -n +11 | xargs rm -f 2>/dev/null || true
ls -td backup_* | tail -n +6 | xargs rm -rf 2>/dev/null || true

# 11. Verify backup integrity
log "🔍 Verifying backup integrity..."
if tar -tzf "aican_backup_$TIMESTAMP.tar.gz" > /dev/null 2>&1; then
    log "✅ Backup archive verified successfully"
    BACKUP_STATUS="SUCCESS"
else
    log "❌ Backup verification failed"
    BACKUP_STATUS="FAILED"
fi

# 12. Generate backup report
BACKUP_REPORT="$BACKUP_BASE_DIR/backup_report_$TIMESTAMP.json"
cat > "$BACKUP_REPORT" << EOF
{
    "backup_id": "$TIMESTAMP",
    "status": "$BACKUP_STATUS",
    "timestamp": "$(date -Iseconds)",
    "archive_path": "$BACKUP_BASE_DIR/aican_backup_$TIMESTAMP.tar.gz",
    "archive_size": "$ARCHIVE_SIZE",
    "components_backed_up": [
        "config", "scripts", "aican", "workflows", "data", 
        "logs", "databases", "process_state", "metadata"
    ],
    "retention": {
        "archives_kept": "10 most recent",
        "directories_kept": "5 most recent"
    }
}
EOF

log "📊 Backup completed successfully!"
log "📁 Archive: aican_backup_$TIMESTAMP.tar.gz ($ARCHIVE_SIZE)"
log "📄 Report: $BACKUP_REPORT"

echo "✅ AiCan 2.0 Backup Complete"
echo "📁 Archive: $BACKUP_BASE_DIR/aican_backup_$TIMESTAMP.tar.gz"
echo "📊 Size: $ARCHIVE_SIZE"