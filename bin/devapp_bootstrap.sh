#!/usr/bin/env bash
# bin/devapp_bootstrap.sh - Bootstrap AiCan DevApp Platform with industry best practices
set -euo pipefail

echo "🚀 Bootstrapping AiCan DevApp Platform..."

# Change to project directory
cd "$(dirname "$0")/.."
ROOT_DIR="$(pwd)"

# Set GPS context for AiCan DevApp Platform
export AICAN_SESSION_ID="AICAN_BOOTSTRAP_$(date +%s)"
export GPS_CONTEXT="AICAN_DEVAPP"

# Log bootstrap session
mkdir -p ~/.aican_sessions
echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) BOOTSTRAP $AICAN_SESSION_ID CONTEXT=$GPS_CONTEXT" \
  >> ~/.aican_sessions/enhanced.log

# 1. Environment validation
echo "🔍 Validating environment..."
if [[ ! -f ".env" ]]; then
  echo "❌ No .env found. Creating from template..."
  if [[ -f ".env.example" ]]; then
    cp .env.example .env
    echo "✅ Created .env from .env.example"
  else
    echo "❌ No .env.example found. Please create .env with required variables."
    exit 1
  fi
fi

# Source environment
source .env 2>/dev/null || true

# 2. Check for required services directory structure
echo "📁 Checking service structure..."
required_dirs=(
  "services"
  "services/story-layer"
  "services/devapp"
  "bin"
  "logs"
)

for dir in "${required_dirs[@]}"; do
  if [[ ! -d "$dir" ]]; then
    echo "📁 Creating directory: $dir"
    mkdir -p "$dir"
  fi
done

# 3. Create story-layer service if not exists
if [[ ! -f "services/story-layer/index.js" ]]; then
  echo "📝 Creating Story Layer service..."
  cat > services/story-layer/index.js << 'EOF'
const express = require('express');
const app = express();
const PORT = process.env.STORY_LAYER_PORT || 4001;

app.use(express.json());

// Health check endpoint
app.get('/health', (req, res) => {
  res.json({
    status: 'healthy',
    service: 'story-layer',
    timestamp: new Date().toISOString(),
    port: PORT
  });
});

// Story endpoints
app.get('/api/stories', (req, res) => {
  res.json({ stories: [], message: 'Story Layer active' });
});

app.post('/api/stories', (req, res) => {
  console.log('Story created:', req.body);
  res.json({ success: true, story: req.body });
});

app.listen(PORT, () => {
  console.log(`🎭 Story Layer running on port ${PORT}`);
});
EOF
fi

# 4. Create devapp service if not exists
if [[ ! -f "services/devapp/index.js" ]]; then
  echo "📝 Creating DevApp service..."
  cat > services/devapp/index.js << 'EOF'
const express = require('express');
const app = express();
const PORT = process.env.DEVAPP_PORT || 3001;

app.use(express.json());

// Health check endpoint
app.get('/health', (req, res) => {
  res.json({
    status: 'healthy',
    service: 'devapp',
    timestamp: new Date().toISOString(),
    port: PORT
  });
});

// DevApp API endpoints
app.get('/api/status', (req, res) => {
  res.json({
    platform: 'AiCan DevApp',
    status: 'active',
    services: {
      'story-layer': 'http://localhost:4001',
      'devapp': 'http://localhost:3001'
    }
  });
});

app.post('/api/scaffold', (req, res) => {
  console.log('Scaffold request:', req.body);
  res.json({ success: true, scaffold: req.body });
});

app.listen(PORT, () => {
  console.log(`🔧 DevApp service running on port ${PORT}`);
});
EOF
fi

# 5. Create package.json for services if not exists
if [[ ! -f "services/package.json" ]]; then
  echo "📦 Creating services package.json..."
  cat > services/package.json << 'EOF'
{
  "name": "aican-devapp-services",
  "version": "1.0.0",
  "description": "AiCan DevApp Platform Services",
  "main": "index.js",
  "scripts": {
    "start": "node index.js",
    "dev": "nodemon index.js"
  },
  "dependencies": {
    "express": "^4.18.2"
  },
  "devDependencies": {
    "nodemon": "^3.0.1"
  }
}
EOF
fi

# 6. Install service dependencies
echo "📦 Installing service dependencies..."
cd services
if ! npm list express >/dev/null 2>&1; then
  npm install --silent
fi
cd "$ROOT_DIR"

# 7. PM2 ecosystem configuration
if [[ ! -f "ecosystem.config.js" ]]; then
  echo "⚙️ Creating PM2 ecosystem config..."
  cat > ecosystem.config.js << 'EOF'
module.exports = {
  apps: [{
    name: 'story-layer',
    script: './services/story-layer/index.js',
    env: {
      NODE_ENV: 'development',
      STORY_LAYER_PORT: 4001
    },
    env_production: {
      NODE_ENV: 'production',
      STORY_LAYER_PORT: 4001
    },
    watch: ['services/story-layer'],
    ignore_watch: ['node_modules', 'logs']
  }, {
    name: 'devapp',
    script: './services/devapp/index.js',
    env: {
      NODE_ENV: 'development',
      DEVAPP_PORT: 3001
    },
    env_production: {
      NODE_ENV: 'production',
      DEVAPP_PORT: 3001
    },
    watch: ['services/devapp'],
    ignore_watch: ['node_modules', 'logs']
  }]
};
EOF
fi

