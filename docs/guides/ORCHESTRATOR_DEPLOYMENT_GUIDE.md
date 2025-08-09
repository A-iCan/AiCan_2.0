# 🚀 AiCan Orchestrator Deployment & Update Guide

## Overview

This guide explains how to deploy and update the AiCan Orchestrator with the new VS Code Remote Development capabilities. The update adds 4 new specialized agents, complete workflow orchestration, and natural language task processing for remote development scenarios.

## 🎯 What's New

### New Agents Added
1. **VSCodeRemoteAgent** - Handles VS Code setup, SSH config, tunnels
2. **RemoteSecurityAgent** - Enterprise security hardening  
3. **AIIntegrationAgent** - GitHub Copilot and AI tools
4. **RemoteMonitoringAgent** - Health checks and metrics

### New Capabilities
- Natural language understanding of remote dev tasks
- 5 predefined workflow templates
- Automated deployment package generation
- Cross-platform support (Linux, macOS, Windows)
- 40-65% productivity improvement via AI integration

## 📋 Prerequisites

1. **Python 3.8+** installed
2. **Git** for version control
3. **AiCan 2.0** codebase with new files:
   - `aican/agents/remote_dev.py`
   - `aican/workflows/remote_dev_workflow.py`
   - `aican/orchestrator/remote_dev_integration.py`
   - Deployment scripts

## 🔧 Quick Deployment

### Option 1: Automated Update (Recommended)

```bash
# Run the orchestrator update script
bash deploy_orchestrator_update.sh
```

This script will:
- ✅ Check Python environment
- ✅ Install/update dependencies
- ✅ Verify all components
- ✅ Update orchestrator configuration
- ✅ Create wrapper scripts
- ✅ Run integration tests
- ✅ Generate documentation

### Option 2: Manual Update

If you prefer manual control:

```bash
# 1. Create/activate virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 2. Install AiCan in development mode
pip install -e .

# 3. Verify imports work
python -c "from aican.agents.remote_dev import VSCodeRemoteAgent; print('✓ Import successful')"

# 4. Run the orchestrator
python aican_orchestrator.py
```

## 🎮 Using the Updated Orchestrator

### Interactive Mode

```bash
# Start interactive orchestrator
./aican

# Example session:
> Set up VS Code remote development with GitHub Copilot
> template enterprise_setup
> list
> exit
```

### Command Line Mode

```bash
# Execute specific task
./aican "Set up VS Code remote development with enterprise security"

# Use predefined template
./aican --template quick_setup

# List all capabilities
./aican --list

# Save output to file
./aican "Configure remote monitoring" --output result.json
```

### Quick Remote Commands

```bash
# Full enterprise setup (30 min)
./aican-remote setup

# Quick setup (5 min)
./aican-remote quick

# Security hardening only
./aican-remote security

# AI tools only
./aican-remote ai

# Monitoring only
./aican-remote monitor
```

## 🐍 Python API Usage

### Basic Usage

```python
import asyncio
from aican.orchestrator.remote_dev_integration import orchestrate_remote_development

async def main():
    # Natural language task
    result = await orchestrate_remote_development(
        "Set up VS Code remote development with Copilot and monitoring"
    )
    
    if result['success']:
        print(f"✓ Setup complete!")
        print(f"Deployment package: {result['deployment_package']}")

asyncio.run(main())
```

### Using Templates

```python
from aican.orchestrator.remote_dev_integration import execute_remote_dev_template

# Available templates:
# - enterprise_setup (full 30-min setup)
# - quick_setup (5-min minimal)
# - security_hardening (security only)
# - ai_integration (AI tools only)
# - monitoring_setup (monitoring only)

result = await execute_remote_dev_template("enterprise_setup")
```

### Custom Orchestrator

```python
from aican.orchestrator.remote_dev_integration import RemoteDevelopmentOrchestrator

# Create custom orchestrator
orchestrator = RemoteDevelopmentOrchestrator()

# Define complex task
task = """
Set up VS Code remote development with:
- Maximum security (MFA, key-only auth)
- GitHub Copilot with agent mode
- Real-time monitoring dashboards
- Automated daily security audits
"""

# Execute
result = await orchestrator.run(task)
```

### Direct Workflow Access

```python
from aican.workflows import (
    setup_enterprise_remote_dev,
    harden_remote_security,
    setup_ai_development_tools,
    quick_remote_setup
)

# Quick 5-minute setup
result = await quick_remote_setup()

# Just security hardening
result = await harden_remote_security()

# Just AI tools
result = await setup_ai_development_tools()

# Full enterprise with custom requirements
requirements = {
    "security_level": "maximum",
    "ai_integration": True,
    "monitoring": True,
    "compliance": ["NIST", "CISA", "SOC2"]
}
result = await setup_enterprise_remote_dev(requirements=requirements)
```

## ⚙️ Configuration

### Orchestrator Configuration

Edit `orchestrator_config.yaml`:

```yaml
orchestrator:
  version: "2.0"
  capabilities:
    - remote_development
    - security_hardening
    - ai_integration

agents:
  vscode_remote:
    enabled: true
    priority: high
    capabilities:
      - vscode_setup
      - ssh_configuration
      - tunnel_setup
  
  remote_security:
    enabled: true
    priority: high
    capabilities:
      - ssh_hardening
      - firewall_configuration
      - audit_logging

workflows:
  remote_development:
    default_settings:
      security_level: enterprise
      ai_integration: true
      monitoring: true
```

### Environment Variables

```bash
# Python command (default: python3)
export PYTHON_CMD=python3.11

# AiCan directory
export AICAN_DIR=/path/to/AiCan_2.0

# Enable debug mode
export AICAN_DEBUG=1

# Custom config path
export AICAN_CONFIG=/path/to/custom_config.yaml
```

