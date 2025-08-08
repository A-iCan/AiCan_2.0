#!/bin/bash
# Quick Multi-Claude Agent Deployment Script
# AiCan 2.0 - Enterprise Multi-Agent System
# Chain of Command: Claude Code → Tu Agent → User

set -euo pipefail

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG_FILE="$SCRIPT_DIR/multi_claude_config.json"
DEPLOYER_SCRIPT="$SCRIPT_DIR/multi_claude_deployer.py"

# Functions
print_status() {
    echo -e "${GREEN}[✓]${NC} $1"
}

print_error() {
    echo -e "${RED}[✗]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[!]${NC} $1"
}

print_info() {
    echo -e "${BLUE}[i]${NC} $1"
}

print_header() {
    echo -e "${BLUE}"
    echo "=================================================================="
    echo "  🚀 AiCan 2.0 Multi-Claude Agent Deployment System"
    echo "=================================================================="
    echo -e "${NC}"
    echo "Chain of Command: Claude Code → Tu Agent → User"
    echo "Deployment Mode: Enterprise Production"
    echo ""
}

check_prerequisites() {
    print_info "Checking prerequisites..."
    
    # Check Python
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 is required but not installed"
        exit 1
    fi
    
    # Check required Python packages
    python3 -c "import fastapi, uvicorn, aiohttp, psutil" 2>/dev/null || {
        print_warning "Installing required Python packages..."
        pip3 install fastapi uvicorn aiohttp psutil pydantic
    }
    
    # Check configuration file
    if [[ ! -f "$CONFIG_FILE" ]]; then
        print_error "Configuration file not found: $CONFIG_FILE"
        exit 1
    fi
    
    # Check deployer script
    if [[ ! -f "$DEPLOYER_SCRIPT" ]]; then
        print_error "Deployer script not found: $DEPLOYER_SCRIPT"
        exit 1
    fi
    
    print_status "Prerequisites check passed"
}

show_configuration() {
    print_info "Loading configuration..."
    
    # Extract key information from config
    local total_agents=$(python3 -c "import json; config=json.load(open('$CONFIG_FILE')); print(len(config['claude_instances']))")
    local max_parallel=$(python3 -c "import json; config=json.load(open('$CONFIG_FILE')); print(config['execution_settings']['max_parallel_tasks'])")
    local security_level=$(python3 -c "import json; config=json.load(open('$CONFIG_FILE')); print(config['orchestrator_config']['security_level'])")
    
    echo ""
    echo "📋 Deployment Configuration:"
    echo "   • Total Agents: $total_agents"
    echo "   • Max Parallel Tasks: $max_parallel"
    echo "   • Security Level: $security_level"
    echo "   • Constitutional AI: Enabled"
    echo ""
    
    # Show agent details
    print_info "Agent Configuration:"
    python3 -c "
import json
config = json.load(open('$CONFIG_FILE'))
for agent in config['claude_instances']:
    print(f'   • {agent[\"name\"]} ({agent[\"id\"]}) - Port {agent[\"port\"]} - {agent[\"specialization\"]}')
"
    echo ""
}

deploy_agents() {
    print_info "Starting agent deployment..."
    echo ""
    
    # Run the Python deployer
    python3 "$DEPLOYER_SCRIPT"
    local exit_code=$?
    
    if [[ $exit_code -eq 0 ]]; then
        print_status "Agent deployment completed successfully"
        return 0
    else
        print_error "Agent deployment failed with exit code: $exit_code"
        return $exit_code
    fi
}

