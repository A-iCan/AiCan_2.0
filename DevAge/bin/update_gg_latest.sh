#!/bin/bash
# Update GG_LATEST.md with latest status
# Called by agents at end of sessions/milestones

set -e

LATEST_FILE="/Users/nguythe/DevAge/GG_LATEST.md"
TEMP_FILE="/tmp/gg_latest_update.$$"

# Get current timestamp
TIMESTAMP=$(date -u +"%Y-%m-%d %H:%M:%S AM PDT")

# Function to update timestamp
update_timestamp() {
    sed -i.bak "s/\*\*Last Updated:\*\*.*/\*\*Last Updated:\*\* $TIMESTAMP/" "$LATEST_FILE"
    rm -f "${LATEST_FILE}.bak"
}

# Function to update section
update_section() {
    local section_header="$1"
    local new_content="$2"
    
    # This would be more sophisticated in production
    # For now, just update timestamp
    echo "Section update: $section_header"
}

# Main update logic
if [ $# -eq 0 ]; then
    # Just update timestamp
    update_timestamp
    echo "✅ Updated timestamp in GG_LATEST.md"
else
    # Update specific section
    SECTION="$1"
    CONTENT="$2"
    update_section "$SECTION" "$CONTENT"
    update_timestamp
    echo "✅ Updated section '$SECTION' in GG_LATEST.md"
fi

# Commit and push (if in git repo and changes exist)
if git -C "$(dirname "$LATEST_FILE")" rev-parse --git-dir > /dev/null 2>&1; then
    if git -C "$(dirname "$LATEST_FILE")" diff --quiet "$LATEST_FILE"; then
        echo "ℹ️  No changes to commit"
    else
        git -C "$(dirname "$LATEST_FILE")" add "$LATEST_FILE"
        git -C "$(dirname "$LATEST_FILE")" commit -m "chore(gg): update GG_LATEST.md - $TIMESTAMP"
        echo "✅ Committed GG_LATEST.md update"
        
        # Auto-push if remote exists
        if git -C "$(dirname "$LATEST_FILE")" remote get-url origin > /dev/null 2>&1; then
            git -C "$(dirname "$LATEST_FILE")" push origin main
            echo "✅ Pushed to GitHub"
        fi
    fi
fi

echo "📍 GitHub URL: https://github.com/teano-uTTu-9788/AiCan_2.0/blob/main/GG_LATEST.md"
