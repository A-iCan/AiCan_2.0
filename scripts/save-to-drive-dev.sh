#!/bin/bash
# S³ Terminal Instance Backup to Google Drive - Dev
# Usage: ./save-to-drive-dev.sh [optional-description]

set -e

# Configuration
TIMESTAMP=$(date -u +%Y-%m-%d-%H%M%S)
DESCRIPTION=${1:-"terminal-session"}
BACKUP_NAME="s3-dev-${DESCRIPTION}-${TIMESTAMP}"
BASE_DIR="/Users/nguythe/AiCan_2.0"
TEMP_DIR="$HOME/tmp/${BACKUP_NAME}"
DRIVE_PATH="/Users/nguythe/Library/CloudStorage/GoogleDrive-theanhbach.6594@gmail.com/My Drive/[A]iCan/Dev"

echo "🚀 [S³-BACKUP-DEV] Starting complete dev terminal instance backup..."
echo "📅 Timestamp: ${TIMESTAMP}"
echo "📝 Description: ${DESCRIPTION}"
echo "📁 Backup Name: ${BACKUP_NAME}"

# Create temporary backup directory
mkdir -p "${TEMP_DIR}"
cd "${BASE_DIR}"

# 1. Create comprehensive documentation
echo "📋 [DOCS] Creating comprehensive documentation..."
cat > "${TEMP_DIR}/backup-manifest.md" << EOF
# S³ Terminal Instance Backup - DEV
**Timestamp**: $(date -u +%Y-%m-%d\ %H:%M:%S) UTC
**Description**: ${DESCRIPTION}
**Backup ID**: ${BACKUP_NAME}
**Terminal Session**: Complete S³ DEV coordination instance

