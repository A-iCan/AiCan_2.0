# Shell Integration Enhancement Documentation

## Overview

This enhancement adds advanced shell integration capabilities to the AiCan 2.0 tool system to improve command detection, security analysis, and user experience.

## Features Added

### 1. Enhanced Command Detection (`shell_integration.py`)

- **Shell Environment Detection**: Automatically detects shell type (bash, zsh, PowerShell, etc.)
- **Command Analysis**: Deep analysis of command lines including:
  - Security assessment (safe, low_risk, medium_risk, high_risk, dangerous)
  - Pattern detection (pipes, redirections, background processes, etc.)
  - Command availability checking
  - Missing command detection with suggestions
- **Shell-Aware Features**:
  - Builtin command recognition
  - Alias detection and expansion
  - Function detection
  - PATH scanning for available executables

### 2. Enhanced Security Checker (`sandboxed_executor.py`)

- **Improved Security Assessment**: Uses shell integration for more accurate security analysis
- **Command Suggestions**: Provides helpful suggestions for missing or failed commands
- **Pattern-Based Warnings**: Detects dangerous patterns like `rm -rf`, pipe-to-shell, etc.
- **Contextual Error Messages**: Better error reporting with suggested alternatives

### 3. Enhanced CLI Tool (`enhanced-agent-cli.py`)

- **Command Analysis**: `analyze <command>` - Analyze command security and availability
- **Safe Execution**: `execute <command>` - Execute commands safely in sandbox mode
- **Command Completion**: `complete <partial>` - Get command completions and suggestions
- **Command Help**: `help-cmd <command>` - Get help information for commands
- **Shell Environment Info**: `shell-env` - Display shell environment details

## Usage Examples

### Command Analysis
```bash
python scripts/enhanced-agent-cli.py analyze "ls -la | grep test"
```

### Safe Command Execution
```bash
python scripts/enhanced-agent-cli.py execute "echo hello world" --mode sandbox
```

### Command Completion
```bash
python scripts/enhanced-agent-cli.py complete "git"
```

### Shell Environment Info
```bash
python scripts/enhanced-agent-cli.py shell-env
```

## Security Improvements

### Enhanced Security Levels
- **Safe**: Built-in commands, read-only operations
- **Low Risk**: Common utilities with minimal side effects
- **Medium Risk**: Commands that may modify system state
- **High Risk**: Commands that can affect system configuration
- **Dangerous**: Commands that can cause data loss or security issues

### Pattern Detection
- Pipe operations (`|`)
- Output redirection (`>`, `>>`)
- Background processes (`&`)
- Command substitution (`$(...)`, `` `...` ``)
- Variable expansion (`${...}`, `$VAR`)
- Glob patterns (`*`, `?`, `[...]`)

### Command Validation
- Forbidden command detection
- Security level enforcement
- Missing command warnings
- Alternative command suggestions

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                Enhanced CLI Tool                        │
├─────────────────────────────────────────────────────────┤
│  ┌─────────────────┐  ┌─────────────────────────────────┐│
│  │ Shell           │  │ Sandboxed Tool System           ││
│  │ Integration     │  │                                 ││
│  │                 │  │ ┌─────────────────────────────┐ ││
│  │ ┌─────────────┐ │  │ │ Enhanced Security Checker   │ ││
│  │ │ Command     │ │  │ └─────────────────────────────┘ ││
│  │ │ Detector    │ │  │ ┌─────────────────────────────┐ ││
│  │ └─────────────┘ │  │ │ Sandboxed Executor          │ ││
│  │ ┌─────────────┐ │  │ └─────────────────────────────┘ ││
│  │ │ Shell Env   │ │  │ ┌─────────────────────────────┐ ││
│  │ │ Analyzer    │ │  │ │ Sandbox Manager             │ ││
│  │ └─────────────┘ │  │ └─────────────────────────────┘ ││
│  └─────────────────┘  └─────────────────────────────────┘│
└─────────────────────────────────────────────────────────┘
```

## Testing

### Running Tests
```bash
# Basic smoke tests
python tests/test_shell_integration.py

# Full test suite (if pytest is available)
pytest tests/test_shell_integration.py -v

# Individual component testing
python -c "from aican.tools.shell_integration import create_shell_integration; print('✅ Import successful')"
```

### Test Coverage
- Shell environment detection
- Command analysis and security assessment
- Security checker enhancement
- Sandboxed execution with shell integration
- CLI tool functionality
- Performance testing

## Integration Points

### Existing Tool System
- Enhanced `SecurityChecker` in `sandboxed_executor.py`
- Improved command validation and error reporting
- Better integration with existing tool registry

### Agent CLI
- Backward compatible with existing CLI commands
- Additional shell-aware commands
- Enhanced interactive mode

### Workflow System
- Tool execution benefits from improved command detection
- Better error reporting in workflows
- Enhanced security validation

## Configuration

### Environment Variables
- `SHELL`: Detected automatically, but can be overridden
- `PATH`: Used for command discovery
- Shell-specific variables are automatically detected

### Security Settings
- Dangerous command lists can be customized
- Security levels can be adjusted per tool
- Approval requirements can be configured

## Performance

### Optimization Features
- Lazy shell environment detection
- Cached command availability
- Efficient pattern matching
- Minimal overhead for simple commands

### Benchmarks
- Environment detection: < 5 seconds
- Command analysis: < 0.5 seconds per command
- Execution overhead: < 100ms

## Future Enhancements

### Planned Features
- Command history integration
- Smart command suggestion based on context
- Shell-specific optimizations
- Integration with external command databases

### Extensibility
- Plugin system for custom command analyzers
- Configurable security policies
- Custom shell type support

## Troubleshooting

### Common Issues
1. **Shell not detected**: Ensure `SHELL` environment variable is set
2. **Commands not found**: Check `PATH` and permissions
3. **Security warnings**: Review command patterns and security levels
4. **Performance issues**: Check system load and disk I/O

### Debug Mode
Enable debug logging to see detailed shell integration information:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```