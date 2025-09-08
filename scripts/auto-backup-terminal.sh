#!/bin/bash
# Automated Terminal Backup System - Auto-triggered on terminal close
# Detects terminal type and creates appropriate backup

set -e

# Auto-detect terminal type from environment variables or process context
detect_terminal_type() {
    local terminal_type=""

    # Check environment variables first
    if [[ -n "${S3_GROUP}" ]]; then
        case "${S3_GROUP}" in
            "fly") terminal_type="fly" ;;
            "dev") terminal_type="dev" ;;
            "chatgpt") terminal_type="chatgpt" ;;
            "claude") terminal_type="claude" ;;
        esac
    fi

    # If no S3_GROUP, check current directory and running processes
    if [[ -z "${terminal_type}" ]]; then
        # Check for specific processes or files that indicate terminal type
        if ps aux | grep -q "server-simple.js\|vercel\|PORT=300[6-8]" && [[ ! "$(ps aux | grep -c grep)" ]]; then
            terminal_type="fly"
        elif ps aux | grep -q "npm.*build\|webpack\|typescript" && [[ ! "$(ps aux | grep -c grep)" ]]; then
            terminal_type="dev"
        elif ps aux | grep -q "chatgpt\|ChatGPT" && [[ ! "$(ps aux | grep -c grep)" ]]; then
            terminal_type="chatgpt"
        elif ps aux | grep -q "claude\|code.*agent" && [[ ! "$(ps aux | grep -c grep)" ]]; then
            terminal_type="claude"
        else
            # Default fallback - try to guess from current working directory
            local cwd=$(pwd)
            if [[ "$cwd" == *"fly"* ]] || [[ "$cwd" == *"apps"* ]]; then
                terminal_type="fly"
            elif [[ "$cwd" == *"dev"* ]] || [[ -f "webpack.config.js" ]] || [[ -f "tsconfig.json" ]]; then
                terminal_type="dev"
            else
                terminal_type="general"
            fi
        fi
    fi

    echo "$terminal_type"
}

# Create backup based on terminal type
create_backup() {
    local term_type="$1"
    local session_desc="${2:-auto-exit-backup}"
    local base_dir="/Users/nguythe/AiCan_2.0"

    echo "🔄 [AUTO-BACKUP] Terminal closing - creating ${term_type} backup..."

    cd "$base_dir"

    case "$term_type" in
        "fly")
            if [[ -f "scripts/save-to-drive-fly.sh" ]]; then
                bash scripts/save-to-drive-fly.sh "$session_desc" &
            fi
            ;;
        "dev")
            if [[ -f "scripts/save-to-drive-dev.sh" ]]; then
                bash scripts/save-to-drive-dev.sh "$session_desc" &
            fi
            ;;
        "chatgpt")
            if [[ -f "scripts/save-to-drive-chatgpt.sh" ]]; then
                bash scripts/save-to-drive-chatgpt.sh "$session_desc" &
            fi
            ;;
        "claude")
            if [[ -f "scripts/save-to-drive-claude.sh" ]]; then
                bash scripts/save-to-drive-claude.sh "$session_desc" &
            fi
            ;;
        *)
            # General backup for unknown terminal types
            if [[ -f "scripts/save-to-drive-fly.sh" ]]; then
                bash scripts/save-to-drive-fly.sh "general-${session_desc}" &
            fi
            ;;
    esac

    echo "✅ [AUTO-BACKUP] Backup initiated in background"
}

# Send coordination message about auto-backup
send_backup_notification() {
    local term_type="$1"

    if command -v node >/dev/null && [[ -f "scripts/s3-bus-pub.js" ]]; then
        export FLYOPS_SIGNING_KEY=${FLYOPS_SIGNING_KEY:-a1b2c3d4e5f6789abcdef0123456789abcdef0123456789ab}
        export S3_PROJECT=${S3_PROJECT:-aican}
        export S3_GROUP=${S3_GROUP:-$term_type}

        local payload="{\"type\":\"terminal.auto_backup\",\"terminal\":\"$term_type\",\"trigger\":\"exit\",\"timestamp\":\"$(date -u -Iseconds)\",\"message\":\"Automated backup created on terminal close\"}"

        node scripts/s3-bus-pub.js "$payload" 2>/dev/null &
    fi
}

# Main execution
main() {
    local session_desc="${1:-$(date +%H%M%S)}"

    echo "🔍 [AUTO-BACKUP] Detecting terminal type..."
    local terminal_type=$(detect_terminal_type)
    echo "📱 [AUTO-BACKUP] Detected terminal: $terminal_type"

    # Create backup
    create_backup "$terminal_type" "$session_desc"

    # Send notification
    send_backup_notification "$terminal_type"

    echo "💾 [AUTO-BACKUP] Terminal backup process initiated"
    echo "📁 Check Google Drive or local backups for archive"
}

# Run if called directly
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi
