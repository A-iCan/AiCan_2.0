#!/bin/bash
# CU2 Monetization Setup - Ready to Execute
# Revenue Optimizer: LAUNCH_EXTENSION

set -e

echo "💰 CU2 Monetization Setup"
echo "========================"
echo ""

# Check extension ZIP
ZIP_FILE="/Users/nguythe/DevAge/aican-auto-extract-v1.0-GUMROAD.zip"
if [ -f "$ZIP_FILE" ]; then
    echo "✅ Extension ready: $ZIP_FILE"
    echo "   Size: $(ls -lh "$ZIP_FILE" | awk '{print $5}')"
else
    echo "❌ Extension not found: $ZIP_FILE"
    exit 1
fi

echo ""
echo "🎯 REVENUE STATUS"
echo "=================="
echo "Current: \$0/\$400 (0%)"
echo "Target: 14 sales × \$29 = \$406"
echo ""

echo "📋 OPTIONS"
echo "==========="
echo ""
echo "1. Open Gumroad upload page"
echo "2. Show all monetization scripts"
echo "3. Test YouTube pipeline"
echo "4. Check deployment status"
echo ""
read -p "Select option (1-4): " choice

case $choice in
    1)
        echo ""
        echo "Opening Gumroad upload page..."
        open "https://gumroad.com/products/new"
        echo ""
        echo "📦 Upload details:"
        echo "  File: $ZIP_FILE"
        echo "  Price: \$29"
        echo "  Name: AiCan Auto-Extract v1.0"
        ;;
    2)
        echo ""
        echo "Available scripts:"
        ls -lh *.sh 2>/dev/null | grep -E "(execute|gumroad|submit|verify)" || echo "No scripts found"
        ;;
    3)
        echo ""
        echo "Testing YouTube pipeline..."
        ./submit-youtube-content.sh 2>&1 | head -20
        ;;
    4)
        echo ""
        echo "Checking deployment status..."
        echo ""
        echo "Render Service:"
        curl -s https://aican-render-b2kgttvo6q-uc.a.run.app/health | head -5
        echo ""
        echo "DevAge API:"
        curl -s https://devage-api.vercel.app/health | head -5
        ;;
    *)
        echo "Invalid option"
        exit 1
        ;;
esac

echo ""
echo "✅ Setup complete"

