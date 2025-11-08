#!/bin/bash
# Quick Google Drive Setup Script
# Automates rclone Google Drive configuration

set -e

echo "╔══════════════════════════════════════════════════════════╗"
echo "║     ☁️  GOOGLE DRIVE SETUP (rclone)                       ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo ""

# Check if rclone is installed
if ! command -v rclone &> /dev/null; then
    echo "❌ rclone not found. Installing..."
    brew install rclone
fi

echo "✅ rclone installed"
echo ""

# Check if already configured
if rclone listremotes 2>/dev/null | grep -q gdrive; then
    echo "✅ Google Drive already configured!"
    echo ""
    echo "Remote name: gdrive"
    echo ""
    echo "Test connection:"
    rclone lsd gdrive:
    exit 0
fi

echo "📋 Setting up Google Drive remote..."
echo ""
echo "This will open a browser for OAuth authentication."
echo "Follow these steps:"
echo ""
echo "1. A browser window will open"
echo "2. Sign in with your Google account"
echo "3. Grant permissions to rclone"
echo "4. Copy the authorization code back here"
echo ""
read -p "Press Enter to continue..." -r
echo ""

# Configure rclone (interactive)
# Note: This requires user interaction for OAuth
rclone config create gdrive drive \
    client_id "" \
    client_secret "" \
    scope drive \
    root_folder_id "" \
    service_account_file "" \
    --config="$HOME/.config/rclone/rclone.conf" || {
    
    echo ""
    echo "⚠️  Auto-config failed. Running interactive config..."
    echo ""
    rclone config
}

# Verify configuration
if rclone listremotes 2>/dev/null | grep -q gdrive; then
    echo ""
    echo "✅ Google Drive configured successfully!"
    echo ""
    echo "Testing connection..."
    rclone lsd gdrive: || echo "⚠️  Connection test failed, but config saved"
    echo ""
    echo "✅ Setup complete!"
    echo ""
    echo "You can now use:"
    echo "  ./scripts/cleanup_and_archive.sh"
else
    echo ""
    echo "❌ Configuration incomplete. Please run manually:"
    echo "   rclone config"
    echo ""
    echo "Then select 'gdrive' as the remote name."
fi