# 8. Start services with PM2
echo "🚀 Starting services with PM2..."
if command -v pm2 >/dev/null 2>&1; then
  # Stop existing processes
  pm2 delete story-layer 2>/dev/null || true
  pm2 delete devapp 2>/dev/null || true

  # Start services
  pm2 start ecosystem.config.js
  pm2 save

  echo "✅ PM2 services started"
else
  echo "⚠️ PM2 not installed. Installing globally..."
  npm install -g pm2
  pm2 start ecosystem.config.js
  pm2 save
fi

# 9. Wait for services to start and health check
echo "🔍 Waiting for services to start..."
sleep 3

# Health check function
health_check() {
  local service="$1"
  local port="$2"
  local max_attempts=10
  local attempt=1

  while [[ $attempt -le $max_attempts ]]; do
    if curl -s "http://localhost:$port/health" >/dev/null 2>&1; then
      echo "   ✅ $service (port $port) - healthy"
      return 0
    fi
    echo "   ⏳ $service (port $port) - attempt $attempt/$max_attempts"
    sleep 2
    ((attempt++))
  done

  echo "   ❌ $service (port $port) - failed to start"
  return 1
}

# Check services
health_check "story-layer" "4001"
health_check "devapp" "3001"

# 10. Create devapp CLI if not exists
if [[ ! -f "bin/devapp" ]]; then
  echo "🛠 Creating devapp CLI..."
  cat > bin/devapp << 'EOF'
#!/usr/bin/env bash
# DevApp CLI - AiCan Development Platform CLI

set -euo pipefail

DEVAPP_API="http://localhost:3001/api"
STORY_API="http://localhost:4001/api"

show_help() {
  cat << 'HELP'
AiCan DevApp CLI - Development Platform Management

USAGE:
  devapp <command> [options]

COMMANDS:
  status              Show platform status
  scaffold <type>     Scaffold new service/component
  logs                Show service logs
  restart             Restart all services
  health              Run health checks
  help                Show this help

EXAMPLES:
  devapp status
  devapp scaffold microservice
  devapp logs story-layer
  devapp restart
HELP
}

cmd_status() {
  echo "🔍 AiCan DevApp Platform Status"
  echo "================================"

  # Check API endpoints
  if curl -s "$DEVAPP_API/status" >/dev/null 2>&1; then
    echo "✅ DevApp API - healthy"
  else
    echo "❌ DevApp API - not responding"
  fi

  if curl -s "$STORY_API/stories" >/dev/null 2>&1; then
    echo "✅ Story Layer - healthy"
  else
    echo "❌ Story Layer - not responding"
  fi

  # PM2 process status
  if command -v pm2 >/dev/null 2>&1; then
    echo ""
    echo "📊 PM2 Processes:"
    pm2 jlist | jq -r '.[] | "  \(.name): \(.pm2_env.status) (CPU: \(.monit.cpu)%, Memory: \(.monit.memory/1024/1024 | round)MB)"' 2>/dev/null || pm2 ls
  fi
}

cmd_scaffold() {
  local type="${1:-microservice}"
  echo "🏗 Scaffolding new $type..."

  curl -s -X POST "$DEVAPP_API/scaffold" \
    -H "Content-Type: application/json" \
    -d "{\"type\":\"$type\"}" | jq '.' 2>/dev/null || echo "Scaffold request sent"
}

cmd_logs() {
  local service="${1:-all}"
  if command -v pm2 >/dev/null 2>&1; then
    if [[ "$service" == "all" ]]; then
      pm2 logs
    else
      pm2 logs "$service"
    fi
  else
    echo "❌ PM2 not available for log viewing"
  fi
}

cmd_restart() {
  echo "🔄 Restarting services..."
  if command -v pm2 >/dev/null 2>&1; then
    pm2 restart all
    echo "✅ Services restarted"
  else
    echo "❌ PM2 not available"
  fi
}

cmd_health() {
  echo "🏥 Running health checks..."

  services=("devapp:3001" "story-layer:4001")
  for service in "${services[@]}"; do
    name=${service%:*}
    port=${service#*:}

    if curl -s "http://localhost:$port/health" | jq -r '.status' 2>/dev/null | grep -q "healthy"; then
      echo "✅ $name - healthy"
    else
      echo "❌ $name - unhealthy"
    fi
  done
}

# Main command router
case "${1:-help}" in
  status) cmd_status ;;
  scaffold) cmd_scaffold "${2:-}" ;;
  logs) cmd_logs "${2:-}" ;;
  restart) cmd_restart ;;
  health) cmd_health ;;
  help|--help|-h) show_help ;;
  *) echo "Unknown command: $1"; show_help; exit 1 ;;
esac
EOF
  chmod +x bin/devapp
fi

# Log completion
echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) BOOTSTRAP_COMPLETE $AICAN_SESSION_ID CONTEXT=$GPS_CONTEXT" \
  >> ~/.aican_sessions/enhanced.log

echo ""
echo "✅ AiCan DevApp Platform Bootstrap Complete!"
echo "   🆔 Session: $AICAN_SESSION_ID"
echo "   🛰 GPS Context: $GPS_CONTEXT"
echo ""
echo "🎯 Quick Start:"
echo "   ./bin/devapp status    # Check platform health"
echo "   ./bin/devapp health    # Run health checks"
echo "   ./bin/resume.sh        # Resume session in new terminal"
echo ""
echo "🌐 Services:"
echo "   Story Layer: http://localhost:4001"
echo "   DevApp API:  http://localhost:3001"
echo ""
echo "📊 Management:"
echo "   pm2 logs              # View all service logs"
echo "   pm2 monit            # Monitor processes"
echo "   pm2 restart all      # Restart services"
