#!/bin/bash

# Email Credential Setup Helper
# Provides interactive setup for email authentication methods
# Usage: ./scripts/setup_email_credentials.sh [--auto-detect]

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
CRED_FILE="$HOME/.aican_credentials"
BACKUP_FILE="${CRED_FILE}.backup.$(date +%s)"

echo -e "${BLUE}"
echo "=============================================="
echo "Email Credential Setup Helper"
echo "=============================================="
echo -e "${NC}"
echo ""

# Check current credentials
check_current_credentials() {
    echo -e "${YELLOW}Checking current email credentials...${NC}"
    python3 "$(dirname "$0")/email_credential_validator.py"
    echo ""
}

# Save credentials to file
save_credentials() {
    local key=$1
    local value=$2
    local description=$3

    # Create backup if file exists
    if [ -f "$CRED_FILE" ]; then
        cp "$CRED_FILE" "$BACKUP_FILE"
    fi

    # Append or update credential
    if grep -q "^export $key=" "$CRED_FILE" 2>/dev/null; then
        # Update existing
        sed -i '' "s|^export $key=.*|export $key='$value'|" "$CRED_FILE"
    else
        # Add new
        echo "export $key='$value'  # $description" >> "$CRED_FILE"
    fi

    echo -e "${GREEN}✅ Saved: $key${NC}"
}

# Option A: Gmail SMTP
setup_gmail_smtp() {
    echo -e "${YELLOW}"
    echo "=== Method A: Gmail SMTP Setup ==="
    echo -e "${NC}"
    echo ""
    echo "1. Go to: https://myaccount.google.com/apppasswords"
    echo "2. Select app: 'Mail', device: 'Windows Computer' (or yours)"
    echo "3. Google will give you a 16-character password"
    echo "4. Paste it below (it will NOT be echoed)"
    echo ""

    read -sp "Enter Gmail app-specific password: " gmail_password
    echo ""

    if [ -z "$gmail_password" ]; then
        echo -e "${RED}❌ Password is empty. Skipping Gmail SMTP setup.${NC}"
        return 1
    fi

    save_credentials "GMAIL_SMTP_PASSWORD" "$gmail_password" "Gmail app-specific password"

    echo ""
    echo -e "${GREEN}✅ Gmail SMTP configured${NC}"
    echo "Your email will be sent from: founder@mergeproof.io"
    echo ""
    return 0
}

# Option B: SendGrid
setup_sendgrid() {
    echo -e "${YELLOW}"
    echo "=== Method B: SendGrid API Setup ==="
    echo -e "${NC}"
    echo ""
    echo "1. Go to: https://sendgrid.com (sign up if needed)"
    echo "2. Go to: https://app.sendgrid.com/settings/api_keys"
    echo "3. Click 'Create API Key'"
    echo "4. Name it: 'mergeproof-outbound'"
    echo "5. Select 'Mail Send' permission only"
    echo "6. Paste the key below (starts with 'SG.')"
    echo ""

    read -p "Enter SendGrid API key: " sendgrid_key

    if [ -z "$sendgrid_key" ]; then
        echo -e "${RED}❌ API key is empty. Skipping SendGrid setup.${NC}"
        return 1
    fi

    save_credentials "SENDGRID_API_KEY" "$sendgrid_key" "SendGrid API key"

    echo ""
    echo -e "${GREEN}✅ SendGrid configured${NC}"
    echo ""
    return 0
}

# Option C: Google OAuth
setup_google_oauth() {
    echo -e "${YELLOW}"
    echo "=== Method C: Google OAuth Setup ==="
    echo -e "${NC}"
    echo ""
    echo "1. Go to: https://console.cloud.google.com/"
    echo "2. Create project: 'MergeProof Outbound'"
    echo "3. Enable Gmail API"
    echo "4. Create Service Account with Editor role"
    echo "5. Download JSON key to ~/.credentials/mergeproof_oauth.json"
    echo "6. Set environment variable:"
    echo ""

    read -p "Enter path to OAuth JSON file (default: ~/.credentials/mergeproof_oauth.json): " oauth_path
    oauth_path="${oauth_path:-$HOME/.credentials/mergeproof_oauth.json}"

    if [ ! -f "$oauth_path" ]; then
        echo -e "${RED}❌ File not found: $oauth_path${NC}"
        return 1
    fi

    save_credentials "GOOGLE_APPLICATION_CREDENTIALS" "$oauth_path" "Google OAuth credentials"

    echo ""
    echo -e "${GREEN}✅ Google OAuth configured${NC}"
    echo ""
    return 0
}

# Interactive menu
show_menu() {
    echo -e "${BLUE}Which authentication method do you want to set up?${NC}"
    echo ""
    echo "1) Gmail SMTP (easiest, 3 min)"
    echo "2) SendGrid API (professional, 5 min)"
    echo "3) Google OAuth (most secure, 10 min)"
    echo "4) Check current status only"
    echo "5) Exit"
    echo ""
    read -p "Enter choice (1-5): " choice

    case $choice in
        1) setup_gmail_smtp ;;
        2) setup_sendgrid ;;
        3) setup_google_oauth ;;
        4) return 0 ;;
        5) echo "Exiting..."; exit 0 ;;
        *) echo -e "${RED}Invalid choice${NC}"; return 1 ;;
    esac
}

# Load credentials into current shell
load_credentials() {
    if [ -f "$CRED_FILE" ]; then
        echo -e "${GREEN}Loading credentials from $CRED_FILE${NC}"
        source "$CRED_FILE"
    fi
}

# Main flow
main() {
    # Create credentials directory
    mkdir -p "$HOME/.credentials"

    # Check current status
    check_current_credentials

    # Show interactive menu
    while show_menu; do
        true
    done

    # Load credentials
    load_credentials

    # Verify setup
    echo ""
    echo -e "${BLUE}Verifying email credentials...${NC}"
    python3 "$(dirname "$0")/email_credential_validator.py"

    # Save credentials to shell profile
    echo ""
    echo -e "${YELLOW}To persist credentials across sessions, add to your shell profile:${NC}"
    echo ""
    echo "# Add to ~/.bashrc or ~/.zshrc:"
    echo "[ -f $CRED_FILE ] && source $CRED_FILE"
    echo ""

    echo -e "${GREEN}✅ Setup complete!${NC}"
    echo ""
    echo "Next steps:"
    echo "1. source $CRED_FILE (or restart terminal)"
    echo "2. python3 send_mp_2025_11_002_direct.py (send test email)"
    echo ""
}

# Run main
main "$@"
