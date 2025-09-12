#!/bin/bash
# Cursor Terminal Startup Script
# Integrates with Enterprise Coordination Hub

echo "🚀 AiCan Enterprise Development Environment"
echo "Cursor IDE + Enterprise Coordination Hub"
echo ""

# Check enterprise systems
if [[ -f "bin/enterprise-coordination-hub" ]]; then
    echo "📊 Enterprise systems status:"
    bin/enterprise-coordination-hub health 2>/dev/null | grep -E "(✅|⚠️|❌)" || echo "  Checking systems..."
    echo ""
fi

# Set up development environment
export CURSOR_PROJECT_ROOT="/Users/nguythe/AiCan_2.0"
export NODE_ENV="development"
export ENTERPRISE_MODE="true"

# Helper aliases
alias ehub="bin/enterprise-coordination-hub"
alias sre="bin/sre-monitor"
alias devapp="bin/devapp"
alias s2="bin/s2-term"

echo "🎯 Available commands:"
echo "  ehub      - Enterprise coordination hub"
echo "  sre       - Google SRE monitoring"
echo "  devapp    - Development application control"
echo "  s2        - S2 terminal guard"
echo ""
echo "Ready for enterprise development! 🏗️"
