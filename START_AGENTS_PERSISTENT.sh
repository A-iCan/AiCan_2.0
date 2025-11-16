#!/bin/bash
# Persistent Agent Deployment - Actually Runs Agents Continuously

set -e

echo "======================================"
echo "AiCan 2.0 - PERSISTENT Agent Deployment"
echo "======================================"
echo ""

cd "$(dirname "$0")"

# Check for deployment method
if command -v docker-compose &> /dev/null || command -v docker &> /dev/null; then
    echo "🐳 Docker detected - Using Docker Compose"
    echo ""

    # Build and start
    docker-compose -f docker-compose.agents.yml up -d --build

    echo ""
    echo "✅ Agents deployed in Docker containers"
    echo ""
    echo "Verify deployment:"
    echo "  docker-compose -f docker-compose.agents.yml ps"
    echo ""
    echo "View logs:"
    echo "  docker-compose -f docker-compose.agents.yml logs -f aican-agents"
    echo ""
    echo "Access monitoring:"
    echo "  Prometheus: http://localhost:9091"
    echo "  Grafana:    http://localhost:3000 (admin/admin)"
    echo ""

elif command -v screen &> /dev/null; then
    echo "📺 Using screen for persistent session"
    echo ""

    # Start in screen session
    screen -dmS aican-agents bash -c "
        cd '$PWD'
        python3 -u aican/deploy_production_agents.py 2>&1 | tee logs/agents.log
    "

    echo "✅ Agents started in screen session 'aican-agents'"
    echo ""
    echo "Attach to session:"
    echo "  screen -r aican-agents"
    echo ""
    echo "View logs:"
    echo "  tail -f logs/agents.log"
    echo ""

elif command -v tmux &> /dev/null; then
    echo "🖥️  Using tmux for persistent session"
    echo ""

    # Start in tmux session
    tmux new-session -d -s aican-agents "
        cd '$PWD'
        python3 -u aican/deploy_production_agents.py 2>&1 | tee logs/agents.log
    "

    echo "✅ Agents started in tmux session 'aican-agents'"
    echo ""
    echo "Attach to session:"
    echo "  tmux attach -t aican-agents"
    echo ""

else
    echo "⚠️  No persistence method found"
    echo ""
    echo "Options:"
    echo "  1. Install Docker: https://docs.docker.com/get-docker/"
    echo "  2. Install screen: apt-get install screen"
    echo "  3. Install tmux: apt-get install tmux"
    echo ""
    echo "Running in foreground (will stop when you exit):"
    python3 -u aican/deploy_production_agents.py
fi

# Verify agents are running
sleep 3
echo ""
echo "Verification:"
if docker-compose -f docker-compose.agents.yml ps 2>/dev/null | grep -q "Up"; then
    echo "  ✓ Docker containers running"
elif screen -list | grep -q aican-agents; then
    echo "  ✓ Screen session active"
elif tmux list-sessions 2>/dev/null | grep -q aican-agents; then
    echo "  ✓ Tmux session active"
else
    echo "  ⚠  Check logs for issues"
fi
