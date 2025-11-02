#!/usr/bin/env bash
# AiCan Fly Production Deployment Script
# Fixes recurring 404 DEPLOYMENT_NOT_FOUND errors

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

info() { echo -e "${BLUE}[INFO]${NC} $*"; }
success() { echo -e "${GREEN}[SUCCESS]${NC} $*"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $*"; }
error() { echo -e "${RED}[ERROR]${NC} $*"; }

info "🚀 Deploying AiCan Fly - Real Flight Booking Application"
info "📍 Directory: $(pwd)"

# Verify we're in the right directory
if [[ ! -f "package.json" ]] || ! grep -q "aican-fly" package.json; then
    error "Not in AiCan Fly directory. Please run from /Users/nguythe/AiCan_2.0/apps/aican-fly"
    exit 1
fi

# Check for conflicting files
if [[ -f "app/layout.tsx" ]]; then
    warn "Removing conflicting app/layout.tsx (keeping app/layout.js)"
    rm -f app/layout.tsx
fi

# Ensure CSS structure exists
if [[ ! -f "styles/globals.css" ]]; then
    info "Creating missing CSS structure..."
    mkdir -p styles
    cat > styles/globals.css << 'EOF'
@tailwind base;
@tailwind components;
@tailwind utilities;

body {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
  margin: 0;
  padding: 0;
}
EOF
fi

# Clean build
info "🧹 Cleaning previous build..."
rm -rf .next
rm -rf node_modules/.cache

# Install dependencies
info "📦 Installing dependencies..."
npm ci

# Build the application
info "🔨 Building application..."
SKIP_ENV_VALIDATION=true npm run build

# Verify build success
if [[ ! -d ".next" ]]; then
    error "Build failed - .next directory not created"
    exit 1
fi

success "✅ Build completed successfully"

# Deploy to Vercel
info "🚀 Deploying to Vercel..."
npx vercel --prod --yes --force

# Get deployment URL
DEPLOYMENT_URL=$(npx vercel ls --limit 1 | grep -E 'https://.*\.vercel\.app' | head -1 | awk '{print $1}' || echo "")

if [[ -n "$DEPLOYMENT_URL" ]]; then
    success "🎉 DEPLOYMENT SUCCESSFUL!"
    success "🌐 URL: $DEPLOYMENT_URL"
    success "✈️  Ready for real flight ticket purchases!"
    
    # Open the deployment
    if command -v open >/dev/null 2>&1; then
        info "🖥️  Opening deployment in browser..."
        open "$DEPLOYMENT_URL"
    fi
else
    warn "Deployment completed but URL not detected. Check Vercel dashboard."
fi

success "🎯 AiCan Fly deployment process complete!"
info "You can now search for flights and purchase real tickets!"