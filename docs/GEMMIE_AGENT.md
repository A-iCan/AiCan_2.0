# Gemmie Agent - Gemini CLI Expert Orchestrator

## Overview

The **Gemmie Agent** is a specialized orchestrator designed to be launched with Google's Gemini CLI, providing expert assistance and agent coordination within the Gemini CLI environment. It serves as the intelligent interface between users and the AiCan agent ecosystem.

## Features

### 🔮 Core Capabilities
- **Gemini CLI Orchestration**: Expert-level assistance tailored for Gemini CLI workflows
- **Agent Coordination**: Seamlessly delegates tasks to Tu Agent (orchestrator) and Code Agent (development)
- **Task Decomposition**: Intelligently breaks down complex requests into manageable components
- **CLI Context Awareness**: Understands and adapts to the Gemini CLI environment
- **Real-time Assistance**: Provides immediate help and guidance for CLI operations

### 🤖 Sub-Agent Integration
- **Tu Agent Integration**: Leverages the master orchestrator for complex multi-agent workflows
- **Code Agent Integration**: Utilizes the consolidated code agent for development tasks
- **Session Management**: Maintains context and history across CLI sessions
- **Performance Monitoring**: Tracks task completion and success rates

### 🚀 CLI Integration
- **Auto-Launch**: Can be configured to launch automatically when Gemini CLI starts
- **Interactive Mode**: Provides ongoing assistance throughout CLI sessions
- **Command Execution**: Handles specific commands and provides contextual responses
- **Configuration Management**: Flexible configuration system for customization

## Installation & Setup

### Prerequisites
- Python 3.8+
- AiCan 2.0 system installed
- Gemini CLI (for full integration)

### Installation
```bash
# Install AiCan dependencies
cd /path/to/AiCan_2.0
make install

# Verify Gemmie Agent installation
python -c "from aican.agents.registry import create_agent; agent = create_agent('gemmie'); print('✅ Gemmie Agent ready!')"
```

## Usage

### 1. Via CLI Launcher (Recommended)

```bash
# Interactive mode - full CLI integration
python scripts/gemini_cli_launcher.py

# Execute specific command
python scripts/gemini_cli_launcher.py --command "Help me write a Python script"

# With custom configuration
python scripts/gemini_cli_launcher.py --config /path/to/config.json

# Verbose mode for debugging
python scripts/gemini_cli_launcher.py --verbose
```

### 2. Via Agent Registry

```python
from aican.agents.registry import create_agent
from aican.state.models import AiCanAgentState

# Create Gemmie Agent
gemmie = create_agent('gemmie')

# Execute task
state = AiCanAgentState({
    'messages': [{'content': 'Help me with Python development', 'role': 'user'}],
    'session_id': 'my_session'
})

result = await gemmie.execute(state)
print(result['response'])
```

### 3. Direct Factory Creation

```python
from aican.agents.gemini_cli_agent import create_gemmie_agent

# Create with CLI context
cli_context = {
    "session_id": "gemini_session_123",
    "user": "developer",
    "working_directory": "/projects/my_app"
}

gemmie = create_gemmie_agent(cli_context)
await gemmie.initialize_sub_agents()
```

## Configuration

### Default Configuration
The Gemmie Agent uses `config/gemini_cli_config.json` for configuration:

```json
{
  "gemmie_agent": {
    "auto_launch": true,
    "integration_mode": "full",
    "enable_sub_agents": true,
    "verbose_mode": true
  },
  "gemini_cli": {
    "shell_integration": true,
    "context_awareness": true,
    "session_timeout": 3600
  },
  "agent_capabilities": {
    "code_assistance": true,
    "orchestration": true,
    "task_planning": true,
    "optimization": true
  }
}
```

### Environment Variables
- `GEMINI_CLI_CONFIG`: Path to custom configuration file
- `GEMMIE_VERBOSE`: Enable verbose logging (true/false)
- `GEMMIE_AUTO_INIT`: Auto-initialize sub-agents (true/false)

## Architecture

### Class Hierarchy
```
BaseSpecializedAgent
└── GemmieAgent
    ├── Tu Agent (Orchestration)
    ├── Code Agent (Development)
    └── Gemini Tools (CLI Integration)
```

### Task Flow
1. **Input Analysis**: Categorizes incoming requests (code, orchestration, CLI-specific, general)
2. **Agent Selection**: Routes tasks to appropriate sub-agents or handles directly
3. **Execution**: Processes tasks with context awareness and error handling
4. **Response Generation**: Provides structured, helpful responses
5. **Session Tracking**: Maintains history and performance metrics

## Examples

### Code Assistance
```bash
python scripts/gemini_cli_launcher.py --command "Create a Python function to parse JSON files"
```

**Expected Output:**
```
🤖 Gemmie Agent (Code Specialist)

I'll help you create a Python function for parsing JSON files...
[Detailed code solution with explanations]

*Powered by AiCan Code Agent integration*
```

### Workflow Orchestration
```bash
python scripts/gemini_cli_launcher.py --command "Coordinate a deployment workflow for my web app"
```

**Expected Output:**
```
🚀 Gemmie Agent (Orchestration Specialist)

✅ Orchestration Completed Successfully

Workflow: Web App Deployment
Duration: 12.5s
Success Rate: 95.0%

*Powered by AiCan Tu Agent orchestration*
```

### Gemini CLI Help
```bash
python scripts/gemini_cli_launcher.py --command "What can you help me with?"
```

