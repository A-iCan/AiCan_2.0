#!/bin/bash
# YOUTUBE API SETUP GUIDE
# Interactive script to help set up YouTube Data API

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🔧 YOUTUBE API SETUP"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Check Python dependencies
echo "📦 Checking Python dependencies..."
python3 -c "import google.auth" 2>/dev/null && echo "✅ google-auth installed" || {
  echo "❌ google-auth not installed"
  echo "   Run: pip install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client Pillow"
  exit 1
}

python3 -c "import googleapiclient" 2>/dev/null && echo "✅ google-api-python-client installed" || {
  echo "❌ google-api-python-client not installed"
  echo "   Run: pip install google-api-python-client"
  exit 1
}

python3 -c "from PIL import Image" 2>/dev/null && echo "✅ Pillow installed" || {
  echo "❌ Pillow not installed"
  echo "   Run: pip install Pillow"
  exit 1
}

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🔑 OAuth2 Credentials Setup"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

if [ -f "client_secrets.json" ]; then
  echo "✅ client_secrets.json found"
else
  echo "❌ client_secrets.json NOT found"
  echo ""
  echo "📋 SETUP INSTRUCTIONS:"
  echo ""
  echo "1. Go to: https://console.cloud.google.com"
  echo "2. Create new project (or select existing)"
  echo "3. Enable APIs & Services → YouTube Data API v3"
  echo "4. Credentials → Create Credentials → OAuth 2.0 Client ID"
  echo "5. Application type: Desktop app"
  echo "6. Download JSON"
  echo "7. Rename to: client_secrets.json"
  echo "8. Place in: $(pwd)"
  echo ""
  echo "Opening Google Cloud Console..."
  open "https://console.cloud.google.com/apis/credentials"
  echo ""
  read -p "Press ENTER when you have client_secrets.json ready..."
fi

# Test authentication
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🧪 Testing Authentication"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

if [ -f "client_secrets.json" ]; then
  echo "Running test authentication..."
  echo "(Browser will open for OAuth consent)"
  echo ""
  
  python3 -c "
from upload_to_youtube import get_authenticated_service
try:
    youtube = get_authenticated_service()
    print('✅ Authentication successful!')
    print('✅ YouTube API ready')
except Exception as e:
    print(f'❌ Authentication failed: {e}')
    exit(1)
"
  
  if [ $? -eq 0 ]; then
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "✅ SETUP COMPLETE"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    echo "You can now use:"
    echo "  python3 upload-to-youtube.py output.mp4 manifest.json"
    echo "  python3 analytics-tracker.py"
    echo ""
  fi
else
  echo "⚠️  Setup incomplete - get client_secrets.json first"
fi