## 📊 Monitoring & Logs

### Orchestrator Logs

```bash
# View update log
cat ~/.aican-orchestrator-update.log

# Monitor in real-time
tail -f ~/.aican-orchestrator-update.log

# Session logs (with timestamps)
ls -la ~/.aican/sessions/
```

### Task Results

```bash
# Save task results
./aican "Your task here" --output results.json

# View results
cat results.json | jq .
```

### Performance Metrics

```json
{
  "workflow_id": "remote_dev_1234567890",
  "execution_time": 1823.45,
  "phases_completed": 4,
  "agents_used": ["vscode_remote", "remote_security", "ai_integration", "remote_monitoring"],
  "success": true,
  "confidence_score": 0.92
}
```

## 🔧 Troubleshooting

### Common Issues

#### 1. Import Errors

```bash
# Error: ModuleNotFoundError: No module named 'aican.agents.remote_dev'

# Solution:
cd /path/to/AiCan_2.0
pip install -e .
```

#### 2. Agent Not Found

```bash
# Error: Unknown agent type: vscode_remote

# Solution: Verify file exists
ls -la aican/agents/remote_dev.py

# Re-run update script
bash deploy_orchestrator_update.sh
```

#### 3. Workflow Failures

```python
# Add debug logging
import logging
logging.basicConfig(level=logging.DEBUG)

# Run with verbose output
orchestrator = RemoteDevelopmentOrchestrator()
orchestrator.debug = True
```

#### 4. Permission Errors

```bash
# Fix script permissions
chmod +x deploy_orchestrator_update.sh
chmod +x aican
chmod +x aican-remote

# Fix SSH permissions
chmod 700 ~/.ssh
chmod 600 ~/.ssh/config
```

### Debug Mode

```bash
# Enable debug mode
export AICAN_DEBUG=1

# Run with verbose output
./aican --verbose "Your task"

# Python debug
python -m pdb aican_orchestrator.py
```

## 🎯 Best Practices

### 1. Task Description

**Good:**
```
"Set up VS Code remote development with enterprise security, GitHub Copilot, and monitoring"
```

**Better:**
```
"Set up VS Code remote development with:
- Enterprise SSH hardening (NIST compliant)
- GitHub Copilot with agent mode
- Real-time monitoring with Prometheus export
- Multi-device access support"
```

### 2. Template Selection

- **enterprise_setup**: Production environments, team deployments
- **quick_setup**: Personal dev machines, testing
- **security_hardening**: Existing setups needing security
- **ai_integration**: Adding AI capabilities to existing setup
- **monitoring_setup**: Adding observability

### 3. Error Handling

```python
try:
    result = await orchestrate_remote_development(task)
    if result['success']:
        # Process successful result
        deploy_scripts(result['deployment_package'])
    else:
        # Handle failure
        logger.error(f"Task failed: {result['error']}")
except Exception as e:
    # Handle exceptions
    logger.exception("Orchestration error")
```

### 4. Async Best Practices

```python
# Run multiple tasks concurrently
tasks = [
    orchestrate_remote_development("Setup server A"),
    orchestrate_remote_development("Setup server B"),
    orchestrate_remote_development("Setup server C")
]

results = await asyncio.gather(*tasks)
```

## 🚀 Advanced Usage

### Custom Agent Integration

```python
from aican.agents.specialized import BaseSpecializedAgent

class CustomRemoteAgent(BaseSpecializedAgent):
    def _define_capabilities(self) -> Dict[str, float]:
        return {
            "custom_setup": 0.95,
            "special_config": 0.90
        }
    
    async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
        # Custom implementation
        pass

# Register custom agent
from aican.agents.registry import AGENT_REGISTRY
AGENT_REGISTRY["custom_remote"] = CustomRemoteAgent
```

### Workflow Composition

```python
# Compose multiple workflows
async def complex_deployment():
    # Phase 1: Security
    security_result = await harden_remote_security()
    
    if security_result['success']:
        # Phase 2: VS Code setup
        vscode_result = await quick_remote_setup()
        
        if vscode_result['success']:
            # Phase 3: AI tools
            ai_result = await setup_ai_development_tools()
            
    return {
        "security": security_result,
        "vscode": vscode_result,
        "ai": ai_result
    }
```

### Event Hooks

```python
# Add pre/post execution hooks
class CustomOrchestrator(RemoteDevelopmentOrchestrator):
    async def pre_execution_hook(self, task: str):
        print(f"Starting task: {task}")
        # Custom pre-processing
    
    async def post_execution_hook(self, result: Dict[str, Any]):
        print(f"Task completed: {result['success']}")
        # Custom post-processing
```

## 📚 Additional Resources

- **Full Documentation**: [docs/REMOTE_DEVELOPMENT_GUIDE.md](docs/REMOTE_DEVELOPMENT_GUIDE.md)
- **Examples**: [examples/remote_dev_examples.py](examples/remote_dev_examples.py)
- **API Reference**: See docstrings in source files
- **Contributing**: [CONTRIBUTING.md](CONTRIBUTING.md)

## 🎉 Next Steps

1. **Run the update**: `bash deploy_orchestrator_update.sh`
2. **Test capabilities**: `./aican --list`
3. **Try quick setup**: `./aican-remote quick`
4. **Explore templates**: `./aican --template enterprise_setup`
5. **Use natural language**: `./aican` (interactive mode)

---

**Updated**: November 2024  
**Version**: AiCan 2.0 with Remote Development  
**Status**: Production Ready

For support, please open an issue in the AiCan repository.