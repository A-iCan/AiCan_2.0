#!/bin/bash
# Deploy and Update AiCan Orchestrator with Remote Development Capabilities
# This script updates the orchestrator with new agents and workflows

set -euo pipefail

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m'

# Configuration
AICAN_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_CMD="${PYTHON_CMD:-python3}"
UPDATE_LOG="$HOME/.aican-orchestrator-update.log"

# Function to print colored output
print_status() {
    echo -e "${GREEN}[✓]${NC} $1" | tee -a "$UPDATE_LOG"
}

print_error() {
    echo -e "${RED}[✗]${NC} $1" | tee -a "$UPDATE_LOG"
}

print_info() {
    echo -e "${BLUE}[i]${NC} $1" | tee -a "$UPDATE_LOG"
}

print_warning() {
    echo -e "${YELLOW}[!]${NC} $1" | tee -a "$UPDATE_LOG"
}

# Banner
print_banner() {
    cat << 'EOF'
╔════════════════════════════════════════════════════════════╗
║          AiCan Orchestrator Update & Deployment            ║
║         Adding Remote Development Capabilities             ║
╚════════════════════════════════════════════════════════════╝
EOF
}

# Check Python environment
check_python_env() {
    print_info "Checking Python environment..."
    
    if ! command -v "$PYTHON_CMD" &> /dev/null; then
        print_error "Python not found. Please install Python 3.8+"
        exit 1
    fi
    
    PYTHON_VERSION=$($PYTHON_CMD -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
    print_status "Python $PYTHON_VERSION found"
    
    # Check if we're in the AiCan directory
    if [[ ! -f "$AICAN_DIR/setup.py" ]]; then
        print_error "Not in AiCan directory. Please run from AiCan root."
        exit 1
    fi
    
    print_status "AiCan directory verified"
}

# Install/Update dependencies
install_dependencies() {
    print_info "Installing/updating dependencies..."
    
    # Create virtual environment if it doesn't exist
    if [[ ! -d "$AICAN_DIR/venv" ]]; then
        print_info "Creating virtual environment..."
        $PYTHON_CMD -m venv "$AICAN_DIR/venv"
    fi
    
    # Activate virtual environment
    source "$AICAN_DIR/venv/bin/activate"
    
    # Upgrade pip
    pip install --upgrade pip
    
    # Install AiCan in development mode
    print_info "Installing AiCan in development mode..."
    pip install -e "$AICAN_DIR"
    
    # Install additional dependencies for remote development
    pip install asyncio aiofiles jinja2 pyyaml
    
    print_status "Dependencies installed"
}

# Verify new components
verify_components() {
    print_info "Verifying new components..."
    
    # Check if new files exist
    local components=(
        "aican/agents/remote_dev.py"
        "aican/workflows/remote_dev_workflow.py"
        "aican/orchestrator/remote_dev_integration.py"
        "deploy_enterprise_remote_dev.sh"
        "enhanced_vscode_remote_setup.sh"
    )
    
    local missing=0
    for component in "${components[@]}"; do
        if [[ -f "$AICAN_DIR/$component" ]]; then
            print_status "Found: $component"
        else
            print_error "Missing: $component"
            ((missing++))
        fi
    done
    
    if [[ $missing -gt 0 ]]; then
        print_error "$missing components missing. Please ensure all files are created."
        exit 1
    fi
    
    print_status "All components verified"
}

# Update orchestrator configuration
update_orchestrator_config() {
    print_info "Updating orchestrator configuration..."
    
    # Create orchestrator config file
    cat > "$AICAN_DIR/orchestrator_config.yaml" << 'EOF'
# AiCan Orchestrator Configuration
# Updated with Remote Development Capabilities

orchestrator:
  version: "2.0"
  capabilities:
    - multi_agent_coordination
    - remote_development
    - security_hardening
    - ai_integration
    - monitoring

agents:
  # Core agents
  research:
    enabled: true
    capabilities: ["web_search", "literature_review", "fact_checking"]
  
  code:
    enabled: true
    capabilities: ["generation", "review", "refactoring", "debugging"]
  
  data:
    enabled: true
    capabilities: ["analysis", "visualization", "modeling"]
  
  testing:
    enabled: true
    capabilities: ["unit_testing", "integration_testing", "security_testing"]
  
  deployment:
    enabled: true
    capabilities: ["containerization", "orchestration", "ci_cd"]
  
  monitoring:
    enabled: true
    capabilities: ["metrics", "logging", "alerting"]
  
  # New remote development agents
  vscode_remote:
    enabled: true
    capabilities: ["vscode_setup", "ssh_configuration", "tunnel_setup"]
    priority: high
  
  remote_security:
    enabled: true
    capabilities: ["ssh_hardening", "firewall_configuration", "audit_logging"]
    priority: high
  
  ai_integration:
    enabled: true
    capabilities: ["copilot_setup", "copilot_chat_config", "agent_mode_setup"]
    priority: high
  
  remote_monitoring:
    enabled: true
    capabilities: ["health_monitoring", "performance_tracking", "alert_configuration"]
    priority: medium

workflows:
  remote_development:
    enabled: true
    templates:
      - enterprise_setup
      - quick_setup
      - security_hardening
      - ai_integration
      - monitoring_setup
    
    default_settings:
      security_level: enterprise
      ai_integration: true
      monitoring: true
      multi_device: true

integration:
  natural_language: true
  template_execution: true
  custom_workflows: true
  async_execution: true

monitoring:
  enabled: true
  metrics_export: prometheus
  dashboard: grafana
  alerts:
    - name: orchestrator_error_rate
      threshold: 0.05
      severity: warning
    - name: agent_timeout
      threshold: 300
      severity: critical
EOF
    
    print_status "Orchestrator configuration updated"
}

# Create orchestrator wrapper script
create_orchestrator_wrapper() {
    print_info "Creating orchestrator wrapper script..."
    
    cat > "$AICAN_DIR/aican_orchestrator.py" << 'EOF'
#!/usr/bin/env python3
"""
AiCan Orchestrator - Enhanced with Remote Development

This is the main entry point for the AiCan orchestrator with
full remote development capabilities integrated.
"""

import asyncio
import argparse
import json
import yaml
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any

# Import orchestrator components
from aican.orchestrator.remote_dev_integration import (
    RemoteDevelopmentOrchestrator,
    orchestrate_remote_development,
    execute_remote_dev_template,
    REMOTE_DEV_TASK_TEMPLATES
)
from aican.orchestrator.core import AiCanOrchestrator


class AiCanMasterOrchestrator(RemoteDevelopmentOrchestrator):
    """Master orchestrator with all capabilities"""
    
    def __init__(self, config_path: Optional[str] = None):
        super().__init__()
        self.config = self._load_config(config_path)
        self.session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        print(f"🚀 AiCan Orchestrator initialized (Session: {self.session_id})")
    
    def _load_config(self, config_path: Optional[str] = None) -> Dict[str, Any]:
        """Load orchestrator configuration"""
        if not config_path:
            config_path = Path(__file__).parent / "orchestrator_config.yaml"
        
        if Path(config_path).exists():
            with open(config_path, 'r') as f:
                return yaml.safe_load(f)
        else:
            return {"orchestrator": {"version": "2.0"}}
    
    async def execute_task(self, task: str) -> Dict[str, Any]:
        """Execute a task with full orchestration"""
        print(f"\n📋 Task: {task}")
        print("="*60)
        
        start_time = datetime.now()
        
        try:
            # Run the orchestrator
            result = await self.run(task, workflow_id=f"{self.session_id}_{datetime.now().timestamp()}")
            
            # Calculate execution time
            execution_time = (datetime.now() - start_time).total_seconds()
            
            # Enhance result with metadata
            result["execution_time"] = execution_time
            result["session_id"] = self.session_id
            
            # Print summary
            print("\n✅ Task completed successfully!")
            print(f"⏱️  Execution time: {execution_time:.2f} seconds")
            
            return result
            
        except Exception as e:
            print(f"\n❌ Task failed: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "session_id": self.session_id
            }
    
    async def execute_template(self, template_name: str) -> Dict[str, Any]:
        """Execute a predefined template"""
        if template_name not in REMOTE_DEV_TASK_TEMPLATES:
            print(f"❌ Unknown template: {template_name}")
            print(f"Available templates: {list(REMOTE_DEV_TASK_TEMPLATES.keys())}")
            return {"success": False, "error": "Unknown template"}
        
        print(f"\n📋 Executing template: {template_name}")
        task = REMOTE_DEV_TASK_TEMPLATES[template_name]
        return await self.execute_task(task)
    
    def list_capabilities(self):
        """List all orchestrator capabilities"""
        print("\n🎯 AiCan Orchestrator Capabilities")
        print("="*60)
        
        print("\n📦 Available Agents:")
        for agent_type, config in self.config.get("agents", {}).items():
            if config.get("enabled", True):
                print(f"  - {agent_type}: {', '.join(config.get('capabilities', []))}")
        
        print("\n🔄 Available Workflows:")
        remote_dev = self.config.get("workflows", {}).get("remote_development", {})
        if remote_dev.get("enabled", True):
            print("  Remote Development:")
            for template in remote_dev.get("templates", []):
                print(f"    - {template}")
        
        print("\n💡 Example Tasks:")
        print("  - Set up VS Code remote development with enterprise security")
        print("  - Configure GitHub Copilot for remote development")
        print("  - Harden SSH security for remote access")
        print("  - Set up monitoring for VS Code remote environments")


async def interactive_mode(orchestrator: AiCanMasterOrchestrator):
    """Run orchestrator in interactive mode"""
    print("\n🎮 Interactive Mode - Type 'help' for commands, 'exit' to quit")
    
    while True:
        try:
            task = input("\n> ").strip()
            
            if task.lower() == 'exit':
                print("👋 Goodbye!")
                break
            elif task.lower() == 'help':
                print("\nCommands:")
                print("  help              - Show this help")
                print("  list              - List capabilities")
                print("  template <name>   - Execute a template")
                print("  exit              - Exit interactive mode")
                print("\nOr enter any natural language task.")
            elif task.lower() == 'list':
                orchestrator.list_capabilities()
            elif task.lower().startswith('template '):
                template_name = task.split(' ', 1)[1]
                await orchestrator.execute_template(template_name)
            elif task:
                await orchestrator.execute_task(task)
                
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ Error: {str(e)}")


async def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="AiCan Orchestrator - AI-powered task automation"
    )
    parser.add_argument(
        "task",
        nargs="?",
        help="Task to execute (if not provided, runs in interactive mode)"
    )
    parser.add_argument(
        "--template",
        choices=list(REMOTE_DEV_TASK_TEMPLATES.keys()),
        help="Execute a predefined template"
    )
    parser.add_argument(
        "--config",
        help="Path to configuration file"
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List available capabilities"
    )
    parser.add_argument(
        "--output",
        help="Save output to file"
    )
    
    args = parser.parse_args()
    
    # Initialize orchestrator
    orchestrator = AiCanMasterOrchestrator(config_path=args.config)
    
    # Handle different modes
    if args.list:
        orchestrator.list_capabilities()
    elif args.template:
        result = await orchestrator.execute_template(args.template)
        if args.output:
            with open(args.output, 'w') as f:
                json.dump(result, f, indent=2, default=str)
    elif args.task:
        result = await orchestrator.execute_task(args.task)
        if args.output:
            with open(args.output, 'w') as f:
                json.dump(result, f, indent=2, default=str)
    else:
        # Interactive mode
        await interactive_mode(orchestrator)


if __name__ == "__main__":
    asyncio.run(main())
EOF
    
    chmod +x "$AICAN_DIR/aican_orchestrator.py"
    print_status "Orchestrator wrapper created"
}

