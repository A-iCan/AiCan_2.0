#!/bin/bash
# S³ Terminal Instance Backup to Google Drive - Fly
# Usage: ./save-to-drive-fly.sh [optional-description]

set -e

# Configuration
TIMESTAMP=$(date -u +%Y-%m-%d-%H%M%S)
DESCRIPTION=${1:-"terminal-session"}
BACKUP_NAME="s3-fly-${DESCRIPTION}-${TIMESTAMP}"
BASE_DIR="/Users/nguythe/AiCan_2.0"
TEMP_DIR="$HOME/tmp/${BACKUP_NAME}"
DRIVE_PATH="/Users/nguythe/Library/CloudStorage/GoogleDrive-theanhbach.6594@gmail.com/My Drive/[A]iCan/Dev/Fly"

echo "🚀 [S³-BACKUP] Starting complete terminal instance backup..."
echo "📅 Timestamp: ${TIMESTAMP}"
echo "📝 Description: ${DESCRIPTION}"
echo "📁 Backup Name: ${BACKUP_NAME}"

# Create temporary backup directory
mkdir -p "${TEMP_DIR}"
cd "${BASE_DIR}"

# 1. Create comprehensive documentation
echo "📋 [DOCS] Creating comprehensive documentation..."
cat > "${TEMP_DIR}/backup-manifest.md" << EOF
# S³ Terminal Instance Backup
**Timestamp**: $(date -u +%Y-%m-%d\ %H:%M:%S) UTC
**Description**: ${DESCRIPTION}
**Backup ID**: ${BACKUP_NAME}
**Terminal Session**: Complete S³ coordination instance

