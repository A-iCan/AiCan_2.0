#!/bin/bash
# S² Synergy System Terminal Instance Backup to Google Drive - Claude Code
# Usage: ./save-to-drive-claude.sh [optional-description]

set -e

# Configuration
TIMESTAMP=$(date -u +%Y-%m-%d-%H%M%S)
DESCRIPTION=${1:-"terminal-session"}
BACKUP_NAME="s2-claude-${DESCRIPTION}-${TIMESTAMP}"
BASE_DIR="/Users/nguythe/AiCan_2.0"
TEMP_DIR="$HOME/tmp/${BACKUP_NAME}"
DRIVE_PATH="/Users/nguythe/Library/CloudStorage/GoogleDrive-theanhbach@gmail.com/My Drive/AiCan/Dev"

echo "🚀 [S²-BACKUP-CLAUDE] Starting complete Claude Code terminal instance backup..."
echo "📅 Timestamp: ${TIMESTAMP}"
echo "📝 Description: ${DESCRIPTION}"
echo "📁 Backup Name: ${BACKUP_NAME}"

# Create temporary backup directory
mkdir -p "${TEMP_DIR}"
cd "${BASE_DIR}"

# 1. Create comprehensive documentation
echo "📋 [DOCS] Creating comprehensive documentation..."
cat > "${TEMP_DIR}/backup-manifest.md" << EOF
# S² Synergy System Terminal Instance Backup - CLAUDE CODE
**Timestamp**: $(date -u +%Y-%m-%d\ %H:%M:%S) UTC
**Description**: ${DESCRIPTION}
**Backup ID**: ${BACKUP_NAME}
**Terminal Session**: Complete S² Synergy System Claude Code coordination instance

