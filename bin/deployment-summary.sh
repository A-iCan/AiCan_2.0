#!/usr/bin/env bash
# bin/deployment-summary.sh - Show deployment status and links
set -euo pipefail

echo "🚀 AiCan Deployment Summary"
echo "==============================="

echo ""
echo "📍 Current Terminal Context:"
echo "   🆔 Session: ${AICAN_SESSION_ID:-'Not Set'}"
echo "   🛰 GPS Context: ${GPS_CONTEXT:-'Not Set'}"
echo "   📂 Directory: $(pwd)"

echo ""
echo "🛩️ Fly App (Main Application):"
echo "   📂 Path: apps/aican-fly/"
echo "   🌐 Local Dev: http://localhost:${FLY_PORT:-3007}"
echo "   🌐 Staging: https://aican-fly-staging.vercel.app"
echo "   🌐 Production: https://aican-fly.vercel.app"

echo ""
echo "🏗️ DevApp Platform Services:"
echo "   📊 Story Layer: http://localhost:4001"
echo "   🛠 DevApp API: http://localhost:3001"

echo ""
echo "🔧 Available Scripts:"
echo "   ./bin/resume-fly.sh         # Resume Fly app terminal context"
echo "   ./bin/resume.sh             # Resume DevApp platform context"
echo "   ./bin/devapp_health_loop.sh # Start health monitoring"
echo "   ./bin/devapp status         # Check platform status"

echo ""
echo "📊 Health Status:"
./bin/devapp_health_loop.sh status

echo ""
echo "🔄 GitHub Actions Workflows:"
echo "   🛩️ Fly CI/CD: .github/workflows/fly-ci-cd.yml"
echo "   🩺 Health Monitoring: .github/workflows/devapp-health-monitoring.yml"

echo ""
echo "📝 GPS Session Logs:"
tail -n 3 ~/.aican_sessions/enhanced.log 2>/dev/null | sed 's/^/   /' || echo "   No recent log entries"

echo ""
echo "✅ Deployment Summary Complete"