## System Status at Backup
\`\`\`bash
$(node scripts/s3-coordinator.js assess 2>/dev/null || echo "S³ coordinator not available")
\`\`\`

## Active Processes
\`\`\`bash
$(ps aux | grep -E "(collab-agent|s3-registry|node.*scripts)" | grep -v grep || echo "No matching processes found")
\`\`\`

## Environment Configuration
- S³ Project: \${S3_PROJECT:-aican}
- S³ Group: \${S3_GROUP:-fly}
- Working Directory: $(pwd)
- Git Branch: $(git branch --show-current 2>/dev/null || echo "not in git repo")
- Git Status: $(git status --porcelain 2>/dev/null | wc -l | tr -d ' ') modified files

## Network Status
\`\`\`bash
$(curl -s http://localhost:3007/api/health 2>/dev/null || echo "Local server not responding")
\`\`\`

## File Structure
\`\`\`
$(ls -la scripts/ 2>/dev/null | head -20)
\`\`\`
EOF

# 2. Copy all S³ coordination files
echo "📂 [FILES] Copying S³ coordination files..."
mkdir -p "${TEMP_DIR}/scripts"
mkdir -p "${TEMP_DIR}/services"
mkdir -p "${TEMP_DIR}/bin"
mkdir -p "${TEMP_DIR}/config"

# Core scripts
cp -f scripts/s3-* "${TEMP_DIR}/scripts/" 2>/dev/null || echo "Some s3-* scripts not found"
cp -f scripts/collab-* "${TEMP_DIR}/scripts/" 2>/dev/null || echo "Some collab-* scripts not found"
cp -f scripts/chatgpt-* "${TEMP_DIR}/scripts/" 2>/dev/null || echo "ChatGPT bridge not found"

# Services
cp -rf services/synergy-hub/ "${TEMP_DIR}/services/" 2>/dev/null || echo "Synergy hub not found"

# Binaries and tools
cp -f bin/s3ctl "${TEMP_DIR}/bin/" 2>/dev/null || echo "s3ctl not found"

# Configuration files
cp -f .env* "${TEMP_DIR}/config/" 2>/dev/null || echo "No .env files found"
cp -f package*.json "${TEMP_DIR}/config/" 2>/dev/null || echo "No package files found"

# 3. Capture current terminal state
echo "💻 [STATE] Capturing terminal state..."
cat > "${TEMP_DIR}/terminal-state.json" << EOF
{
  "timestamp": "$(date -u -Iseconds)",
  "working_directory": "$(pwd)",
  "git_branch": "$(git branch --show-current 2>/dev/null || echo 'null')",
  "git_status": "$(git status --porcelain 2>/dev/null || echo '')",
  "environment_vars": {
    "S3_PROJECT": "${S3_PROJECT:-unset}",
    "S3_GROUP": "${S3_GROUP:-unset}",
    "S3_ROLE": "${S3_ROLE:-unset}",
    "FLYOPS_SIGNING_KEY": "${FLYOPS_SIGNING_KEY:+SET}",
    "NODE_ENV": "${NODE_ENV:-unset}"
  },
  "running_processes": $(ps aux | grep -E "(collab-agent|s3-registry|node.*scripts)" | grep -v grep | wc -l),
  "network_status": {
    "local_3007": "$(curl -s -o /dev/null -w '%{http_code}' http://localhost:3007/api/health 2>/dev/null || echo '000')",
    "local_8080": "$(curl -s -o /dev/null -w '%{http_code}' http://localhost:8080/health 2>/dev/null || echo '000')"
  },
  "backup_id": "${BACKUP_NAME}",
  "description": "${DESCRIPTION}"
}
EOF

# 4. Create restore script
echo "🔄 [RESTORE] Creating restore script..."
cat > "${TEMP_DIR}/restore-instance.sh" << 'EOF'
#!/bin/bash
# S³ Instance Restore Script
echo "🔄 Restoring S³ terminal instance..."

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

# Make scripts executable
chmod +x scripts/*.sh scripts/*.js bin/* 2>/dev/null || true

# Install dependencies if package.json was restored
if [[ -f "config/package.json" ]]; then
    echo "📦 Installing dependencies..."
    npm install
fi

# Restore environment (user should manually verify)
echo "⚠️  Please manually verify environment variables in .env files"
echo "✅ S³ instance restored! You may need to:"
echo "   1. Restart S³ coordination: node scripts/s3-coordinator.js assess"
echo "   2. Start collab agents: node scripts/collab-agent.js"
echo "   3. Verify environment variables"

echo "📊 Current directory contents:"
ls -la scripts/ | head -10
EOF

chmod +x "${TEMP_DIR}/restore-instance.sh"

# 5. Create compressed archive
echo "🗜️ [ARCHIVE] Creating compressed archive..."
cd "$HOME/tmp"
tar -czf "${BACKUP_NAME}.tar.gz" "${BACKUP_NAME}/"

# 6. Try multiple Google Drive paths
echo "☁️ [DRIVE] Uploading to Google Drive..."

# Common Google Drive paths to try
DRIVE_PATHS=(
    "/Users/nguythe/Library/CloudStorage/GoogleDrive-theanhbach.6594@gmail.com/My Drive/[A]iCan/Dev/Fly"
    "/Users/nguythe/Google Drive/[A]iCan/Dev/Fly"
    "/Users/nguythe/GoogleDrive/[A]iCan/Dev/Fly"
    "/Users/nguythe/Desktop/GoogleDrive-Backup"
)

UPLOADED=false
for drive_path in "${DRIVE_PATHS[@]}"; do
    if mkdir -p "${drive_path}" 2>/dev/null && cp "${BACKUP_NAME}.tar.gz" "${drive_path}/" 2>/dev/null; then
        echo "✅ Successfully uploaded to: ${drive_path}"
        UPLOADED=true
        break
    fi
done

# Fallback to desktop
if [[ "${UPLOADED}" != "true" ]]; then
    echo "⚠️ Google Drive not accessible, saving to Desktop..."
    mkdir -p "/Users/nguythe/Desktop/S3-Backups-Fly"
    cp "${BACKUP_NAME}.tar.gz" "/Users/nguythe/Desktop/S3-Backups-Fly/"
    echo "📁 Backup saved to: ~/Desktop/S3-Backups-Fly/${BACKUP_NAME}.tar.gz"
fi

# 7. Also keep a local copy in AiCan directory
cp "${BACKUP_NAME}.tar.gz" "${BASE_DIR}/"
echo "📁 Local copy: ${BASE_DIR}/${BACKUP_NAME}.tar.gz"

# 8. Cleanup
rm -rf "${TEMP_DIR}"
rm -f "${BACKUP_NAME}.tar.gz"

# 9. Generate quick access command
echo "⚡ [SHORTCUT] Quick restore command:"
echo "cd /Users/nguythe/AiCan_2.0 && tar -xzf ${BACKUP_NAME}.tar.gz && cd ${BACKUP_NAME} && ./restore-instance.sh"

# 10. Final summary
echo ""
echo "🎉 [COMPLETE] S³ Terminal Instance Backup Complete!"
echo "📦 Archive: ${BACKUP_NAME}.tar.gz"
echo "📊 Size: $(ls -lh ${BASE_DIR}/${BACKUP_NAME}.tar.gz 2>/dev/null | awk '{print $5}' || echo 'unknown')"
echo "🏷️  Backup ID: ${BACKUP_NAME}"
echo "⏰ Timestamp: $(date)"
echo ""
echo "✅ Ready for terminal coordination restoration!"

# Send coordination message if S³ is active
if command -v node >/dev/null && [[ -f "${BASE_DIR}/scripts/s3-bus-pub.js" ]]; then
    cd "${BASE_DIR}"
    export FLYOPS_SIGNING_KEY=${FLYOPS_SIGNING_KEY:-a1b2c3d4e5f6789abcdef0123456789abcdef0123456789abcdef0123456789ab}
    export S3_PROJECT=${S3_PROJECT:-aican}
    export S3_GROUP=fly
    node scripts/s3-bus-pub.js "{\"type\":\"backup.complete\",\"backup_id\":\"${BACKUP_NAME}\",\"description\":\"${DESCRIPTION}\",\"timestamp\":\"${TIMESTAMP}\"}" 2>/dev/null || echo "S³ coordination message not sent"
fi
EOF
