#!/usr/bin/env bash
###############################################################################
# Deploy AiCan Monitoring Stack to Render.com
# CU1 Phase 2 Task: R4.1 - Render Deployment
# 
# Prerequisites:
#   - Render.com account
#   - GitHub repo connected to Render
#   - render-monitoring.yaml in repo
#
# Usage: bash tools/deploy_monitoring_to_render.sh
###############################################################################

set -euo pipefail

echo "═══════════════════════════════════════════════════════════════════"
echo "  🚀 AiCan Monitoring Stack - Render Deployment"
echo "═══════════════════════════════════════════════════════════════════"
echo ""

# Configuration
REPO_URL="https://github.com/teano-uTTu-9788/AiCan_2.0"
RENDER_YAML="tools/render-monitoring.yaml"

echo "Repository: $REPO_URL"
echo "Config: $RENDER_YAML"
echo ""

# Verify files exist
echo "Checking prerequisites..."
echo "───────────────────────────────────────────────────────────────────"
echo ""

if [ ! -f "$RENDER_YAML" ]; then
  echo "❌ Missing: $RENDER_YAML"
  exit 1
fi
echo "✅ render-monitoring.yaml found"

if [ ! -f "tools/requirements-monitoring.txt" ]; then
  echo "❌ Missing: tools/requirements-monitoring.txt"
  exit 1
fi
echo "✅ requirements-monitoring.txt found"

if [ ! -f "tools/unified_monitoring_dashboard.py" ]; then
  echo "❌ Missing: tools/unified_monitoring_dashboard.py"
  exit 1
fi
echo "✅ unified_monitoring_dashboard.py found"

if [ ! -f "tools/agent_metrics_exporter.py" ]; then
  echo "❌ Missing: tools/agent_metrics_exporter.py"
  exit 1
fi
echo "✅ agent_metrics_exporter.py found"

echo ""
echo "═══════════════════════════════════════════════════════════════════"
echo "  📋 DEPLOYMENT INSTRUCTIONS"
echo "═══════════════════════════════════════════════════════════════════"
echo ""
echo "Render supports Blueprint deployment from YAML."
echo ""
echo "OPTION A: Blueprint Deployment (Recommended - 5 min)"
echo "───────────────────────────────────────────────────────────────────"
echo ""
echo "1. Go to: https://dashboard.render.com/"
echo "2. Click: \"New +\" → \"Blueprint\""
echo "3. Connect GitHub repo: $REPO_URL"
echo "4. Select branch: main"
echo "5. Render auto-detects: $RENDER_YAML"
echo "6. Review services:"
echo "   - aican-monitoring-dashboard (Streamlit, port 8501)"
echo "   - aican-metrics-exporter (Python HTTP server, port 9104)"
echo "7. Click: \"Apply\""
echo "8. Services will deploy automatically"
echo ""
echo "Note: Prometheus typically requires Docker/persistent storage."
echo "      For now, dashboard connects to external Prometheus URL."
echo ""
echo "OPTION B: Manual Service Creation (Alternative - 15 min)"
echo "───────────────────────────────────────────────────────────────────"
echo ""
echo "1. Go to: https://dashboard.render.com/"
echo "2. Create Service #1: Monitoring Dashboard"
echo "   - Type: Web Service"
echo "   - Repo: $REPO_URL"
echo "   - Runtime: Python"
echo "   - Build: pip install -r tools/requirements-monitoring.txt"
echo "   - Start: streamlit run tools/unified_monitoring_dashboard.py --server.port=\$PORT --server.address=0.0.0.0"
echo "   - Plan: Free"
echo ""
echo "3. Create Service #2: Metrics Exporter"
echo "   - Type: Web Service"
echo "   - Repo: $REPO_URL"
echo "   - Runtime: Python"
echo "   - Build: pip install prometheus-client"
echo "   - Start: python tools/agent_metrics_exporter.py"
echo "   - Plan: Free"
echo ""
echo "4. Add Environment Variables:"
echo "   Dashboard:"
echo "     - PROMETHEUS_URL=http://localhost:9090"
echo "     - METRICS_EXPORTER_URL=http://localhost:9104"
echo "     - STREAMLIT_SERVER_HEADLESS=true"
echo ""
echo "   Exporter:"
echo "     - EXPORTER_PORT=9104"
echo "     - METRICS_UPDATE_INTERVAL=15"
echo ""
echo "═══════════════════════════════════════════════════════════════════"
echo "  ✅ DEPLOYMENT READY"
echo "═══════════════════════════════════════════════════════════════════"
echo ""
echo "Services defined in render-monitoring.yaml:"
cat "$RENDER_YAML"
echo ""
echo "Next steps:"
echo "1. Deploy via Blueprint (Option A) or Manual (Option B)"
echo "2. Get service URLs from Render dashboard"
echo "3. Update PROMETHEUS_URL if using external Prometheus"
echo "4. Test endpoints:"
echo "   - Dashboard: https://aican-monitoring-dashboard.onrender.com"
echo "   - Exporter: https://aican-metrics-exporter.onrender.com/metrics"
echo ""
echo "After deployment, post URL to Issue #216 for team coordination."
echo ""