show_post_deployment_info() {
    print_info "Post-deployment information:"
    echo ""
    
    # Find the latest deployment directory
    local latest_deployment=$(find deployments -name "multi_claude_*" -type d | sort | tail -1)
    
    if [[ -n "$latest_deployment" && -d "$latest_deployment" ]]; then
        echo "📄 Deployment files:"
        echo "   • Deployment directory: $latest_deployment"
        echo "   • Deployment report: $latest_deployment/deployment_report.md"
        echo "   • Monitoring config: $latest_deployment/monitoring_config.json"
        echo ""
        
        # Show agent endpoints if available
        if [[ -f "$latest_deployment/monitoring_config.json" ]]; then
            print_info "Agent Endpoints:"
            python3 -c "
import json
try:
    config = json.load(open('$latest_deployment/monitoring_config.json'))
    for agent_id, agent_info in config['agents'].items():
        if agent_info['status'] == 'running':
            print(f'   • {agent_info[\"name\"]}: http://localhost:{agent_info[\"port\"]}')
            print(f'     Health: {agent_info[\"health_check_url\"]}')
            print(f'     Specialization: {agent_info[\"specialization\"]}')
            print()
except:
    pass
"
        fi
    fi
    
    echo "🔧 Management Commands:"
    echo "   • Check status: curl http://localhost:8001/health"
    echo "   • Execute task: curl -X POST http://localhost:8001/execute -H 'Content-Type: application/json' -d '{\"task_id\":\"test\",\"description\":\"Hello World\"}'"
    echo "   • Stop all agents: pkill -f 'claude.*agent'"
    echo ""
    
    print_info "Monitoring & Management:"
    echo "   • View logs: tail -f multi_claude_deployment.log"
    echo "   • Monitor processes: ps aux | grep claude"
    echo "   • Check ports: netstat -tlnp | grep ':800[1-5]'"
    echo ""
}

cleanup_existing() {
    print_warning "Checking for existing agent processes..."
    
    # Kill existing agent processes
    local existing_procs=$(pgrep -f "claude.*agent" || true)
    if [[ -n "$existing_procs" ]]; then
        print_warning "Stopping existing agent processes..."
        pkill -f "claude.*agent" || true
        sleep 2
        print_status "Existing processes cleaned up"
    fi
}

main() {
    print_header
    
    # Parse command line arguments
    local command="${1:-deploy}"
    
    case "$command" in
        "deploy")
            check_prerequisites
            show_configuration
            cleanup_existing
            
            read -p "Proceed with deployment? (y/N): " -n 1 -r
            echo
            if [[ $REPLY =~ ^[Yy]$ ]]; then
                deploy_agents
                if [[ $? -eq 0 ]]; then
                    show_post_deployment_info
                fi
            else
                print_info "Deployment cancelled by user"
            fi
            ;;
        
        "status")
            print_info "Checking agent status..."
            local latest_deployment=$(find deployments -name "multi_claude_*" -type d | sort | tail -1)
            if [[ -n "$latest_deployment" && -f "$latest_deployment/monitoring_config.json" ]]; then
                python3 -c "
import json, subprocess, sys
try:
    config = json.load(open('$latest_deployment/monitoring_config.json'))
    print('🎯 Agent Status:')
    for agent_id, agent_info in config['agents'].items():
        port = agent_info['port']
        try:
            result = subprocess.run(['curl', '-s', f'http://localhost:{port}/health'], 
                                  capture_output=True, timeout=5)
            if result.returncode == 0:
                print(f'   ✅ {agent_info[\"name\"]} (port {port}) - HEALTHY')
            else:
                print(f'   ❌ {agent_info[\"name\"]} (port {port}) - DOWN')
        except:
            print(f'   ❌ {agent_info[\"name\"]} (port {port}) - DOWN')
except Exception as e:
    print(f'❌ Error checking status: {e}')
    sys.exit(1)
"
            else
                print_error "No deployment found. Run './deploy_multi_claude.sh deploy' first."
            fi
            ;;
        
        "stop")
            print_warning "Stopping all Claude agents..."
            pkill -f "claude.*agent" || true
            print_status "All agents stopped"
            ;;
        
        "clean")
            print_warning "Cleaning up all deployments..."
            pkill -f "claude.*agent" || true
            rm -rf deployments/multi_claude_*
            rm -f multi_claude_deployment.log
            print_status "Cleanup completed"
            ;;
        
        "help"|*)
            echo "Usage: $0 [command]"
            echo ""
            echo "Commands:"
            echo "  deploy    Deploy all Claude agents (default)"
            echo "  status    Check status of deployed agents"
            echo "  stop      Stop all running agents"
            echo "  clean     Clean up all deployments and logs"
            echo "  help      Show this help message"
            echo ""
            echo "Examples:"
            echo "  $0                    # Deploy agents with confirmation"
            echo "  $0 deploy            # Deploy agents"
            echo "  $0 status            # Check agent status"
            echo "  $0 stop              # Stop all agents"
            ;;
    esac
}

# Trap for cleanup on exit
trap 'echo ""; print_info "Script interrupted"' INT TERM

# Run main function
main "$@"
