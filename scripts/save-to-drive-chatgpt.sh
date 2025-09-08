#!/bin/bash
# S³ Terminal Instance Backup to Google Drive - ChatGPT Bridge
# Usage: ./save-to-drive-chatgpt.sh [optional-description]

set -e

# Configuration
TIMESTAMP=$(date -u +%Y-%m-%d-%H%M%S)
DESCRIPTION=${1:-"terminal-session"}
BACKUP_NAME="s3-chatgpt-${DESCRIPTION}-${TIMESTAMP}"
BASE_DIR="/Users/nguythe/AiCan_2.0"
TEMP_DIR="$HOME/tmp/${BACKUP_NAME}"
DRIVE_PATH="/Users/nguythe/Library/CloudStorage/GoogleDrive-theanhbach.6594@gmail.com/My Drive/[A]iCan/Dev/ChatGPT"

echo "🚀 [S³-BACKUP-CHATGPT] Starting complete ChatGPT bridge terminal instance backup..."
echo "📅 Timestamp: ${TIMESTAMP}"
echo "📝 Description: ${DESCRIPTION}"
echo "📁 Backup Name: ${BACKUP_NAME}"

# Create temporary backup directory
mkdir -p "${TEMP_DIR}"
cd "${BASE_DIR}"

# 1. Create comprehensive documentation
echo "📋 [DOCS] Creating comprehensive documentation..."
cat > "${TEMP_DIR}/backup-manifest.md" << EOF
# S³ Terminal Instance Backup - CHATGPT BRIDGE
**Timestamp**: $(date -u +%Y-%m-%d\ %H:%M:%S) UTC
**Description**: ${DESCRIPTION}
**Backup ID**: ${BACKUP_NAME}
**Terminal Session**: Complete S³ ChatGPT Bridge coordination instance

