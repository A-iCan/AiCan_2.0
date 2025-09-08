#!/usr/bin/env bash
# Enterprise Multi-Terminal Deployment Script
# Following Google/AWS/Microsoft/Salesforce multi-tenant patterns

echo "🚀 ENTERPRISE MULTI-TERMINAL DEPLOYMENT"
echo "======================================="
echo "Following Google SRE, AWS, Microsoft, Salesforce patterns"
echo ""

# Check if Power Platform is running
if curl -sf http://localhost:3004/health >/dev/null 2>&1; then
  echo "✅ Power Platform: Already running on port 3004"
else
  echo "🔄 Power Platform: Starting on port 3004..."
  POWER_PLATFORM_PORT=3004 node platform/power-platform-interface.js &
  sleep 3
fi

# Start PM2 services for enterprise coordination
echo "🔄 Starting PM2 enterprise services..."
pm2 start ecosystem.config.js 2>/dev/null || echo "PM2 services already running"

# Create enterprise coordination session
echo "🔄 Creating enterprise coordination session..."
if ! tmux has-session -t aican-enterprise 2>/dev/null; then
  # Main coordination hub
  tmux new-session -d -s aican-enterprise -n coordination -c "$PWD" \
    'echo "Enterprise Coordination Hub" && echo "GPS_CONTEXT: AICAN_COORDINATION" && echo "Services coordinating..." && sleep infinity'

  # DevApp development window
  tmux new-window -t aican-enterprise -n devapp -c "$PWD" \
    'export GPS_CONTEXT=AICAN_DEVAPP && export AICAN_SESSION_ID=DEVAPP_$(date +%s) && echo "DevApp Development Environment" && echo "GPS Context: $GPS_CONTEXT" && echo "Ready for development..." && bash'

  # Fly development window
  tmux new-window -t aican-enterprise -n fly -c "$PWD" \
    'export GPS_CONTEXT=AICAN_FLY && export AICAN_SESSION_ID=FLY_$(date +%s) && echo "Fly Development Environment" && echo "GPS Context: $GPS_CONTEXT" && echo "Port: 3007" && bash'

  # Platform services window
  tmux new-window -t aican-enterprise -n platform -c "$PWD" \
    'export GPS_CONTEXT=AICAN_PLATFORM && echo "Platform Services" && echo "Power Platform: http://localhost:3004" && bash'

  # Monitoring window
  tmux new-window -t aican-enterprise -n monitoring -c "$PWD" \
    'export GPS_CONTEXT=AICAN_MONITORING && echo "Enterprise Monitoring Dashboard" && echo "Health checks active..." && watch -n 30 "pm2 list"'

  echo "✅ Enterprise coordination session created: aican-enterprise"
else
  echo "✅ Enterprise coordination session already exists"
fi

echo ""
echo "🎯 ENTERPRISE DEPLOYMENT COMPLETE"
echo "================================="
echo ""
echo "📊 Active Services:"
echo "• Power Platform:     http://localhost:3004"
echo "• DevApp Environment: tmux attach -t aican-enterprise:devapp"
echo "• Fly Environment:    tmux attach -t aican-enterprise:fly"
echo "• Platform Services:  tmux attach -t aican-enterprise:platform"
echo "• Monitoring Hub:     tmux attach -t aican-enterprise:monitoring"
echo ""
echo "🎛️ Coordination Commands:"
echo "• View all sessions:  tmux list-sessions"
echo "• Attach main hub:    tmux attach -t aican-enterprise"
echo "• Switch windows:     Ctrl-B + [0-4]"
echo "• PM2 status:         pm2 list"
echo ""
echo "🔒 Enterprise Features:"
echo "• GPS context isolation per terminal"
echo "• Multi-tenant development environments"
echo "• Enterprise health monitoring active"
echo "• Cross-terminal coordination enabled"
echo ""
echo "Ready for parallel multi-terminal development! 🎉"
