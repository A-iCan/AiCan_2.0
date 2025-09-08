#!/usr/bin/env bash
set -euo pipefail

# =============================================================================
# AiCan Dev Cloud VM Startup Script
# =============================================================================
# Purpose: Initialize AiCan Dev GPS system on cloud VMs (GCP, AWS, Azure)
# Mirrors local development environment for seamless cloud workflows
# =============================================================================

echo "☁️ AiCan Dev Cloud VM Startup"
echo "=" | head -c 50 && echo ""

# Detect cloud provider
CLOUD_PROVIDER="unknown"
if curl -s -H "Metadata-Flavor: Google" http://169.254.169.254/computeMetadata/v1/project/project-id &>/dev/null; then
    CLOUD_PROVIDER="gcp"
elif curl -s http://169.254.169.254/latest/meta-data/instance-id &>/dev/null; then
    CLOUD_PROVIDER="aws"
elif curl -s -H "Metadata: true" http://169.254.169.254/metadata/instance/compute/vmId &>/dev/null; then
    CLOUD_PROVIDER="azure"
fi

echo "☁️ Cloud Provider: $(echo $CLOUD_PROVIDER | tr '[:lower:]' '[:upper:]')"

# System information
echo "💻 System Info:"
echo "   OS: $(cat /etc/os-release | grep PRETTY_NAME | cut -d'=' -f2 | tr -d '\"')"
echo "   User: $(whoami)"
echo "   Hostname: $(hostname)"
echo "   Instance: $(curl -s http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null || echo 'N/A')"
echo ""

# GPS Environment setup
export GPS_ID="AICAN_DEV_CLOUD"
export GPS_ROLE="platform"
export GPS_WORKSPACE="/home/$(whoami)/AiCan_2.0"
export CLOUD_DEPLOYMENT="true"

echo "📍 GPS Context: $GPS_ID ($GPS_ROLE)"
echo "🌐 Cloud Deployment Mode: Active"

# Create necessary directories
USER_HOME="/home/$(whoami)"
sudo mkdir -p "$USER_HOME/aican_logs/dev"
sudo mkdir -p "$USER_HOME/aican_blackbox"
sudo mkdir -p "$USER_HOME/workspace"
sudo chown -R $(whoami):$(whoami) "$USER_HOME/aican_logs" "$USER_HOME/aican_blackbox" "$USER_HOME/workspace"

# System dependencies installation
echo "📦 Installing system dependencies..."

# Update system packages
if command -v apt-get &> /dev/null; then
    # Ubuntu/Debian
    sudo apt-get update -y
    sudo apt-get install -y curl wget git python3 python3-pip nodejs npm tmux
elif command -v yum &> /dev/null; then
    # RHEL/CentOS/Amazon Linux
    sudo yum update -y
    sudo yum install -y curl wget git python3 python3-pip nodejs npm tmux
elif command -v dnf &> /dev/null; then
    # Fedora
    sudo dnf update -y
    sudo dnf install -y curl wget git python3 python3-pip nodejs npm tmux
fi

# Install Node.js (latest LTS)
if ! command -v node &> /dev/null || [[ "$(node --version)" < "v18" ]]; then
    echo "   Installing Node.js..."
    curl -fsSL https://deb.nodesource.com/setup_lts.x | sudo -E bash -
    sudo apt-get install -y nodejs || sudo yum install -y nodejs || sudo dnf install -y nodejs
fi

# Install PM2 globally
echo "   Installing PM2..."
sudo npm install -g pm2

# Clone AiCan repository
echo "📥 Setting up AiCan Dev workspace..."
cd "$USER_HOME"

if [ ! -d "AiCan_2.0" ]; then
    echo "   Cloning AiCan repository..."
    git clone https://github.com/theanhbach/AiCan_2.0.git || {
        echo "   Creating basic workspace structure..."
        mkdir -p AiCan_2.0
    }
fi

cd AiCan_2.0

# Create cloud-specific GPS script
echo "🔧 Creating cloud GPS initialization..."
cat > cloud_gps_init.sh << 'EOF'
#!/usr/bin/env bash
export GPS_ID="AICAN_DEV_CLOUD"
export GPS_ROLE="platform"
export GPS_WORKSPACE="/home/$(whoami)/AiCan_2.0"
export CLOUD_DEPLOYMENT="true"

echo "☁️ AiCan Dev Cloud GPS Active"
echo "📍 Context: $GPS_ID"
echo "🌐 Cloud Mode: Enabled"

# Start essential monitoring (cloud-optimized)
if command -v python3 &> /dev/null; then
    echo "🔍 Starting cloud monitoring..."
    # Lightweight monitoring for cloud instances
    python3 -c "
import time
import psutil
import json
from datetime import datetime

def cloud_monitor():
    while True:
        stats = {
            'timestamp': datetime.now().isoformat(),
            'cpu_percent': psutil.cpu_percent(),
            'memory_percent': psutil.virtual_memory().percent,
            'disk_percent': psutil.disk_usage('/').percent,
            'gps_id': '$GPS_ID'
        }

        with open('/home/$(whoami)/aican_logs/dev/cloud_stats.json', 'w') as f:
            json.dump(stats, f)

        time.sleep(60)  # Update every minute

cloud_monitor()
" &
    echo "   ✅ Cloud monitoring started (PID: $!)"
fi
EOF

chmod +x cloud_gps_init.sh

# Create PM2 ecosystem for cloud
cat > ecosystem.cloud.config.js << 'EOF'
module.exports = {
  apps: [
    {
      name: 'aican-cloud-monitor',
      script: './cloud_gps_init.sh',
      instances: 1,
      autorestart: true,
      watch: false,
      max_memory_restart: '200M',
      env: {
        GPS_ID: 'AICAN_DEV_CLOUD',
        GPS_ROLE: 'platform',
        NODE_ENV: 'production'
      }
    }
  ]
}
EOF

