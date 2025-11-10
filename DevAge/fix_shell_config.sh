#!/bin/bash
# Fix shell configuration - disable problematic Cursor hooks temporarily
# This script creates a backup and fixes the shell config

BACKUP_DIR="$HOME/.zshrc_backups"
mkdir -p "$BACKUP_DIR"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

echo "Backing up current .zshrc..."
cp ~/.zshrc "$BACKUP_DIR/.zshrc.backup.$TIMESTAMP"

echo "Checking for problematic Cursor hooks..."

# Check if .zshrc.c3 exists and has the problematic code
if [ -f ~/.zshrc.c3 ]; then
    echo "Found ~/.zshrc.c3 - backing up..."
    cp ~/.zshrc.c3 "$BACKUP_DIR/.zshrc.c3.backup.$TIMESTAMP"
    
    # Comment out the source line temporarily
    if grep -q "source ~/.zshrc.c3" ~/.zshrc; then
        echo "Temporarily disabling ~/.zshrc.c3..."
        sed -i.bak "s|^source ~/.zshrc.c3|# TEMP DISABLED: source ~/.zshrc.c3|" ~/.zshrc
        echo "✅ Disabled ~/.zshrc.c3"
    fi
fi

echo ""
echo "✅ Shell config fixed!"
echo "Backups saved to: $BACKUP_DIR"
echo ""
echo "To restore:"
echo "  cp $BACKUP_DIR/.zshrc.backup.$TIMESTAMP ~/.zshrc"
echo "  cp $BACKUP_DIR/.zshrc.c3.backup.$TIMESTAMP ~/.zshrc.c3"

