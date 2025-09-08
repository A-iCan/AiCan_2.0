#!/usr/bin/env bash
# scripts/run-hub.sh — start hub correctly

set -euo pipefail

echo "🚀 Starting AiCan Hub using bash..."

# Create scripts directory if it doesn't exist
mkdir -p scripts

# Make sure we're in the right directory
cd /Users/nguythe/AiCan_2.0

# Check for existing hub process and clean up
echo "🧹 Cleaning up existing processes..."
pm2 delete aican-hub >/dev/null 2>&1 || true
pm2 delete aicanfly-collab >/dev/null 2>&1 || true

# Check if ecosystem config exists
if [ ! -f "ecosystem.config.js" ]; then
    echo "📝 Creating ecosystem config..."
    cat > ecosystem.config.js << 'EOF'
module.exports = {
  apps: [
    {
      name: 'aican-hub',
      script: 'npm',
      args: 'run dev',
      cwd: '/Users/nguythe/AiCan_2.0',
      instances: 1,
      autorestart: true,
      watch: false,
      max_memory_restart: '1G',
      env: {
        NODE_ENV: 'development',
        PORT: 3000
      }
    },
    {
      name: 'aicanfly-collab',
      script: 'scripts/collab-agent.js',
      cwd: '/Users/nguythe/AiCan_2.0',
      instances: 1,
      autorestart: true,
      watch: false,
      max_memory_restart: '500M'
    }
  ]
};
EOF
fi

# Create collab agent script if missing
if [ ! -f "scripts/collab-agent.js" ]; then
    echo "📝 Creating collab agent script..."
    cat > scripts/collab-agent.js << 'EOF'
#!/usr/bin/env node
// Collaboration Agent for AiCan Hub

const http = require('http');
const port = 3001;

const server = http.createServer((req, res) => {
  res.writeHead(200, { 'Content-Type': 'application/json' });
  res.end(JSON.stringify({
    status: 'active',
    agent: 'aicanfly-collab',
    timestamp: new Date().toISOString(),
    capabilities: ['task_coordination', 'agent_communication', 'workflow_sync']
  }));
});

server.listen(port, () => {
  console.log(`🤖 AiCan Collab Agent running on port ${port}`);
});

// Keep alive
setInterval(() => {
  console.log(`[${new Date().toISOString()}] Collab agent heartbeat`);
}, 30000);
EOF
    chmod +x scripts/collab-agent.js
fi

# Start hub using pm2 ecosystem
echo "🔄 Starting AiCan Hub via PM2..."
pm2 start ecosystem.config.js

# Save PM2 process list
pm2 save >/dev/null || true

echo "✅ Hub startup complete!"
echo ""
echo "📊 Hub status:"
pm2 ls | grep -E "(aican-hub|aicanfly-collab)" || echo "No processes found"

echo ""
echo "🔗 Hub endpoints:"
echo "  - Main Hub: http://localhost:3000"
echo "  - Collab Agent: http://localhost:3001"

echo ""
echo "📋 Quick commands:"
echo "  - View logs: pm2 logs aican-hub"
echo "  - Stop hub: pm2 stop aican-hub"
echo "  - Restart hub: pm2 restart aican-hub"
