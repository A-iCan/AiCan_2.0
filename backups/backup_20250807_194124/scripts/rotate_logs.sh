#!/bin/bash
# Log rotation script for AiCan 2.0

LOG_DIR="/Users/nguythe/AiCan_2.0/logs"
ARCHIVE_DIR="$LOG_DIR/archive"
RETENTION_DAYS=30

# Create archive directory
mkdir -p "$ARCHIVE_DIR"

# Function to rotate logs
rotate_logs() {
    local log_type=$1
    local dir="$LOG_DIR/$log_type"
    
    if [ -d "$dir" ]; then
        echo "Rotating $log_type logs..."
        
        # Find logs older than 1 day and compress
        find "$dir" -name "*.log" -type f -mtime +0 -exec gzip {} \;
        
        # Move compressed logs to archive
        find "$dir" -name "*.log.gz" -exec mv {} "$ARCHIVE_DIR/" \;
        
        # Delete archives older than retention period
        find "$ARCHIVE_DIR" -name "*.log.gz" -mtime +$RETENTION_DAYS -delete
    fi
}

# Rotate different log types
rotate_logs "agents"
rotate_logs "monitoring"
rotate_logs "security"
rotate_logs "errors"
rotate_logs "audit"

echo "Log rotation completed at $(date)"
