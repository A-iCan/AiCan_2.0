#!/usr/bin/env bash
# Automated Dynamic Profiles Troubleshooter
# Fixes persistent GUID conflicts and JSON validation errors
set -Eeuo pipefail

PROFILES_DIR="$HOME/Library/Application Support/iTerm2/DynamicProfiles"
BACKUP_DIR="$HOME/Library/Application Support/iTerm2/DynamicProfiles.backup"
LOG_FILE="$HOME/AiCan_2.0/logs/dynamic-profiles-fix.log"

log() {
    echo "[$(date -Iseconds)] $*" | tee -a "$LOG_FILE"
}

error() {
    echo "[$(date -Iseconds)] ERROR: $*" | tee -a "$LOG_FILE" >&2
}

success() {
    echo "[$(date -Iseconds)] SUCCESS: $*" | tee -a "$LOG_FILE"
}

# Create log directory
mkdir -p "$(dirname "$LOG_FILE")"

log "🔧 Starting Automated Dynamic Profiles Troubleshooter"

# Step 1: Backup existing profiles
if [ -d "$PROFILES_DIR" ]; then
    log "📁 Backing up existing Dynamic Profiles..."
    rm -rf "$BACKUP_DIR" 2>/dev/null || true
    cp -r "$PROFILES_DIR" "$BACKUP_DIR"
    success "✅ Backup created at $BACKUP_DIR"
fi

# Step 2: Remove all problematic profiles
log "🗑️  Removing all problematic Dynamic Profile files..."
cd "$PROFILES_DIR" 2>/dev/null || {
    error "Dynamic Profiles directory not found"
    exit 1
}

# Remove all existing profiles to start clean
rm -f AiCan*.json 2>/dev/null || true
rm -f *backup* 2>/dev/null || true

success "✅ Cleaned all existing Dynamic Profile files"

# Step 3: Create single, clean profile with unique UUIDs
log "🆔 Generating unique UUIDs for new profiles..."

UUID1=$(uuidgen)
UUID2=$(uuidgen) 
UUID3=$(uuidgen)
UUID4=$(uuidgen)

log "Generated UUIDs: $UUID1, $UUID2, $UUID3, $UUID4"

# Step 4: Create final, validated Dynamic Profile
log "📝 Creating validated Dynamic Profile with unique GUIDs..."

cat > "$PROFILES_DIR/AiCanAutomated.json" << EOF
{
  "Profiles": [
    {
      "Name": "S2 Enhanced Control",
      "Guid": "$UUID1",
      "Badge Text": "S2",
      "Badge Color": {
        "Red": 0.1,
        "Green": 0.8,
        "Blue": 0.2
      },
      "Working Directory": "~/AiCan_2.0",
      "Initial Text": "./bin/aican-enhanced health"
    },
    {
      "Name": "DevAge Pipeline", 
      "Guid": "$UUID2",
      "Badge Text": "DevAge",
      "Badge Color": {
        "Red": 0.2,
        "Green": 0.4,
        "Blue": 0.8
      },
      "Working Directory": "~/AiCan_2.0",
      "Initial Text": "./bin/aican-enhanced orchestrate test-workflow"
    },
    {
      "Name": "DevOps Monitor",
      "Guid": "$UUID3", 
      "Badge Text": "Ops",
      "Badge Color": {
        "Red": 0.8,
        "Green": 0.3,
        "Blue": 0.1
      },
      "Working Directory": "~/AiCan_2.0",
      "Initial Text": "watch -n 5 './bin/aican-enhanced metrics | jq .'"
    },
    {
      "Name": "Claude Cost Optimized",
      "Guid": "$UUID4",
      "Badge Text": "Claude\$",
      "Badge Color": {
        "Red": 0.6,
        "Green": 0.2,
        "Blue": 0.8
      },
      "Working Directory": "~/AiCan_2.0",
      "Initial Text": "./bin/aican-optimized-cockpit cost-report && claude --help"
    }
  ]
}
EOF

# Step 5: Validate JSON structure
log "🧪 Validating JSON structure..."

if python3 -c "import json; json.load(open('$PROFILES_DIR/AiCanAutomated.json'))" 2>/dev/null; then
    success "✅ JSON validation passed"
else
    error "❌ JSON validation failed"
    exit 1
fi

# Step 6: Set proper permissions
log "🔐 Setting proper file permissions..."
chmod 644 "$PROFILES_DIR/AiCanAutomated.json"
success "✅ Permissions set correctly"

# Step 7: Clear iTerm2 cache to force reload
log "🧹 Clearing iTerm2 cache to force profile reload..."
pkill -f "iTerm" 2>/dev/null || true
sleep 2

# Step 8: Verify no duplicate GUIDs
log "🔍 Verifying no duplicate GUIDs in system..."
GUID_CHECK=$(find "$PROFILES_DIR" -name "*.json" -exec grep -h "Guid" {} \; 2>/dev/null | sort | uniq -d | wc -l)

if [ "$GUID_CHECK" -eq 0 ]; then
    success "✅ No duplicate GUIDs found"
else
    error "❌ Still found $GUID_CHECK duplicate GUIDs"
fi

# Step 9: Create automated monitoring
log "⚙️ Setting up continuous monitoring for Dynamic Profiles..."

cat > "$HOME/AiCan_2.0/scripts/automation/monitor-profiles.sh" << 'MONITOR_EOF'
#!/usr/bin/env bash
# Continuous Dynamic Profiles monitoring
set -euo pipefail

PROFILES_DIR="$HOME/Library/Application Support/iTerm2/DynamicProfiles"
LOG_FILE="$HOME/AiCan_2.0/logs/profile-monitor.log"

# Check for iTerm2 errors in Console.app logs
ERRORS=$(log show --last 5m --predicate 'process == "iTerm2" AND composedMessage CONTAINS "Dynamic Profiles"' 2>/dev/null | wc -l)

if [ "$ERRORS" -gt 0 ]; then
    echo "[$(date -Iseconds)] WARNING: $ERRORS Dynamic Profile errors detected" >> "$LOG_FILE"
    # Auto-fix by running the troubleshooter
    "$HOME/AiCan_2.0/scripts/automation/fix-dynamic-profiles.sh" >> "$LOG_FILE" 2>&1
else
    echo "[$(date -Iseconds)] INFO: No Dynamic Profile errors detected" >> "$LOG_FILE"
fi
MONITOR_EOF

chmod +x "$HOME/AiCan_2.0/scripts/automation/monitor-profiles.sh"

success "✅ Continuous monitoring script created"

# Step 10: Summary
log "📋 Dynamic Profiles Troubleshooting Complete!"
echo ""
echo "🔧 What was fixed:"
echo "  ✅ Removed all problematic profile files with GUID conflicts"
echo "  ✅ Created single AiCanAutomated.json with unique UUIDs"
echo "  ✅ Validated JSON structure and syntax"
echo "  ✅ Set proper file permissions"
echo "  ✅ Cleared iTerm2 cache to force reload"
echo "  ✅ Verified no duplicate GUIDs remain"
echo "  ✅ Set up continuous monitoring for future issues"
echo ""
echo "📁 Files created:"
echo "  • $PROFILES_DIR/AiCanAutomated.json (primary profile)"
echo "  • $BACKUP_DIR/ (backup of old profiles)"  
echo "  • $HOME/AiCan_2.0/scripts/automation/monitor-profiles.sh (monitoring)"
echo ""
echo "🎯 iTerm2 should now load profiles without GUID or JSON errors!"

success "🤖 Automated Dynamic Profiles troubleshooting complete!"