# Create quick access scripts
create_access_scripts() {
    print_info "Creating quick access scripts..."
    
    # Create main aican command
    cat > "$AICAN_DIR/aican" << EOF
#!/bin/bash
# AiCan Command Line Interface

AICAN_DIR="$AICAN_DIR"
cd "\$AICAN_DIR"

# Activate virtual environment if it exists
if [[ -f "\$AICAN_DIR/venv/bin/activate" ]]; then
    source "\$AICAN_DIR/venv/bin/activate"
fi

# Run the orchestrator
python "\$AICAN_DIR/aican_orchestrator.py" "\$@"
EOF
    
    chmod +x "$AICAN_DIR/aican"
    
    # Create remote dev specific command
    cat > "$AICAN_DIR/aican-remote" << EOF
#!/bin/bash
# AiCan Remote Development Quick Command

AICAN_DIR="$AICAN_DIR"

case "\${1:-help}" in
    setup)
        bash "\$AICAN_DIR/deploy_enterprise_remote_dev.sh"
        ;;
    quick)
        bash "\$AICAN_DIR/enhanced_vscode_remote_setup.sh" quick
        ;;
    security)
        "\$AICAN_DIR/aican" --template security_hardening
        ;;
    ai)
        "\$AICAN_DIR/aican" --template ai_integration
        ;;
    monitor)
        "\$AICAN_DIR/aican" --template monitoring_setup
        ;;
    *)
        echo "AiCan Remote Development Commands:"
        echo "  setup     - Full enterprise setup"
        echo "  quick     - Quick 5-minute setup"
        echo "  security  - Security hardening only"
        echo "  ai        - AI integration only"
        echo "  monitor   - Monitoring setup only"
        ;;