## System Status at Backup
\`\`\`bash
$(node scripts/s3-coordinator.js assess 2>/dev/null || echo "S³ coordinator not available")
\`\`\`

## Active Dev Processes
\`\`\`bash
$(ps aux | grep -E "(dev|builder|npm.*build)" | grep -v grep || echo "No matching dev processes found")
\`\`\`

## Environment Configuration
- S³ Project: \${S3_PROJECT:-aican}
- S³ Group: \${S3_GROUP:-dev}
- Working Directory: $(pwd)
- Git Branch: $(git branch --show-current 2>/dev/null || echo "not in git repo")
- Git Status: $(git status --porcelain 2>/dev/null | wc -l | tr -d ' ') modified files

## Build Status
\`\`\`bash
$(npm run build --dry-run 2>/dev/null || echo "Build tools not available")
\`\`\`

## Test Status
\`\`\`bash
$(npm test --dry-run 2>/dev/null || echo "Test suite not configured")
\`\`\`
EOF

# 2. Copy all S³ coordination files + dev-specific
echo "📂 [FILES] Copying S³ dev coordination files..."
mkdir -p "${TEMP_DIR}/scripts"
mkdir -p "${TEMP_DIR}/services"
mkdir -p "${TEMP_DIR}/bin"
mkdir -p "${TEMP_DIR}/config"
mkdir -p "${TEMP_DIR}/build"

# Core scripts
cp -f scripts/s3-* "${TEMP_DIR}/scripts/" 2>/dev/null || echo "Some s3-* scripts not found"
cp -f scripts/collab-* "${TEMP_DIR}/scripts/" 2>/dev/null || echo "Some collab-* scripts not found"

# Services
cp -rf services/synergy-hub/ "${TEMP_DIR}/services/" 2>/dev/null || echo "Synergy hub not found"

# Binaries and tools
cp -f bin/s3ctl "${TEMP_DIR}/bin/" 2>/dev/null || echo "s3ctl not found"

# Configuration files
cp -f .env* "${TEMP_DIR}/config/" 2>/dev/null || echo "No .env files found"
cp -f package*.json "${TEMP_DIR}/config/" 2>/dev/null || echo "No package files found"
cp -f tsconfig*.json "${TEMP_DIR}/config/" 2>/dev/null || echo "No TypeScript config found"
cp -f webpack*.js "${TEMP_DIR}/config/" 2>/dev/null || echo "No webpack config found"

# Build artifacts
cp -rf dist/ "${TEMP_DIR}/build/" 2>/dev/null || echo "No dist folder found"
cp -rf build/ "${TEMP_DIR}/build/" 2>/dev/null || echo "No build folder found"

# 3. Capture current dev terminal state
echo "💻 [STATE] Capturing dev terminal state..."
cat > "${TEMP_DIR}/dev-terminal-state.json" << EOF
{
  "timestamp": "$(date -u -Iseconds)",
  "terminal_type": "development",
  "working_directory": "$(pwd)",
  "git_branch": "$(git branch --show-current 2>/dev/null || echo 'null')",
  "git_status": "$(git status --porcelain 2>/dev/null || echo '')",
  "environment_vars": {
    "S3_PROJECT": "${S3_PROJECT:-unset}",
    "S3_GROUP": "${S3_GROUP:-dev}",
    "S3_ROLE": "${S3_ROLE:-builder}",
    "FLYOPS_SIGNING_KEY": "${FLYOPS_SIGNING_KEY:+SET}",
    "NODE_ENV": "${NODE_ENV:-development}"
  },
  "npm_scripts": $(cat package.json 2>/dev/null | jq '.scripts // {}' || echo '{}'),
  "dependencies": $(cat package.json 2>/dev/null | jq '.dependencies // {}' || echo '{}'),
  "dev_processes": $(ps aux | grep -E "(dev|builder|npm.*build)" | grep -v grep | wc -l),
  "build_status": "$(test -d dist && echo 'built' || echo 'not_built')",
  "backup_id": "${BACKUP_NAME}",
  "description": "${DESCRIPTION}"
}
EOF

# 4. Create dev restore script
echo "🔄 [RESTORE] Creating dev restore script..."
cat > "${TEMP_DIR}/restore-dev-instance.sh" << 'EOF'
#!/bin/bash
# S³ Dev Instance Restore Script
echo "🔄 Restoring S³ dev terminal instance..."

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
cp -rf config/tsconfig*.json . 2>/dev/null || true
cp -rf config/webpack*.js . 2>/dev/null || true

# Restore build artifacts
cp -rf build/* . 2>/dev/null || true

# Make scripts executable
chmod +x scripts/*.sh scripts/*.js bin/* 2>/dev/null || true

# Install dependencies
echo "📦 Installing dependencies..."
npm install

# Set up dev environment
echo "🛠️  Setting up dev environment..."
export S3_PROJECT=aican
export S3_GROUP=dev
export S3_ROLE=builder

# Try to build
echo "🔨 Running build..."
npm run build 2>/dev/null || echo "⚠️  Build failed - may need manual intervention"

echo "✅ S³ dev instance restored! You may need to:"
echo "   1. Start S³ coordination: node scripts/s3-coordinator.js assess"
echo "   2. Start dev agents: S3_GROUP=dev node scripts/collab-agent.js"
echo "   3. Run dev server: npm run dev"
echo "   4. Verify environment variables"

echo "📊 Current dev directory contents:"
ls -la scripts/ | head -10
EOF

chmod +x "${TEMP_DIR}/restore-dev-instance.sh"

# 5. Create compressed archive
echo "🗜️ [ARCHIVE] Creating compressed archive..."
cd "$HOME/tmp"
tar -czf "${BACKUP_NAME}.tar.gz" "${BACKUP_NAME}/"

# 6. Copy to Google Drive Dev folder
echo "☁️ [DRIVE] Uploading to Google Drive Dev folder..."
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
echo "cd /Users/nguythe/AiCan_2.0 && tar -xzf ${BACKUP_NAME}.tar.gz && cd ${BACKUP_NAME} && ./restore-dev-instance.sh"

# 10. Final summary
echo ""
echo "🎉 [COMPLETE] S³ DEV Terminal Instance Backup Complete!"
echo "📦 Archive: ${BACKUP_NAME}.tar.gz"
echo "📊 Size: $(ls -lh ${BASE_DIR}/${BACKUP_NAME}.tar.gz 2>/dev/null | awk '{print $5}' || echo 'unknown')"
echo "🏷️  Backup ID: ${BACKUP_NAME}"
echo "⏰ Timestamp: $(date)"
echo ""
echo "✅ Ready for dev terminal coordination restoration!"

# Send coordination message if S³ is active
if command -v node >/dev/null && [[ -f "${BASE_DIR}/scripts/s3-bus-pub.js" ]]; then
    cd "${BASE_DIR}"
    export FLYOPS_SIGNING_KEY=${FLYOPS_SIGNING_KEY:-a1b2c3d4e5f6789abcdef0123456789abcdef0123456789abcdef0123456789ab}
    export S3_PROJECT=${S3_PROJECT:-aican}
    export S3_GROUP=dev
    node scripts/s3-bus-pub.js "{\"type\":\"backup.complete\",\"terminal\":\"dev\",\"backup_id\":\"${BACKUP_NAME}\",\"description\":\"${DESCRIPTION}\",\"timestamp\":\"${TIMESTAMP}\"}" 2>/dev/null || echo "S³ coordination message not sent"
fi
