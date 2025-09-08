#!/usr/bin/env bash
# bin/resume-fly.sh - Resume AiCan Fly App terminal context
set -euo pipefail

echo "🛩️ Resuming AiCan Fly App Session..."

# Step 1: Navigate to project directory
cd "$(dirname "$0")/.."
echo "📁 Working directory: $(pwd)"

# Step 2: Navigate to Fly app
if [[ -d "apps/aican-fly" ]]; then
  cd apps/aican-fly
  echo "✈️ Fly app directory: $(pwd)"
elif [[ -d "apps/aicanfly" ]]; then
  cd apps/aicanfly
  echo "✈️ Fly app directory: $(pwd)"
else
  echo "⚠️ Fly app directory not found, staying in root"
fi

# Step 3: Source environment variables
if [[ -f ".env.fly" ]]; then
  source .env.fly
  echo "✅ Loaded .env.fly"
elif [[ -f ".env.local" ]]; then
  source .env.local
  echo "✅ Loaded .env.local"
elif [[ -f "../.env.fly" ]]; then
  source ../.env.fly
  echo "✅ Loaded ../.env.fly"
fi

if [[ -f "$HOME/.zshrc" ]]; then
  source "$HOME/.zshrc" 2>/dev/null || true
elif [[ -f "$HOME/.bashrc" ]]; then
  source "$HOME/.bashrc" 2>/dev/null || true
fi

# Step 4: Set GPS session for Fly app
export AICAN_SESSION_ID="AICAN_FLY_$(date +%s)"
export GPS_CONTEXT="AICAN_FLY"
export FLY_PORT="${FLY_PORT:-3007}"
export NODE_ENV="${NODE_ENV:-development}"

echo "🛰 GPS Session: $AICAN_SESSION_ID"
echo "🌍 GPS Context: $GPS_CONTEXT"

# Step 5: Log session resume
mkdir -p ~/.aican_sessions
echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) FLY_RESUME $AICAN_SESSION_ID CONTEXT=$GPS_CONTEXT" \
  >> ~/.aican_sessions/enhanced.log

# Step 6: Check Fly app health
echo "🔍 Checking Fly app health..."

fly_services=("localhost:${FLY_PORT}")
for service in "${fly_services[@]}"; do
  if curl -s "http://$service/health" >/dev/null 2>&1; then
    echo "   ✅ Fly app ($service) - responding"
  else
    echo "   ❌ Fly app ($service) - not responding"
  fi
done

# Check for package.json and dependencies
if [[ -f "package.json" ]]; then
  echo "   ✅ package.json found"
  if [[ -d "node_modules" ]]; then
    echo "   ✅ node_modules installed"
  else
    echo "   ⚠️ node_modules missing - run: npm install"
  fi
else
  echo "   ❌ package.json not found"
fi

# Step 7: PM2 process check for Fly
if command -v pm2 >/dev/null 2>&1; then
  echo "🔄 Checking PM2 Fly processes..."
  pm2 jlist 2>/dev/null | grep -i "fly\|aican-fly" || echo "   ⚠️ No Fly PM2 processes running"
fi

echo ""
echo "✅ Fly App Resume complete! Current context:"
echo "   📂 Directory: $(pwd)"
echo "   🌍 Environment: $NODE_ENV"
echo "   🆔 Session: $AICAN_SESSION_ID"
echo "   🛰 GPS Context: $GPS_CONTEXT"
echo "   🛩️ Fly Port: $FLY_PORT"

echo ""
echo "💡 Fly App Quick commands:"
echo "   npm run dev               # Start Fly development server"
echo "   npm run build            # Build Fly app for production"
echo "   npm test                 # Run Fly app tests"
echo "   FLY_PORT=3007 npm run dev # Start on specific port"
echo "   ./bin/flyops help        # Fly operations CLI"
echo "   pm2 logs fly             # View Fly PM2 logs"