## ChatGPT Bridge Status at Backup
\`\`\`bash
$(node scripts/chatgpt-s3-bridge.js status 2>/dev/null || echo "ChatGPT bridge not available")
\`\`\`

## Active ChatGPT Processes
\`\`\`bash
$(ps aux | grep -E "(ChatGPT|chatgpt|bridge)" | grep -v grep || echo "No matching ChatGPT processes found")
\`\`\`

## Environment Configuration
- S³ Project: \${S3_PROJECT:-aican}
- S³ Group: \${S3_GROUP:-chatgpt}
- Working Directory: $(pwd)
- Git Branch: $(git branch --show-current 2>/dev/null || echo "not in git repo")
- Git Status: $(git status --porcelain 2>/dev/null | wc -l | tr -d ' ') modified files

## Bridge Integration Status
\`\`\`bash
$(ps aux | grep ChatGPT.app | grep -v grep | head -3 || echo "ChatGPT Desktop not running")
\`\`\`

## Active Terminal Coordination
\`\`\`bash
$(ps aux | grep -E "(terminal|tmux|collab)" | grep -v grep | wc -l) coordinated processes
\`\`\`
EOF

# 2. Copy all S³ coordination files + ChatGPT-specific
echo "📂 [FILES] Copying S³ ChatGPT bridge coordination files..."
mkdir -p "${TEMP_DIR}/scripts"
mkdir -p "${TEMP_DIR}/services"
mkdir -p "${TEMP_DIR}/bin"
mkdir -p "${TEMP_DIR}/config"
mkdir -p "${TEMP_DIR}/bridge"

# Core scripts
cp -f scripts/s3-* "${TEMP_DIR}/scripts/" 2>/dev/null || echo "Some s3-* scripts not found"
cp -f scripts/collab-* "${TEMP_DIR}/scripts/" 2>/dev/null || echo "Some collab-* scripts not found"
cp -f scripts/chatgpt-* "${TEMP_DIR}/scripts/" 2>/dev/null || echo "ChatGPT bridge scripts not found"

# Services
cp -rf services/synergy-hub/ "${TEMP_DIR}/services/" 2>/dev/null || echo "Synergy hub not found"

# Binaries and tools
cp -f bin/s3ctl "${TEMP_DIR}/bin/" 2>/dev/null || echo "s3ctl not found"

# Configuration files
cp -f .env* "${TEMP_DIR}/config/" 2>/dev/null || echo "No .env files found"
cp -f package*.json "${TEMP_DIR}/config/" 2>/dev/null || echo "No package files found"

# Bridge specific files
cp -f scripts/chatgpt-s3-bridge.js "${TEMP_DIR}/bridge/" 2>/dev/null || echo "Bridge script not found"

# 3. Capture current ChatGPT terminal state
echo "💻 [STATE] Capturing ChatGPT bridge terminal state..."
cat > "${TEMP_DIR}/chatgpt-terminal-state.json" << EOF
{
  "timestamp": "$(date -u -Iseconds)",
  "terminal_type": "chatgpt_bridge",
  "working_directory": "$(pwd)",
  "git_branch": "$(git branch --show-current 2>/dev/null || echo 'null')",
  "git_status": "$(git status --porcelain 2>/dev/null || echo '')",
  "environment_vars": {
    "S3_PROJECT": "${S3_PROJECT:-unset}",
    "S3_GROUP": "${S3_GROUP:-chatgpt}",
    "S3_ROLE": "${S3_ROLE:-bridge}",
    "FLYOPS_SIGNING_KEY": "${FLYOPS_SIGNING_KEY:+SET}",
    "NODE_ENV": "${NODE_ENV:-production}"
  },
  "chatgpt_integration": {
    "desktop_app_running": $(ps aux | grep ChatGPT.app | grep -v grep | wc -l),
    "bridge_processes": $(ps aux | grep chatgpt-s3-bridge | grep -v grep | wc -l),
    "coordination_active": true
  },
  "bridge_status": "$(node scripts/chatgpt-s3-bridge.js status 2>/dev/null | grep -o 'operational\\|partial\\|inactive' || echo 'unknown')",
  "coordinated_terminals": $(ps aux | grep -E "(terminal|tmux|collab)" | grep -v grep | wc -l),
  "backup_id": "${BACKUP_NAME}",
  "description": "${DESCRIPTION}"
}
EOF

# 4. Create ChatGPT bridge restore script
echo "🔄 [RESTORE] Creating ChatGPT bridge restore script..."
cat > "${TEMP_DIR}/restore-chatgpt-instance.sh" << 'EOF'
#!/bin/bash
# S³ ChatGPT Bridge Instance Restore Script
echo "🔄 Restoring S³ ChatGPT bridge terminal instance..."

# Check if we're in the right directory
if [[ ! -d "scripts" ]] || [[ ! -f "package.json" ]]; then
    echo "❌ Please run this from the AiCan_2.0 root directory"
    exit 1
fi

# Copy files back
echo "📂 Restoring files..."
cp -rf scripts/* scripts/ 2>/dev/null || true
cp -rf services/* services/ 2>/dev/null || true
cp -rf bin/* bin/ 2>/dev/null || true
cp -rf config/.env* . 2>/dev/null || true
cp -rf config/package*.json . 2>/dev/null || true
cp -rf bridge/* scripts/ 2>/dev/null || true

# Make scripts executable
chmod +x scripts/*.sh scripts/*.js bin/* 2>/dev/null || true

# Install dependencies if needed
echo "📦 Installing dependencies..."
npm install

# Set up ChatGPT bridge environment
echo "🌉 Setting up ChatGPT bridge environment..."
export S3_PROJECT=aican
export S3_GROUP=chatgpt
export S3_ROLE=bridge

# Try to start bridge
echo "🚀 Starting ChatGPT S³ bridge..."
if command -v node >/dev/null && [[ -f "scripts/chatgpt-s3-bridge.js" ]]; then
    echo "✅ Bridge script available"
    echo "   To start: node scripts/chatgpt-s3-bridge.js start"
    echo "   To check status: node scripts/chatgpt-s3-bridge.js status"
else
    echo "⚠️  Bridge script not found - may need manual setup"
fi

echo "✅ S³ ChatGPT bridge instance restored! You may need to:"
echo "   1. Start ChatGPT Desktop application"
echo "   2. Start S³ coordination: node scripts/s3-coordinator.js assess"
echo "   3. Start bridge: node scripts/chatgpt-s3-bridge.js start"
echo "   4. Verify coordination: node scripts/chatgpt-s3-bridge.js status"
echo "   5. Verify environment variables"

echo "📊 Current bridge directory contents:"
ls -la scripts/chatgpt-* 2>/dev/null || echo "No ChatGPT scripts found"
EOF

chmod +x "${TEMP_DIR}/restore-chatgpt-instance.sh"

# 5. Create compressed archive
echo "🗜️ [ARCHIVE] Creating compressed archive..."
cd "$HOME/tmp"
tar -czf "${BACKUP_NAME}.tar.gz" "${BACKUP_NAME}/"

# 6. Copy to Google Drive ChatGPT folder
echo "☁️ [DRIVE] Uploading to Google Drive ChatGPT folder..."
mkdir -p "${DRIVE_PATH}"
cp "${BACKUP_NAME}.tar.gz" "${DRIVE_PATH}/"
echo "✅ Successfully uploaded to: ${DRIVE_PATH}"

# 7. Also keep a local copy in AiCan directory
cp "${BACKUP_NAME}.tar.gz" "${BASE_DIR}/"
echo "📁 Local copy: ${BASE_DIR}/${BACKUP_NAME}.tar.gz"

# 8. Cleanup
rm -rf "${TEMP_DIR}"
rm -f "${BACKUP_NAME}.tar.gz"

# 9. Generate quick access command
echo "⚡ [SHORTCUT] Quick restore command:"
echo "cd /Users/nguythe/AiCan_2.0 && tar -xzf ${BACKUP_NAME}.tar.gz && cd ${BACKUP_NAME} && ./restore-chatgpt-instance.sh"

# 10. Final summary
echo ""
echo "🎉 [COMPLETE] S³ CHATGPT Bridge Terminal Instance Backup Complete!"
echo "📦 Archive: ${BACKUP_NAME}.tar.gz"
echo "📊 Size: $(ls -lh ${BASE_DIR}/${BACKUP_NAME}.tar.gz 2>/dev/null | awk '{print $5}' || echo 'unknown')"
echo "🏷️  Backup ID: ${BACKUP_NAME}"
echo "⏰ Timestamp: $(date)"
echo ""
echo "✅ Ready for ChatGPT bridge terminal coordination restoration!"

# Send coordination message if S³ is active
if command -v node >/dev/null && [[ -f "${BASE_DIR}/scripts/s3-bus-pub.js" ]]; then
    cd "${BASE_DIR}"
    export FLYOPS_SIGNING_KEY=${FLYOPS_SIGNING_KEY:-a1b2c3d4e5f6789abcdef0123456789abcdef0123456789abcdef0123456789ab}
    export S3_PROJECT=${S3_PROJECT:-aican}
    export S3_GROUP=chatgpt
    node scripts/s3-bus-pub.js "{\"type\":\"backup.complete\",\"terminal\":\"chatgpt\",\"backup_id\":\"${BACKUP_NAME}\",\"description\":\"${DESCRIPTION}\",\"timestamp\":\"${TIMESTAMP}\"}" 2>/dev/null || echo "S³ coordination message not sent"
fi
