#!/usr/bin/env bash
# Quick setup script for Google Drive API

set -euo pipefail

echo "🔧 GOOGLE DRIVE API SETUP"
echo "========================="
echo ""

# Check prerequisites
echo "📋 Checking prerequisites..."
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 not found. Please install Python 3."
    exit 1
fi
echo "✅ Python 3 found: $(python3 --version)"

if ! command -v pip &> /dev/null && ! command -v pip3 &> /dev/null; then
    echo "❌ pip not found. Please install pip."
    exit 1
fi
echo "✅ pip found"

echo ""
echo "📦 Installing Google API Python client..."
pip3 install --upgrade google-api-python-client google-auth-httplib2 google-auth-oauthlib

echo ""
echo "✅ Installation complete!"
echo ""
echo "📖 NEXT STEPS:"
echo ""
echo "1. Follow the guide: GOOGLE_DRIVE_API_SETUP_GUIDE.md"
echo ""
echo "2. Choose your authentication method:"
echo "   - OAuth (Desktop): For development/testing"
echo "   - Service Account: For automation"
echo ""
echo "3. Download credentials from Google Cloud Console"
echo "   - OAuth: Save as credentials.json"
echo "   - Service Account: Save as service-account.json"
echo ""
echo "4. Test connection:"
echo "   - OAuth: python3 scripts/test_drive_connection.py"
echo "   - Service Account: python3 scripts/test_drive_service_account.py"
echo ""
echo "🔒 SECURITY: credentials.json and service-account.json are in .gitignore"
echo ""
echo "✅ Setup script complete!"