esac
EOF
    
    chmod +x "$AICAN_DIR/aican-remote"
    
    print_status "Quick access scripts created"
}

# Test the orchestrator
test_orchestrator() {
    print_info "Testing orchestrator integration..."
    
    # Activate virtual environment
    source "$AICAN_DIR/venv/bin/activate"
    
    # Run a simple test
    $PYTHON_CMD << 'EOF'
import asyncio
import sys

async def test():
    try:
        from aican.orchestrator.remote_dev_integration import RemoteDevelopmentOrchestrator
        from aican.agents.registry import AGENT_REGISTRY
        
        print("✓ Imports successful")
        
        # Check if new agents are registered
        expected_agents = ["vscode_remote", "remote_security", "ai_integration", "remote_monitoring"]
        missing = [a for a in expected_agents if a not in AGENT_REGISTRY]
        
        if missing:
            print(f"✗ Missing agents: {missing}")
            return False
        else:
            print("✓ All remote development agents registered")
        
        # Test orchestrator initialization
        orchestrator = RemoteDevelopmentOrchestrator()
        print("✓ Orchestrator initialized")
        
        return True
        
    except Exception as e:
        print(f"✗ Test failed: {str(e)}")
        return False

result = asyncio.run(test())
sys.exit(0 if result else 1)
EOF
    
    if [[ $? -eq 0 ]]; then
        print_status "Orchestrator tests passed"
    else
        print_error "Orchestrator tests failed"
        exit 1
    fi
}

