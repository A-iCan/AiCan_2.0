#!/bin/bash
# Install Auto-Backup System into Shell Profiles
# Adds exit hooks to bash and zsh profiles

set -e

AICAN_DIR="/Users/nguythe/AiCan_2.0"
BACKUP_SCRIPT="$AICAN_DIR/scripts/auto-backup-terminal.sh"

echo "🚀 [INSTALL] Installing S³ Auto-Backup System..."

# Make backup script executable
chmod +x "$BACKUP_SCRIPT"

# Backup configuration to add to shell profiles
read -r -d '' BACKUP_CONFIG << 'EOF' || true

# ========================================
# S³ Terminal Auto-Backup System
# ========================================

# Auto-backup function
s3_auto_backup() {
    if [[ -f "/Users/nguythe/AiCan_2.0/scripts/auto-backup-terminal.sh" ]]; then
        bash "/Users/nguythe/AiCan_2.0/scripts/auto-backup-terminal.sh" "exit-$(date +%H%M%S)" 2>/dev/null &
    fi
}

# Exit trap for automatic backup
s3_exit_trap() {
    # Only backup if we're in a terminal with active S³ processes
    if [[ -n "${S3_PROJECT}" ]] || [[ -n "${S3_GROUP}" ]] || ps aux | grep -q "collab-agent\|s3-coordinator\|server-simple" 2>/dev/null; then
        echo "💾 [S³] Creating terminal backup before exit..."
        s3_auto_backup
        sleep 1  # Brief pause to allow backup to start
    fi
}

# Set trap for terminal exit
trap s3_exit_trap EXIT

# Manual backup aliases
alias s3-backup='bash /Users/nguythe/AiCan_2.0/scripts/auto-backup-terminal.sh'
alias s3-backup-fly='bash /Users/nguythe/AiCan_2.0/scripts/save-to-drive-fly.sh'
alias s3-backup-dev='bash /Users/nguythe/AiCan_2.0/scripts/save-to-drive-dev.sh'
alias s3-backup-chatgpt='bash /Users/nguythe/AiCan_2.0/scripts/save-to-drive-chatgpt.sh'
alias s3-backup-claude='bash /Users/nguythe/AiCan_2.0/scripts/save-to-drive-claude.sh'

# Save-and-exit shortcuts
alias s3-exit='s3_auto_backup && exit'
alias s3-quit='s3_auto_backup && exit'

EOF

# Install into bash profile
echo "📝 [INSTALL] Adding to ~/.bash_profile..."
if ! grep -q "S³ Terminal Auto-Backup System" ~/.bash_profile 2>/dev/null; then
    echo "$BACKUP_CONFIG" >> ~/.bash_profile
    echo "✅ Added to ~/.bash_profile"
else
    echo "⚡ Already exists in ~/.bash_profile"
fi

# Install into zsh profile
echo "📝 [INSTALL] Adding to ~/.zshrc..."
if ! grep -q "S³ Terminal Auto-Backup System" ~/.zshrc 2>/dev/null; then
    echo "$BACKUP_CONFIG" >> ~/.zshrc
    echo "✅ Added to ~/.zshrc"
else
    echo "⚡ Already exists in ~/.zshrc"
fi

# Create iTerm2 and Terminal.app integration
echo "📱 [INSTALL] Creating Terminal app integration..."

# Create Terminal.app startup script
mkdir -p ~/.terminal_scripts

cat > ~/.terminal_scripts/s3_terminal_startup.sh << 'EOF'
#!/bin/bash
# S³ Terminal Startup Script
export S3_AUTO_BACKUP_ENABLED=1

# Set S³ group based on terminal title or path
if [[ "$PWD" == *"fly"* ]] || [[ "$PWD" == *"apps"* ]]; then
    export S3_GROUP=fly
elif [[ "$PWD" == *"dev"* ]]; then
    export S3_GROUP=dev
fi

# Source the main profile
if [[ -f ~/.bash_profile ]]; then
    source ~/.bash_profile
elif [[ -f ~/.zshrc ]]; then
    source ~/.zshrc
fi
EOF

chmod +x ~/.terminal_scripts/s3_terminal_startup.sh

# Create keyboard shortcut for manual backup
echo "⌨️ [INSTALL] Creating keyboard shortcut integration..."

cat > ~/Desktop/S3-Manual-Backup.command << 'EOF'
#!/bin/bash
cd /Users/nguythe/AiCan_2.0
bash scripts/auto-backup-terminal.sh "manual-$(date +%Y%m%d-%H%M%S)"
echo "✅ Manual S³ backup completed!"
read -p "Press Enter to close..."
EOF

chmod +x ~/Desktop/S3-Manual-Backup.command

# Create launchd plist for periodic backups (optional)
echo "⏰ [INSTALL] Creating periodic backup service..."

cat > ~/Library/LaunchAgents/com.aican.s3.autobackup.plist << 'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.aican.s3.autobackup</string>
    <key>ProgramArguments</key>
    <array>
        <string>/bin/bash</string>
        <string>/Users/nguythe/AiCan_2.0/scripts/auto-backup-terminal.sh</string>
        <string>periodic</string>
    </array>
    <key>StartInterval</key>
    <integer>3600</integer>
    <key>RunAtLoad</key>
    <false/>
    <key>StandardErrorPath</key>
    <string>/tmp/s3-autobackup.err</string>
    <key>StandardOutPath</key>
    <string>/tmp/s3-autobackup.out</string>
</dict>
</plist>
EOF

# Usage instructions
echo ""
echo "🎉 [COMPLETE] S³ Auto-Backup System Installed!"
echo ""
echo "📋 USAGE:"
echo "• Automatic: Backups trigger when terminals close with S³ processes"
echo "• Manual: Use 's3-backup' command or double-click Desktop shortcut"
echo "• Save-Exit: Use 's3-exit' instead of 'exit' for guaranteed backup"
echo ""
echo "🔧 COMMANDS ADDED:"
echo "• s3-backup          - Auto-detect and backup current terminal"
echo "• s3-backup-fly      - Backup Fly terminal specifically"
echo "• s3-backup-dev      - Backup Dev terminal specifically"
echo "• s3-backup-chatgpt  - Backup ChatGPT terminal specifically"
echo "• s3-backup-claude   - Backup Claude Code terminal specifically"
echo "• s3-exit            - Save and exit with backup"
echo ""
echo "⚡ ACTIVATION:"
echo "• Restart terminals or run: source ~/.bash_profile (or ~/.zshrc)"
echo "• Current terminals: Export S3_GROUP=fly/dev/chatgpt/claude for auto-detection"
echo ""
echo "📁 BACKUPS LOCATION:"
echo "• Google Drive: /[A]iCan/Dev/[Terminal-Type]/"
echo "• Local: /Users/nguythe/AiCan_2.0/*.tar.gz"
echo ""
echo "🔄 To enable periodic backups (every hour):"
echo "   /bin/launchctl load ~/Library/LaunchAgents/com.aican.s3.autobackup.plist"
