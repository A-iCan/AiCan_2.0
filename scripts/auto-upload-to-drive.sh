#!/bin/bash
# Automated Google Drive Upload for S³ Backups
# Monitors backup directory and auto-uploads to shared drive

set -e

BACKUP_DIR="/Users/nguythe/AiCan_2.0"
SHARED_DRIVE_ID="1EBffhgqAxyfdR1AKSGbxRMEoN45zMTMX"
UPLOAD_LOG="/tmp/s3-drive-upload.log"

echo "☁️ [DRIVE-UPLOAD] Auto-uploader started" | tee -a "$UPLOAD_LOG"

# Check if Google Drive CLI is available (gdrive tool)
check_gdrive_cli() {
    if command -v gdrive >/dev/null 2>&1; then
        return 0
    else
        echo "⚠️ [DRIVE-UPLOAD] gdrive CLI not found - using curl method"
        return 1
    fi
}

# Upload via gdrive CLI (if available)
upload_via_gdrive() {
    local file_path="$1"
    local filename="$(basename "$file_path")"

    echo "📤 [GDRIVE] Uploading $filename..." | tee -a "$UPLOAD_LOG"

    if gdrive upload --parent "$SHARED_DRIVE_ID" "$file_path"; then
        echo "✅ [GDRIVE] Upload successful: $filename" | tee -a "$UPLOAD_LOG"
        return 0
    else
        echo "❌ [GDRIVE] Upload failed: $filename" | tee -a "$UPLOAD_LOG"
        return 1
    fi
}

# Upload via Google Drive API (fallback)
upload_via_api() {
    local file_path="$1"
    local filename="$(basename "$file_path")"

    echo "📤 [API] Uploading $filename via API..." | tee -a "$UPLOAD_LOG"

    # This would require OAuth2 setup - for now, we'll use local Google Drive sync
    echo "ℹ️ [API] Using local Google Drive sync folder method" | tee -a "$UPLOAD_LOG"

    # Copy to Google Drive sync folder structure
    local drive_base="/Users/nguythe/Library/CloudStorage/GoogleDrive-theanhbach.6594@gmail.com/My Drive/[A]iCan/Dev"

    # Determine subfolder based on filename
    local subfolder=""
    case "$filename" in
        *fly*) subfolder="Fly" ;;
        *dev*) subfolder="Dev" ;;
        *chatgpt*) subfolder="ChatGPT" ;;
        *claude*) subfolder="ClaudeCode" ;;
        *) subfolder="General" ;;
    esac

    local target_dir="$drive_base/$subfolder"
    mkdir -p "$target_dir"

    if cp "$file_path" "$target_dir/"; then
        echo "✅ [SYNC] Copied to sync folder: $target_dir/$filename" | tee -a "$UPLOAD_LOG"

        # Also copy to shared location if different
        local shared_target="/Users/nguythe/Library/CloudStorage/GoogleDriveShared-$SHARED_DRIVE_ID"
        if [[ -d "$shared_target" ]]; then
            mkdir -p "$shared_target/S3-Terminal-Backups"
            cp "$file_path" "$shared_target/S3-Terminal-Backups/" && \
            echo "✅ [SHARED] Copied to shared drive sync" | tee -a "$UPLOAD_LOG"
        fi

        return 0
    else
        echo "❌ [SYNC] Copy failed: $filename" | tee -a "$UPLOAD_LOG"
        return 1
    fi
}

# Monitor and upload new backup files
monitor_and_upload() {
    echo "👁️ [MONITOR] Watching for new S³ backup files..." | tee -a "$UPLOAD_LOG"

    # Check for existing backup files first
    for backup_file in "$BACKUP_DIR"/s3-*-20*.tar.gz; do
        if [[ -f "$backup_file" ]]; then
            local filename="$(basename "$backup_file")"

            # Check if already uploaded (simple check)
            if ! grep -q "$filename" "$UPLOAD_LOG" 2>/dev/null; then
                echo "📁 [FOUND] New backup file: $filename" | tee -a "$UPLOAD_LOG"

                if check_gdrive_cli; then
                    upload_via_gdrive "$backup_file"
                else
                    upload_via_api "$backup_file"
                fi

                # Mark as processed
                echo "[$(date -Iseconds)] PROCESSED: $filename" >> "$UPLOAD_LOG"
            fi
        fi
    done
}

# File system watcher (using fswatch if available)
start_file_watcher() {
    if command -v fswatch >/dev/null 2>&1; then
        echo "🔍 [WATCHER] Starting fswatch monitor..." | tee -a "$UPLOAD_LOG"

        fswatch -o "$BACKUP_DIR" --include=".*s3-.*\.tar\.gz$" | while read num ; do
            echo "📋 [WATCHER] Detected new backup files" | tee -a "$UPLOAD_LOG"
            monitor_and_upload
        done
    else
        # Fallback to periodic checking
        echo "⏰ [WATCHER] Using periodic check (no fswatch)" | tee -a "$UPLOAD_LOG"

        while true; do
            monitor_and_upload
            sleep 300  # Check every 5 minutes
        done
    fi
}

# Main execution
main() {
    local mode="${1:-monitor}"

    case "$mode" in
        "monitor")
            echo "🚀 [DRIVE-UPLOAD] Starting continuous monitor mode" | tee -a "$UPLOAD_LOG"
            monitor_and_upload  # Check existing first
            start_file_watcher  # Then start monitoring
            ;;
        "upload")
            local file_path="$2"
            if [[ -f "$file_path" ]]; then
                if check_gdrive_cli; then
                    upload_via_gdrive "$file_path"
                else
                    upload_via_api "$file_path"
                fi
            else
                echo "❌ [ERROR] File not found: $file_path"
                exit 1
            fi
            ;;
        "check")
            monitor_and_upload
            ;;
        *)
            echo "Usage: $0 [monitor|upload <file>|check]"
            echo "  monitor - Start continuous monitoring"
            echo "  upload  - Upload specific file"
            echo "  check   - Check and upload any pending files"
            ;;
    esac
}

# Run if called directly
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi
