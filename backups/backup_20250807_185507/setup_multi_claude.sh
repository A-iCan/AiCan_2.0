#!/bin/bash
# AiCan 2.0 Multi-Claude Setup Script
# Prepares environment for multi-agent deployment

set -euo pipefail

# Color codes
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

print_status() { echo -e "${GREEN}[✓]${NC} $1"; }
print_warning() { echo -e "${YELLOW}[!]${NC} $1"; }
print_info() { echo -e "${BLUE}[i]${NC} $1"; }

print_info "🚀 Setting up AiCan 2.0 Multi-Claude Environment"
echo "=================================================================="

# Install Python dependencies
print_info "Installing Python dependencies..."
pip3 install --upgrade pip
pip3 install fastapi uvicorn aiohttp psutil pydantic

print_status "Python dependencies installed"

# Create necessary directories
print_info "Creating directory structure..."
mkdir -p deployments
mkdir -p logs

print_status "Directory structure created"

# Make scripts executable
print_info "Setting script permissions..."
chmod +x deploy_multi_claude.sh
chmod +x multi_claude_deployer.py
chmod +x manage_claude_agents.py

print_status "Script permissions set"

# Validate configuration
print_info "Validating configuration..."
python3 -c "
import json
try:
    with open('multi_claude_config.json', 'r') as f:
        config = json.load(f)
    print('✅ Configuration file is valid')
    print(f'   - Total agents: {len(config[\"claude_instances\"])}')
    print(f'   - Security level: {config[\"orchestrator_config\"][\"security_level\"]}')
    print(f'   - Chain of command: {config[\"orchestrator_config\"][\"chain_of_command\"]}')
except Exception as e:
    print(f'❌ Configuration validation failed: {e}')
    exit(1)
"

print_status "Configuration validated"

echo ""
echo "🎉 Setup completed successfully!"
echo ""
echo "📋 Next steps:"
echo "   1. Deploy agents: ./deploy_multi_claude.sh"
echo "   2. Check status: python3 manage_claude_agents.py health"
echo "   3. Execute tasks: python3 manage_claude_agents.py execute 'Hello World'"
echo "   4. Monitor agents: python3 manage_claude_agents.py monitor"
echo ""
echo "📚 Available commands:"
echo "   • Deploy: ./deploy_multi_claude.sh deploy"
echo "   • Status: ./deploy_multi_claude.sh status"
echo "   • Stop: ./deploy_multi_claude.sh stop"
echo "   • Manage: python3 manage_claude_agents.py [health|execute|monitor|info|metrics]"
echo ""