# Create documentation
create_documentation() {
    print_info "Creating deployment documentation..."
    
    cat > "$AICAN_DIR/ORCHESTRATOR_UPDATE.md" << EOF
# AiCan Orchestrator Update Documentation

## Overview

The AiCan Orchestrator has been updated with comprehensive VS Code Remote Development capabilities.

### New Features

1. **Remote Development Agents**
   - VSCodeRemoteAgent: Core VS Code setup
   - RemoteSecurityAgent: Enterprise security
   - AIIntegrationAgent: GitHub Copilot setup
   - RemoteMonitoringAgent: Health monitoring

2. **Workflow Templates**
   - enterprise_setup: Full 30-minute setup
   - quick_setup: 5-minute minimal setup
   - security_hardening: Security focus
   - ai_integration: AI tools only
   - monitoring_setup: Monitoring only

3. **Natural Language Processing**
   - Understands remote development tasks
   - Automatically selects appropriate agents
   - Generates deployment packages

## Usage

### Command Line Interface

\`\`\`bash
# Interactive mode
./aican

# Execute specific task
./aican "Set up VS Code remote development with Copilot"

# Use template
./aican --template enterprise_setup

# List capabilities
./aican --list
\`\`\`

### Quick Commands

\`\`\`bash
# Full setup
./aican-remote setup

# Quick setup
./aican-remote quick

# Security only
./aican-remote security

# AI tools only
./aican-remote ai
\`\`\`

### Python API

\`\`\`python
from aican.orchestrator.remote_dev_integration import orchestrate_remote_development

# Natural language task
result = await orchestrate_remote_development(
    "Set up enterprise VS Code remote development"
)

# Use template
result = await execute_remote_dev_template("enterprise_setup")
\`\`\`

## Configuration

Edit \`orchestrator_config.yaml\` to customize:
- Agent priorities
- Default settings
- Workflow templates
- Monitoring configuration

## Monitoring

View orchestrator metrics:
- Session logs: \`~/.aican-orchestrator-update.log\`
- Task results: Saved with \`--output\` flag
- Real-time monitoring: Use monitoring agent

## Troubleshooting

1. **Import errors**: Run \`pip install -e .\` in AiCan directory
2. **Agent not found**: Verify all files in \`aican/agents/\`
3. **Workflow fails**: Check orchestrator logs

## Next Steps

1. Test with: \`./aican --list\`
2. Run quick setup: \`./aican-remote quick\`
3. Try natural language: \`./aican\` (interactive)

---

Updated: $(date)
Version: 2.0
EOF
    
    print_status "Documentation created: ORCHESTRATOR_UPDATE.md"
}

# Main deployment function
main() {
    print_banner
    echo ""
    
    # Start logging
    echo "=== AiCan Orchestrator Update Log ===" > "$UPDATE_LOG"
    echo "Started: $(date)" >> "$UPDATE_LOG"
    
    # Run deployment steps
    check_python_env
    install_dependencies
    verify_components
    update_orchestrator_config
    create_orchestrator_wrapper
    create_access_scripts
    test_orchestrator
    create_documentation
    
    # Summary
    echo ""
    echo "╔════════════════════════════════════════════════════════════╗"
    echo "║               ✅ Orchestrator Update Complete!             ║"
    echo "╚════════════════════════════════════════════════════════════╝"
    echo ""
    echo "🎯 Quick Start Commands:"
    echo "   ./aican                    - Run orchestrator (interactive)"
    echo "   ./aican --list            - List all capabilities"
    echo "   ./aican-remote setup      - Full remote dev setup"
    echo "   ./aican-remote quick      - Quick 5-minute setup"
    echo ""
    echo "📋 Example Tasks:"
    echo '   ./aican "Set up VS Code remote development with Copilot"'
    echo '   ./aican "Harden SSH security for remote access"'
    echo '   ./aican --template enterprise_setup'
    echo ""
    echo "📚 Documentation: ORCHESTRATOR_UPDATE.md"
    echo "📊 Update log: $UPDATE_LOG"
    echo ""
    
    # Add to PATH suggestion
    print_info "To add AiCan to your PATH:"
    echo "   export PATH=\"\$PATH:$AICAN_DIR\""
    echo "   # Add to ~/.bashrc or ~/.zshrc to make permanent"
    echo ""
}

# Run main function
main "$@"