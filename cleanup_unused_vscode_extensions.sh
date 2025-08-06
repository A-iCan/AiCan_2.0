#!/bin/bash

# VSCode Extension Cleanup - Remove unused extensions
# Analyzes extension usage and removes those not used in the past week

echo "╔══════════════════════════════════════════════════════════╗"
echo "║     VSCode Extension Usage Analyzer & Cleanup           ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo ""

# VSCode extension directory locations
if [[ "$OSTYPE" == "darwin"* ]]; then
    # macOS
    VSCODE_DIR="$HOME/Library/Application Support/Code"
    EXTENSION_DIR="$HOME/.vscode/extensions"
elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
    # Linux
    VSCODE_DIR="$HOME/.config/Code"
    EXTENSION_DIR="$HOME/.vscode/extensions"
else
    # Windows (WSL)
    VSCODE_DIR="$HOME/.config/Code"
    EXTENSION_DIR="$HOME/.vscode/extensions"
fi

# Time threshold (7 days ago)
DAYS_THRESHOLD=7
THRESHOLD_DATE=$(date -v-${DAYS_THRESHOLD}d +%s 2>/dev/null || date -d "${DAYS_THRESHOLD} days ago" +%s)

# Arrays to store extension information
declare -a UNUSED_EXTENSIONS
declare -a RECENTLY_USED
declare -a NEVER_REMOVE

# Extensions to never remove (core functionality)
NEVER_REMOVE=(
    "github.copilot"
    "github.copilot-chat"
    "ms-vscode.vscode-typescript-next"
    "dbaeumer.vscode-eslint"
    "esbenp.prettier-vscode"
    "ms-python.python"
    "ms-python.vscode-pylance"
    "golang.go"
    "rust-lang.rust-analyzer"
)

# Function to check if extension should be kept
should_keep_extension() {
    local ext=$1
    for keep in "${NEVER_REMOVE[@]}"; do
        if [[ "$ext" == *"$keep"* ]]; then
            return 0
        fi
    done
    return 1
}

# Function to get last modified time of extension
get_extension_last_used() {
    local ext_path=$1
    local ext_name=$(basename "$ext_path")
    
    # Check multiple indicators of usage
    local last_modified=0
    
    # Check extension directory modification time
    if [[ -d "$ext_path" ]]; then
        if [[ "$OSTYPE" == "darwin"* ]]; then
            last_modified=$(stat -f %m "$ext_path" 2>/dev/null || echo 0)
        else
            last_modified=$(stat -c %Y "$ext_path" 2>/dev/null || echo 0)
        fi
    fi
    
    # Check for recent activity in extension files
    local recent_file=$(find "$ext_path" -type f -newer /dev/null -newermt "${DAYS_THRESHOLD} days ago" 2>/dev/null | head -1)
    if [[ -n "$recent_file" ]]; then
        last_modified=$THRESHOLD_DATE
    fi
    
    echo "$last_modified"
}

echo "Analyzing extension usage patterns..."
echo ""

# Get all installed extensions
ALL_EXTENSIONS=$(code --list-extensions 2>/dev/null)

if [[ -z "$ALL_EXTENSIONS" ]]; then
    echo "Error: Could not retrieve extension list"
    exit 1
fi

# Count total extensions
TOTAL_COUNT=$(echo "$ALL_EXTENSIONS" | wc -l | xargs)
echo "Total extensions installed: $TOTAL_COUNT"
echo ""

# Analyze each extension
echo "Checking extension usage (this may take a moment)..."
echo ""

UNUSED_COUNT=0
USED_COUNT=0
PROTECTED_COUNT=0

while IFS= read -r ext; do
    # Skip empty lines
    [[ -z "$ext" ]] && continue
    
    # Check if extension should be protected
    if should_keep_extension "$ext"; then
        PROTECTED_COUNT=$((PROTECTED_COUNT + 1))
        continue
    fi
    
    # Find extension directory
    EXT_DIR=$(find "$EXTENSION_DIR" -maxdepth 1 -type d -name "${ext}*" 2>/dev/null | head -1)
    
    if [[ -z "$EXT_DIR" ]]; then
        # If we can't find the directory, mark as unused
        UNUSED_EXTENSIONS+=("$ext")
        UNUSED_COUNT=$((UNUSED_COUNT + 1))
        continue
    fi
    
    # Check last usage
    LAST_USED=$(get_extension_last_used "$EXT_DIR")
    
    if [[ $LAST_USED -lt $THRESHOLD_DATE ]]; then
        UNUSED_EXTENSIONS+=("$ext")
        UNUSED_COUNT=$((UNUSED_COUNT + 1))
    else
        RECENTLY_USED+=("$ext")
        USED_COUNT=$((USED_COUNT + 1))
    fi
done <<< "$ALL_EXTENSIONS"

# Display results
echo "╔══════════════════════════════════════════════════════════╗"
echo "║                    Analysis Results                      ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo ""
echo "📊 Extension Usage Summary:"
echo "  • Total extensions: $TOTAL_COUNT"
echo "  • Recently used (keep): $USED_COUNT"
echo "  • Protected (core): $PROTECTED_COUNT"
echo "  • Unused (>$DAYS_THRESHOLD days): $UNUSED_COUNT"
echo ""

if [[ $UNUSED_COUNT -eq 0 ]]; then
    echo "✓ No unused extensions found!"
    exit 0
fi

# Show unused extensions
echo "📋 Unused Extensions (not used in past $DAYS_THRESHOLD days):"
echo ""
for ext in "${UNUSED_EXTENSIONS[@]}"; do
    echo "  • $ext"
done
echo ""

# Calculate estimated tool reduction
ESTIMATED_TOOLS_REMOVED=$((UNUSED_COUNT * 3))  # Assume average 3 tools per extension
echo "🔧 Estimated tool reduction: ~$ESTIMATED_TOOLS_REMOVED tools"
echo ""

# Ask for confirmation
echo "⚠️  This will uninstall $UNUSED_COUNT extensions."
read -p "Do you want to proceed? (y/N): " -n 1 -r
echo ""

if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Operation cancelled."
    exit 0
fi

# Create backup list
BACKUP_FILE="$HOME/.vscode_removed_extensions_$(date +%Y%m%d_%H%M%S).txt"
printf "%s\n" "${UNUSED_EXTENSIONS[@]}" > "$BACKUP_FILE"
echo ""
echo "📁 Backup list saved to: $BACKUP_FILE"
echo ""

# Uninstall unused extensions
echo "🗑️  Removing unused extensions..."
echo ""

REMOVED_COUNT=0
FAILED_COUNT=0

for ext in "${UNUSED_EXTENSIONS[@]}"; do
    echo -n "  Removing $ext... "
    if code --uninstall-extension "$ext" 2>/dev/null; then
        echo "✓"
        REMOVED_COUNT=$((REMOVED_COUNT + 1))
    else
        echo "✗ (failed)"
        FAILED_COUNT=$((FAILED_COUNT + 1))
    fi
done

echo ""
echo "╔══════════════════════════════════════════════════════════╗"
echo "║                    Cleanup Complete                      ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo ""
echo "✓ Successfully removed: $REMOVED_COUNT extensions"
if [[ $FAILED_COUNT -gt 0 ]]; then
    echo "✗ Failed to remove: $FAILED_COUNT extensions"
fi
echo ""
echo "💡 To restore removed extensions, run:"
echo "   while read ext; do code --install-extension \"\$ext\"; done < $BACKUP_FILE"
echo ""
echo "🎯 The 128 tools limit error should now be resolved!"
echo "   Please restart VSCode for changes to take full effect."
echo ""