# Start PM2 processes
echo "🚀 Starting cloud PM2 services..."
pm2 start ecosystem.cloud.config.js
pm2 save

# Setup system service for cloud VM
echo "⚙️ Configuring system startup..."

# Create systemd service (Linux)
sudo tee /etc/systemd/system/aican-dev-cloud.service > /dev/null << EOF
[Unit]
Description=AiCan Dev Cloud GPS System
After=network.target

[Service]
Type=simple
User=$(whoami)
WorkingDirectory=$GPS_WORKSPACE
Environment=GPS_ID=AICAN_DEV_CLOUD
Environment=GPS_ROLE=platform
Environment=PATH=/usr/local/bin:/usr/bin:/bin
ExecStart=/usr/local/bin/pm2-runtime start ecosystem.cloud.config.js
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Enable and start the service
sudo systemctl daemon-reload
sudo systemctl enable aican-dev-cloud.service
sudo systemctl start aican-dev-cloud.service

# Cloud provider specific configuration
case $CLOUD_PROVIDER in
    "gcp")
        echo "🌐 GCP-specific configuration..."

        # Install Google Cloud SDK if needed
        if ! command -v gcloud &> /dev/null; then
            curl https://sdk.cloud.google.com | bash
            source ~/.bashrc
        fi

        # Setup GCP metadata integration
        PROJECT_ID=$(curl -s -H "Metadata-Flavor: Google" http://169.254.169.254/computeMetadata/v1/project/project-id)
        INSTANCE_ID=$(curl -s -H "Metadata-Flavor: Google" http://169.254.169.254/computeMetadata/v1/instance/id)

        echo "   Project ID: $PROJECT_ID"
        echo "   Instance ID: $INSTANCE_ID"
        ;;

    "aws")
        echo "🌐 AWS-specific configuration..."

        # Install AWS CLI if needed
        if ! command -v aws &> /dev/null; then
            pip3 install --user awscli
        fi

        # Setup AWS metadata
        INSTANCE_ID=$(curl -s http://169.254.169.254/latest/meta-data/instance-id)
        REGION=$(curl -s http://169.254.169.254/latest/meta-data/placement/availability-zone | sed 's/[a-z]$//')

        echo "   Instance ID: $INSTANCE_ID"
        echo "   Region: $REGION"
        ;;

    "azure")
        echo "🌐 Azure-specific configuration..."

        # Install Azure CLI if needed
        if ! command -v az &> /dev/null; then
            curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash
        fi

        # Setup Azure metadata
        VM_ID=$(curl -s -H "Metadata: true" http://169.254.169.254/metadata/instance/compute/vmId | tr -d '"')
        SUBSCRIPTION=$(curl -s -H "Metadata: true" http://169.254.169.254/metadata/instance/compute/subscriptionId | tr -d '"')

        echo "   VM ID: $VM_ID"
        echo "   Subscription: $SUBSCRIPTION"
        ;;
esac

# Create health check endpoint for cloud monitoring
echo "🏥 Setting up cloud health endpoint..."
mkdir -p /home/$(whoami)/health
cat > /home/$(whoami)/health/index.html << EOF
<!DOCTYPE html>
<html>
<head>
    <title>AiCan Dev Cloud Health</title>
</head>
<body>
    <h1>🌩️ AiCan Dev Cloud GPS</h1>
    <p><strong>Status:</strong> ✅ Operational</p>
    <p><strong>GPS ID:</strong> $GPS_ID</p>
    <p><strong>Cloud:</strong> $(echo $CLOUD_PROVIDER | tr '[:lower:]' '[:upper:]')</p>
    <p><strong>Started:</strong> $(date)</p>
    <p><strong>Hostname:</strong> $(hostname)</p>

    <h2>System Stats</h2>
    <div id="stats">Loading...</div>

    <script>
        function loadStats() {
            fetch('/stats.json')
                .then(r => r.json())
                .then(data => {
                    document.getElementById('stats').innerHTML = \`
                        <p>CPU: \${data.cpu_percent}%</p>
                        <p>Memory: \${data.memory_percent}%</p>
                        <p>Disk: \${data.disk_percent}%</p>
                        <p>Last Updated: \${data.timestamp}</p>
                    \`;
                })
                .catch(e => {
                    document.getElementById('stats').innerHTML = 'Stats unavailable';
                });
        }

        loadStats();
        setInterval(loadStats, 60000); // Update every minute
    </script>
</body>
</html>
EOF

# Setup simple HTTP server for health checks
python3 -m http.server 8080 --directory /home/$(whoami)/health &
echo "   ✅ Health endpoint: http://$(hostname):8080"

echo ""
echo "☁️ AiCan Dev Cloud VM Startup Complete!"
echo ""
echo "📊 Status Summary:"
echo "   GPS Context: $GPS_ID"
echo "   Cloud Provider: $(echo $CLOUD_PROVIDER | tr '[:lower:]' '[:upper:]')"
echo "   PM2 Processes: $(pm2 list 2>/dev/null | grep online | wc -l) online"
echo "   System Service: aican-dev-cloud.service"
echo "   Health Endpoint: http://$(hostname):8080"
echo ""
echo "🔧 Management Commands:"
echo "   sudo systemctl status aican-dev-cloud    # Check service status"
echo "   pm2 list                                # View PM2 processes"
echo "   pm2 logs                                # View logs"
echo "   ./cloud_gps_init.sh                     # Manual GPS init"
echo ""
echo "🎯 Cloud GPS System: ACTIVE & PERSISTENT"