## Claude Code Integration Status at Backup
\`\`\`bash
$(node scripts/s3-coordinator.js assess 2>/dev/null || echo "S² coordinator not available")
\`\`\`

## Active Claude Code Processes
\`\`\`bash
$(ps aux | grep -E "(claude|code|agent)" | grep -v grep || echo "No matching Claude Code processes found")
\`\`\`

## Environment Configuration
- S² Project: \${S3_PROJECT:-aican}
- S² Group: \${S3_GROUP:-claude}
- Working Directory: $(pwd)
- Git Branch: $(git branch --show-current 2>/dev/null || echo "not in git repo")
- Git Status: $(git status --porcelain 2>/dev/null | wc -l | tr -d ' ') modified files

## Claude Code Commands Status
\`\`\`bash
$(ls -la .claude/commands/ 2>/dev/null || echo "Claude commands not found")
\`\`\`

## Code Generation History
\`\`\`bash
$(find . -name "*.generated*" -o -name "*claude*" | head -10 2>/dev/null || echo "No generated files found")
\`\`\`

## S² Coordination Commands
\`\`\`bash
$(ls -la .claude/commands/s3/ 2>/dev/null || echo "S² commands not found")
\`\`\`
EOF

# 2. Copy all S² coordination files + Claude Code-specific
echo "📂 [FILES] Copying S² Claude Code coordination files..."
mkdir -p "${TEMP_DIR}/scripts"
mkdir -p "${TEMP_DIR}/services"
mkdir -p "${TEMP_DIR}/bin"
mkdir -p "${TEMP_DIR}/config"
mkdir -p "${TEMP_DIR}/claude"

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
cp -f .claude* "${TEMP_DIR}/config/" 2>/dev/null || echo "No Claude config found"

# Claude Code specific files
cp -rf .claude/ "${TEMP_DIR}/claude/" 2>/dev/null || echo "Claude directory not found"

# 3. Capture current Claude Code terminal state
echo "💻 [STATE] Capturing Claude Code terminal state..."
cat > "${TEMP_DIR}/claude-terminal-state.json" << EOF
{
  "timestamp": "$(date -u -Iseconds)",
  "terminal_type": "claude_code",
  "working_directory": "$(pwd)",
  "git_branch": "$(git branch --show-current 2>/dev/null || echo 'null')",
  "git_status": "$(git status --porcelain 2>/dev/null || echo '')",
  "environment_vars": {
    "S3_PROJECT": "${S3_PROJECT:-unset}",
    "S3_GROUP": "${S3_GROUP:-claude}",
    "S3_ROLE": "${S3_ROLE:-coordinator}",
    "FLYOPS_SIGNING_KEY": "${FLYOPS_SIGNING_KEY:+SET}",
    "NODE_ENV": "${NODE_ENV:-development}"
  },
  "claude_integration": {
    "commands_available": $(find .claude/commands -name "*.md" 2>/dev/null | wc -l),
    "s3_commands": $(find .claude/commands/s3 -name "*.md" 2>/dev/null | wc -l),
    "project_config": $(test -f .claude.json && echo 'configured' || echo 'not_configured')
  },
  "s3_coordination": {
    "coordinator_active": $(ps aux | grep s3-coordinator | grep -v grep | wc -l),
    "collab_agents": $(ps aux | grep collab-agent | grep -v grep | wc -l),
    "registry_active": $(ps aux | grep s3-registry | grep -v grep | wc -l)
  },
  "code_generation": {
    "generated_files": $(find . -name "*.generated*" 2>/dev/null | wc -l),
    "claude_artifacts": $(find . -name "*claude*" -type f 2>/dev/null | wc -l)
  },
  "backup_id": "${BACKUP_NAME}",
  "description": "${DESCRIPTION}"
}
EOF

# 4. Create Claude Code restore script
echo "🔄 [RESTORE] Creating Claude Code restore script..."
cat > "${TEMP_DIR}/restore-claude-instance.sh" << 'EOF'
#!/bin/bash
# S² Synergy System Claude Code Instance Restore Script
echo "🔄 Restoring S² Synergy System Claude Code terminal instance..."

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
cp -rf config/.claude* . 2>/dev/null || true
cp -rf claude/ .claude/ 2>/dev/null || true

# Make scripts executable
chmod +x scripts/*.sh scripts/*.js bin/* 2>/dev/null || true

# Install dependencies if needed
echo "📦 Installing dependencies..."
npm install

# Set up Claude Code environment
echo "🤖 Setting up Claude Code environment..."
export S3_PROJECT=aican
export S3_GROUP=claude
export S3_ROLE=coordinator

# Verify Claude configuration
echo "⚙️  Verifying Claude Code configuration..."
if [[ -f ".claude.json" ]]; then
    echo "✅ Claude configuration found"
else
    echo "⚠️  Claude configuration missing - may need manual setup"
fi

# Verify Claude commands
echo "📋 Verifying Claude commands..."
if [[ -d ".claude/commands" ]]; then
    echo "✅ Claude commands directory found"
    echo "   Available commands: $(find .claude/commands -name "*.md" | wc -l)"
    echo "   S² commands: $(find .claude/commands/s3 -name "*.md" 2>/dev/null | wc -l)"
else
    echo "⚠️  Claude commands directory missing"
fi

# Try to start coordination
echo "🔗 Starting S² coordination..."
if command -v node >/dev/null && [[ -f "scripts/s3-coordinator.js" ]]; then
    echo "✅ S² coordinator available"
    echo "   To assess: node scripts/s3-coordinator.js assess"
    echo "   To test: node scripts/s3-coordinator.js test health"
else
    echo "⚠️  S² coordinator not found - may need manual setup"
fi

echo "✅ S² Synergy System Claude Code instance restored! You may need to:"
echo "   1. Verify Claude Code CLI is working"
echo "   2. Start S² coordination: node scripts/s3-coordinator.js assess"
echo "   3. Start collab agents: node scripts/collab-agent.js"
echo "   4. Test Claude commands in .claude/commands/"
echo "   5. Verify environment variables"

echo "📊 Current Claude Code directory contents:"
ls -la .claude/ 2>/dev/null || echo "No .claude directory found"
ls -la scripts/s3-* | head -5
EOF

chmod +x "${TEMP_DIR}/restore-claude-instance.sh"

# 5. Create compressed archive
echo "🗜️ [ARCHIVE] Creating compressed archive..."
cd "$HOME/tmp"
tar -czf "${BACKUP_NAME}.tar.gz" "${BACKUP_NAME}/"

# 6. Copy to Google Drive Claude Code folder
echo "☁️ [DRIVE] Uploading to Google Drive Claude Code folder..."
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
echo "cd /Users/nguythe/AiCan_2.0 && tar -xzf ${BACKUP_NAME}.tar.gz && cd ${BACKUP_NAME} && ./restore-claude-instance.sh"

# 10. Final summary
echo ""
echo "🎉 [COMPLETE] S² SYNERGY SYSTEM CLAUDE CODE Terminal Instance Backup Complete!"
echo "📦 Archive: ${BACKUP_NAME}.tar.gz"
echo "📊 Size: $(ls -lh ${BASE_DIR}/${BACKUP_NAME}.tar.gz 2>/dev/null | awk '{print $5}' || echo 'unknown')"
echo "🏷️  Backup ID: ${BACKUP_NAME}"
echo "⏰ Timestamp: $(date)"
echo ""
echo "✅ Ready for Claude Code terminal coordination restoration!"

# Send coordination message if S³ is active
if command -v node >/dev/null && [[ -f "${BASE_DIR}/scripts/s3-bus-pub.js" ]]; then
    cd "${BASE_DIR}"
    export FLYOPS_SIGNING_KEY=${FLYOPS_SIGNING_KEY:-a1b2c3d4e5f6789abcdef0123456789abcdef0123456789abcdef0123456789ab}
    export S3_PROJECT=${S3_PROJECT:-aican}
    export S3_GROUP=claude
    node scripts/s3-bus-pub.js "{\"type\":\"backup.complete\",\"terminal\":\"claude\",\"backup_id\":\"${BACKUP_NAME}\",\"description\":\"${DESCRIPTION}\",\"timestamp\":\"${TIMESTAMP}\"}" 2>/dev/null || echo "S² coordination message not sent"
fi
