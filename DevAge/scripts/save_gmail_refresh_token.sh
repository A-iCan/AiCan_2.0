#!/bin/bash
# Simple script to save Gmail refresh token

SECRETS_DIR="/Users/nguythe/AiCan_2.0/DevAge/secrets"
TOKEN_FILE="$SECRETS_DIR/gmail_refresh_token.txt"

mkdir -p "$SECRETS_DIR"

echo "Enter your Gmail refresh token (paste the entire 'refresh_token' value):"
echo "(It will start with '1//' or similar)"
echo ""
read -sp "Refresh token: " REFRESH_TOKEN

echo ""
echo ""

if [ -z "$REFRESH_TOKEN" ]; then
    echo "❌ No token provided"
    exit 1
fi

echo "$REFRESH_TOKEN" > "$TOKEN_FILE"
chmod 600 "$TOKEN_FILE"

echo "✅ Refresh token saved to: $TOKEN_FILE"
echo "✅ File permissions: 600 (user read/write only)"
echo ""
echo "Ready to send emails with XOAUTH2!"