**Expected Output:**
```
🔮 Gemmie Agent (Gemini CLI Expert)

Current CLI Session: gemini_cli_1234
Available Tools: code_generation, conversation, file_analysis, project_understanding

Gemmie Agent Help

I'm your expert assistant for the Gemini CLI environment. I can help you with:

🔧 Development Tasks
• Code generation and review
• Project analysis and optimization
• Testing and debugging assistance

🚀 Orchestration & Workflows
• Multi-agent coordination
• Task decomposition and planning
• Workflow optimization

💡 Gemini CLI Integration
• Context-aware assistance
• Tool integration guidance
• Performance optimization tips

*Ready to assist with your Gemini CLI workflow! 🚀*
```

## API Reference

### Main Classes

#### GemmieAgent
```python
class GemmieAgent(BaseSpecializedAgent):
    def __init__(self, agent_id: str, llm_model=None, gemini_cli_context: Dict = None)
    async def execute(self, state: AiCanAgentState) -> Dict[str, Any]
    async def initialize_sub_agents(self) -> None
    async def get_session_summary(self) -> Dict[str, Any]
```

#### GeminiCLILauncher
```python
class GeminiCLILauncher:
    def __init__(self, config_path: str = None)
    async def launch(self) -> bool
    async def interactive_mode(self) -> None
    async def run_with_gemini_cli(self, command: str = None) -> None
```

### Factory Functions

```python
def create_gemmie_agent(gemini_cli_context: Dict = None) -> GemmieAgent
async def launch_gemmie_for_cli() -> GemmieAgent
```

## Testing

### Run Test Suite
```bash
cd /path/to/AiCan_2.0
python tests/test_gemmie_agent.py
```

### Expected Output
```
🔮 Gemmie Agent Test Suite
==================================================
✅ All basic functionality tests passed!
✅ CLI launcher tests passed!
✅ Agent integration tests completed!

📊 Test Summary: 3/3 tests passed
🎉 All tests passed! Gemmie Agent is ready for Gemini CLI integration.
```

### Manual Testing
```bash
# Test basic functionality
python -c "from aican.agents.registry import create_agent; print('✅ Gemmie Agent available')"

# Test CLI launcher
python scripts/gemini_cli_launcher.py --help

# Test specific command
python scripts/gemini_cli_launcher.py --command "Hello Gemmie!"
```

## Integration with Gemini CLI

### Automatic Launch
To integrate Gemmie Agent with Gemini CLI for automatic launch:

1. **Shell Integration**: Add to your shell profile (`.bashrc`, `.zshrc`):
```bash
# Auto-launch Gemmie with Gemini CLI
alias gemini='cd /path/to/AiCan_2.0 && PYTHONPATH=. python scripts/gemini_cli_launcher.py'
```

2. **CLI Wrapper**: Create a wrapper script that launches both Gemini CLI and Gemmie:
```bash
#!/bin/bash
# Launch Gemmie Agent alongside Gemini CLI
cd /path/to/AiCan_2.0
PYTHONPATH=. python scripts/gemini_cli_launcher.py "$@" &
gemini-cli "$@"
```

3. **Configuration**: Ensure `auto_launch: true` in `config/gemini_cli_config.json`

### Gemini CLI Commands
When integrated, Gemmie provides enhanced capabilities for Gemini CLI:

- **Code assistance**: "Help me optimize this Python script"
- **Workflow coordination**: "Set up a CI/CD pipeline"
- **Project analysis**: "Analyze my codebase for improvements"
- **Real-time guidance**: "What's the best practice for this task?"

## Troubleshooting

### Common Issues

#### 1. Import Errors
```bash
# Solution: Ensure PYTHONPATH includes AiCan root
export PYTHONPATH=/path/to/AiCan_2.0:$PYTHONPATH
```

#### 2. Sub-agent Initialization Failures
```
⚠️ Gemmie Agent: Warning - Failed to initialize sub-agents
```
**Solution**: This is expected if Tu/Code agents have unmet dependencies. Gemmie will continue with reduced functionality.

#### 3. Configuration Not Found
```bash
# Create default config
mkdir -p config
cp scripts/default_gemini_cli_config.json config/gemini_cli_config.json
```

### Debug Mode
```bash
# Enable verbose logging
python scripts/gemini_cli_launcher.py --verbose --command "debug test"
```

### Performance Optimization
- **Session Persistence**: Enable in config for faster subsequent launches
- **Sub-agent Caching**: Pre-initialize agents for better response times
- **Resource Limits**: Configure memory and timeout limits in config

## Contributing

### Development Setup
```bash
# Install development dependencies
make install

# Run tests
python tests/test_gemmie_agent.py

# Lint code
make lint

# Format code
make format
```

### Adding New Capabilities
1. Extend `_define_capabilities()` method
2. Add corresponding handler methods
3. Update configuration schema
4. Add tests for new functionality

### Integration Examples
See `examples/` directory for additional integration patterns and use cases.

## License

This project is part of the AiCan 2.0 system. See [LICENSE](../LICENSE) for details.

## Support

For issues, questions, or contributions:
- **Issues**: [GitHub Issues](https://github.com/teano-uTTu-9788/AiCan_2.0/issues)
- **Documentation**: [AiCan Documentation](../docs/)
- **Examples**: [Examples Directory](../examples/)

---

**🔮 Gemmie Agent - Your Expert Guide in the Gemini CLI Universe!**