#!/bin/bash
# Submit Content to YouTube via Render-Service
# Fastest path to YouTube monetization!

set -e

RENDER_SERVICE_URL="https://aican-render-b2kgttvo6q-uc.a.run.app"

echo "🎬 YouTube Content Generation Pipeline"
echo "======================================"
echo ""
echo "Service: $RENDER_SERVICE_URL"
echo ""

# Test health check
echo "🏥 Testing render-service health..."
HEALTH=$(curl -s "$RENDER_SERVICE_URL/health")
echo "$HEALTH"
echo ""

# Example manifest for testing
cat > /tmp/test-manifest.json << 'EOF'
{
  "manifest": {
    "version": "1.0",
    "title": "Test AI Story",
    "image": [
      "https://picsum.photos/1920/1080?random=1",
      "https://picsum.photos/1920/1080?random=2",
      "https://picsum.photos/1920/1080?random=3"
    ],
    "audio": [
      "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3",
      "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-2.mp3",
      "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-3.mp3"
    ],
    "transcript": ["Slide 1 text", "Slide 2 text", "Slide 3 text"]
  },
  "bandit": {
    "selectedTitle": "Amazing AI Story",
    "selectedDescription": "Created with AiCan pipeline",
    "tags": ["AI", "Story", "Gemini"]
  }
}
EOF

echo "📝 Submission example created:"
echo "   File: /tmp/test-manifest.json"
echo ""
echo "🚀 To submit content to YouTube:"
echo ""
echo "curl -X POST $RENDER_SERVICE_URL/render \\"
echo "  -H 'Content-Type: application/json' \\"
echo "  -d @/tmp/test-manifest.json"
echo ""
echo "⚠️  Note: YouTube upload requires YouTube OAuth credentials in Cloud Run secrets"
echo ""

