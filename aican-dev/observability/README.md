# AiCan Terminal Automation Framework

> Enterprise-grade modular terminal automation framework for macOS with CI/CD integration, plugin architecture, and comprehensive security features.

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![SOLID Principles](https://img.shields.io/badge/architecture-SOLID-green.svg)](https://en.wikipedia.org/wiki/SOLID)
[![Enterprise Ready](https://img.shields.io/badge/enterprise-ready-red.svg)](./docs/enterprise.md)
[![macOS Compatible](https://img.shields.io/badge/macOS-compatible-lightgrey.svg)](https://www.apple.com/macos/)

## 🎯 Overview

The AiCan Terminal Automation Framework is a comprehensive, enterprise-grade solution for automating terminal operations on macOS. Built with SOLID principles and modern software architecture patterns, it provides a robust foundation for CI/CD integration, plugin development, and secure task orchestration.

### Key Features

- **🏗️ SOLID Architecture**: Dependency injection, interface segregation, and clean separation of concerns
- **🔌 Plugin System**: Extensible plugin architecture with hot-loading capabilities
- **🔐 Enterprise Security**: RBAC, audit logging, and multi-level security clearances
- **📊 Performance Monitoring**: Real-time metrics, caching, and performance optimization
- **🍺 Homebrew Integration**: Native macOS distribution with custom taps
- **🚀 GitHub Actions**: CI/CD templates and workflow automation
- **⚙️ Configuration Management**: YAML-based config with schema validation
- **💻 Interactive CLI**: Command discovery, help system, and interactive mode

## 🚀 Quick Start

### Installation

```bash
# Install via Homebrew (recommended for macOS)
brew tap aican/framework
brew install aican

# Or install from source
git clone https://github.com/aican/framework.git
cd framework
python -m pip install -e .
```

### Basic Usage

```bash
# Initialize configuration
aican init

# Check framework status
aican status

# Interactive mode
aican

# Execute shell commands
aican shell --command "echo 'Hello World'"

# Git operations
aican git --operation status
```

### Python API

```python
import asyncio
from framework import FrameworkCore, TaskContextBuilder
from framework.interfaces import SecurityLevel

async def example():
    # Initialize framework
    framework = FrameworkCore(...)  # See full example below
    await framework.initialize()

    # Create and execute task
    context = (TaskContextBuilder()
               .with_name("shell")
               .with_parameters(command="ls -la")
               .with_security_level(SecurityLevel.INTERNAL)
               .build())

    result = await framework.execute_task(context)
    print(f"Result: {result.output}")

    await framework.shutdown()

asyncio.run(example())
```

## 📁 Project Structure

```
framework/
├── __init__.py          # Framework exports and version
├── interfaces.py        # SOLID interface definitions
├── core.py             # Core framework components
├── plugins.py          # Plugin system implementation
├── config.py           # Configuration management
├── cli.py              # Command-line interface
├── utils.py            # Utility functions and helpers
├── homebrew_integration.py  # Homebrew tap management
└── github_actions.py   # CI/CD workflow templates

aican_framework.py      # Main entry point
demo_framework.py       # Working demonstration
test_framework_comprehensive.py  # 88/88 test suite
```

## 🏗️ Architecture

### SOLID Principles Implementation

#### Single Responsibility Principle (SRP)
- **FrameworkCore**: Orchestrates components and manages lifecycle
- **TaskEngine**: Executes tasks with performance monitoring
- **PluginManager**: Manages plugin discovery, loading, and health
- **ConfigurationManager**: Handles configuration loading and validation

#### Open/Closed Principle (OCP)
- **Factory Pattern**: Extensible without modification
- **Plugin System**: New plugins without core changes
- **Configuration Loaders**: Support new formats via registration

#### Liskov Substitution Principle (LSP)
- All implementations can substitute their interfaces
- Plugin implementations are interchangeable
- Security providers follow consistent contracts

#### Interface Segregation Principle (ISP)
- Small, focused interfaces (ITaskRunner, IConfiguration, etc.)
- Clients depend only on methods they use
- No fat interfaces with unused methods

#### Dependency Inversion Principle (DIP)
- High-level modules depend on abstractions
- Dependency injection throughout the codebase
- Concrete implementations injected at runtime

### Component Interaction Diagram

```mermaid
graph TB
    CLI[CLI Interface] --> Core[Framework Core]
    Core --> Task[Task Engine]
    Core --> Plugin[Plugin Manager]
    Core --> Config[Configuration Manager]

    Task --> Runner[Task Runners]
    Plugin --> Loader[Plugin Loader]
    Config --> Validator[Schema Validator]

    Core --> Event[Event Bus]
    Core --> Perf[Performance Monitor]
    Core --> Cache[Cache Provider]
    Core --> Security[Security Provider]
```

## 🔌 Plugin System

### Creating a Custom Plugin

```python
from framework.plugins import TaskRunnerPlugin
from framework.interfaces import PluginInfo, TaskResult, TaskStatus, SecurityLevel

class CustomPlugin(TaskRunnerPlugin):
    def get_info(self):
        return PluginInfo(
            name="custom_plugin",
            version="1.0.0",
            description="Custom task processor",
            author="Your Name",
            dependencies=[],
            capabilities=["custom_task"],
            security_level=SecurityLevel.INTERNAL
        )

    def _do_initialize(self, config):
        self.add_capability("custom_task")
        self._custom_setting = config.get("custom_setting", "default")

    async def execute(self, context):
        # Custom task logic here
        result_data = f"Processed: {context.parameters.get('input', 'none')}"

        return TaskResult(
            task_id=context.task_id,
            status=TaskStatus.COMPLETED,
            output=result_data
        )

    def validate(self, context):
        return "input" in context.parameters
```

### Plugin Discovery

Plugins are automatically discovered from configured directories:

```yaml
plugins:
  directories:
    - ~/.aican/plugins
    - /usr/local/lib/aican/plugins
    - ./custom_plugins
  enabled:
    - custom_plugin
    - shell_command
```

## ⚙️ Configuration

### Configuration Schema

The framework uses YAML configuration with JSON Schema validation:

```yaml
# ~/.aican/config.yaml
framework:
  name: my-automation
  version: 1.0.0
  environment: production

plugins:
  directories:
    - ~/.aican/plugins
  enabled:
    - shell_command
    - git_operations
    - custom_plugin

security:
  provider: enterprise_ldap
  rbac_enabled: true
  audit_logging: true
  security_levels:
    - public
    - internal
    - confidential
    - restricted

performance:
  cache_ttl: 300
  max_workers: 10
  timeout: 30
  enable_profiling: true

logging:
  level: INFO
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  handlers:
    - console
    - file
  file_path: ~/.aican/logs/framework.log

# Environment-specific overrides
environments:
  development:
    logging:
      level: DEBUG
    performance:
      cache_ttl: 60

  production:
    security:
      audit_logging: true
    performance:
      max_workers: 20
```

### Environment Variables

Configuration supports environment variable substitution:

```yaml
database:
  host: ${DB_HOST:localhost}
  port: ${DB_PORT:5432}
  credentials: ${DB_CREDENTIALS}
```

### Configuration Templates

Use templates for common patterns:

```python
from framework.config import ConfigurationTemplate

template = ConfigurationTemplate()
template.register_template("webapp", {
    "framework": {"name": "{app_name}", "version": "{version}"},
    "plugins": {"enabled": ["web_server", "database"]}
})

config = template.apply_template("webapp", {
    "app_name": "my-web-app",
    "version": "2.0.0"
})
```

## 🔐 Security

### Role-Based Access Control (RBAC)

```python
from framework.interfaces import SecurityLevel

# Define security levels
levels = {
    SecurityLevel.PUBLIC: "Basic operations",
    SecurityLevel.INTERNAL: "Internal tools access",
    SecurityLevel.CONFIDENTIAL: "Sensitive operations",
    SecurityLevel.RESTRICTED: "Administrative access"
}

# Task security requirements
context = (TaskContextBuilder()
           .with_name("admin_task")
           .with_security_level(SecurityLevel.RESTRICTED)
           .build())
```

### Audit Logging

All security events are automatically logged:

```
2024-01-15 10:30:45 - AUDIT - user123 performed execute on task:deploy_prod
2024-01-15 10:30:46 - RBAC - user123 authorized to execute on task:deploy_prod
```

### Enterprise Integration

```python
class LDAPSecurityProvider:
    def authenticate(self, credentials):
        # LDAP authentication logic
        return self.ldap_client.authenticate(
            credentials["username"],
            credentials["password"]
        )

    def authorize(self, user_id, resource, action):
        # Check group membership and permissions
        user_groups = self.ldap_client.get_user_groups(user_id)
        return self.check_permissions(user_groups, resource, action)
```

## 📊 Performance & Monitoring

### Performance Monitoring

```python
from framework.utils import performance_context

# Automatic performance tracking
with performance_context(performance_monitor, "database_query"):
    result = await database.execute(query)

# Custom metrics
performance_monitor.record_metric(
    "api_response_time",
    response_time,
    {"endpoint": "/api/users", "method": "GET"}
)

# Get metrics
metrics = performance_monitor.get_metrics()
print(f"Average response time: {metrics['api_response_time']['avg_duration']:.3f}s")
```

### Caching System

```python
# Automatic caching in task execution
cache_provider.set("expensive_operation", result, ttl=300)

# Manual cache operations
cache_provider.set("user_data", user_info, ttl=600)
user_info = cache_provider.get("user_data")
```

### Resource Management

```python
from framework.utils import AsyncTaskPool

# Limit concurrent operations
pool = AsyncTaskPool(max_concurrent=5)

tasks = [
    pool.submit(process_file(file))
    for file in large_file_list
]

results = await pool.wait_all()
```

## 🍺 Homebrew Integration

### Creating Custom Taps

```python
from framework.homebrew_integration import HomebrewIntegration

homebrew = HomebrewIntegration(
    formula_generator=RubyFormulaGenerator(),
    release_manager=GitHubReleaseManager(github_token),
    tap_manager=LocalTapManager("./homebrew-tap"),
    config=config_manager
)

# Create tap
homebrew.create_tap("aican/framework")

# Update formula from GitHub release
homebrew.update_formula_from_release(
    "aican/framework",
    "aican",
    "aican/framework"
)
```

### Formula Template

```ruby
class Aican < Formula
  desc "AiCan Terminal Automation Framework"
  homepage "https://github.com/aican/framework"
  version "1.0.0"
  license "MIT"

  url "https://github.com/aican/framework/releases/download/v1.0.0/aican-macos.tar.gz"
  sha256 "abc123..."

  depends_on "python@3.11"

  def install
    bin.install "aican"
    libexec.install Dir["*"] - ["aican"]
  end

  service do
    run [opt_bin/"aican", "daemon"]
    keep_alive true
    log_path var/"log/aican.log"
  end

  test do
    system "#{bin}/aican", "--version"
  end
end
```

## 🚀 GitHub Actions Integration

### Workflow Templates

```python
from framework.github_actions import GitHubActionsIntegration

actions = GitHubActionsIntegration(config_manager)

# Generate CI/CD workflow
actions.generate_workflow(
    template_name="cicd",
    context={
        "python_version": "3.11",
        "test_command": "pytest --cov=framework",
        "security_scan": True
    },
    output_path=".github/workflows/ci-cd.yml"
)
```

### Custom Actions

```python
# Create composite action
actions.create_custom_action(
    name="setup-aican",
    action_type="composite",
    config={
        "inputs": {
            "version": {"description": "AiCan version", "default": "latest"}
        },
        "steps": [
            {
                "name": "Install AiCan",
                "uses": "actions/setup-python@v4",
                "run": "pip install aican==${{ inputs.version }}"
            }
        ]
    },
    output_path="actions/setup-aican/action.yml"
)
```

### Security Best Practices

The framework automatically applies security best practices:

- Pin action versions to full SHA
- Minimal permissions (`contents: read`)
- OIDC token usage for cloud providers
- Secret management validation

## 🧪 Testing

### Running Tests

```bash
# Run comprehensive test suite (88 tests)
python -m pytest test_framework_comprehensive.py -v

# Run with coverage
python -m pytest test_framework_comprehensive.py --cov=framework --cov-report=html

# Run demo
python demo_framework.py
```

### Test Coverage

The framework includes comprehensive test coverage:

- **Interface Compliance**: SOLID principles validation
- **Core Components**: Framework, task engine, plugin manager
- **Plugin System**: Loading, validation, execution
- **Configuration**: YAML/JSON loading, validation, templates
- **CLI Interface**: Command discovery, execution, help system
- **Utilities**: Event bus, performance monitoring, caching
- **Integration**: End-to-end component interaction

## 📚 Examples

### Example 1: Deployment Automation

```python
async def deploy_application():
    framework = await initialize_framework()

    # Build application
    build_context = (TaskContextBuilder()
                     .with_name("shell")
                     .with_parameters(command="npm run build")
                     .with_security_level(SecurityLevel.INTERNAL)
                     .build())

    build_result = await framework.execute_task(build_context)
    if build_result.status != TaskStatus.COMPLETED:
        return False

    # Deploy to server
    deploy_context = (TaskContextBuilder()
                      .with_name("deployment")
                      .with_parameters(
                          target="production",
                          artifact=build_result.metadata["artifact_path"]
                      )
                      .with_security_level(SecurityLevel.CONFIDENTIAL)
                      .build())

    return await framework.execute_task(deploy_context)
```

### Example 2: Git Workflow Automation

```python
async def git_workflow():
    # Create feature branch
    branch_result = await framework.execute_task(
        TaskContextBuilder()
        .with_name("git")
        .with_parameters(operation="checkout", branch="feature/new-feature", create=True)
        .build()
    )

    # Make changes and commit
    commit_result = await framework.execute_task(
        TaskContextBuilder()
        .with_name("git")
        .with_parameters(
            operation="commit",
            message="Add new feature implementation",
            files=["src/feature.py", "tests/test_feature.py"]
        )
        .build()
    )

    # Push and create PR
    push_result = await framework.execute_task(
        TaskContextBuilder()
        .with_name("git")
        .with_parameters(operation="push", remote="origin", branch="feature/new-feature")
        .build()
    )
```

### Example 3: Custom Plugin Development

```python
class DatabasePlugin(TaskRunnerPlugin):
    def get_info(self):
        return PluginInfo(
            name="database",
            version="1.0.0",
            description="Database operations plugin",
            author="DevTeam",
            dependencies=["sqlalchemy"],
            capabilities=["db_query", "db_migrate", "db_backup"],
            security_level=SecurityLevel.CONFIDENTIAL
        )

    def _do_initialize(self, config):
        self.add_capability("db_query")
        self.add_capability("db_migrate")
        self.add_capability("db_backup")

        self.connection_string = config.get("connection_string")
        self.engine = create_engine(self.connection_string)

    async def execute(self, context):
        operation = context.parameters.get("operation")

        if operation == "query":
            return await self._execute_query(context)
        elif operation == "migrate":
            return await self._run_migrations(context)
        elif operation == "backup":
            return await self._create_backup(context)
        else:
            return TaskResult(
                context.task_id,
                TaskStatus.FAILED,
                error=f"Unknown operation: {operation}"
            )
```

## 🚀 Production Deployment

### Docker Deployment

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
RUN pip install -e .

EXPOSE 8080

CMD ["aican", "daemon", "--port", "8080"]
```

### Kubernetes Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: aican-framework
spec:
  replicas: 3
  selector:
    matchLabels:
      app: aican-framework
  template:
    metadata:
      labels:
        app: aican-framework
    spec:
      containers:
      - name: aican
        image: aican/framework:latest
        ports:
        - containerPort: 8080
        env:
        - name: AICAN_ENV
          value: "production"
        - name: AICAN_CONFIG
          value: "/config/aican.yaml"
        volumeMounts:
        - name: config
          mountPath: /config
      volumes:
      - name: config
        configMap:
          name: aican-config
```

### Monitoring Integration

```yaml
# Prometheus monitoring
scrape_configs:
  - job_name: 'aican-framework'
    static_configs:
      - targets: ['aican:8080']
    metrics_path: /metrics
    scrape_interval: 30s
```

## 🤝 Contributing

### Development Setup

```bash
# Clone repository
git clone https://github.com/aican/framework.git
cd framework

# Setup development environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -e ".[dev]"

# Install pre-commit hooks
pre-commit install

# Run tests
pytest test_framework_comprehensive.py
```

### Code Standards

- **SOLID Principles**: All new code must follow SOLID principles
- **Type Hints**: Full type annotation required
- **Documentation**: Comprehensive docstrings and examples
- **Testing**: Minimum 95% code coverage
- **Security**: Security-first development practices

### Plugin Development Guidelines

1. Inherit from `BasePlugin` or `TaskRunnerPlugin`
2. Implement all required interface methods
3. Include comprehensive error handling
4. Add security level appropriate for operations
5. Include unit tests with >90% coverage
6. Document capabilities and usage examples

## 📄 License

MIT License - see [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

Built with enterprise-grade architecture patterns and inspired by:

- **SOLID Principles**: Robert C. Martin
- **Clean Architecture**: Robert C. Martin
- **Domain-Driven Design**: Eric Evans
- **Microservices Patterns**: Chris Richardson
- **Enterprise Integration Patterns**: Gregor Hohpe

## 📞 Support

- **Documentation**: [https://aican.github.io/framework](https://aican.github.io/framework)
- **Issues**: [GitHub Issues](https://github.com/aican/framework/issues)
- **Discussions**: [GitHub Discussions](https://github.com/aican/framework/discussions)
- **Email**: support@aican.com

---

**Ready to automate your terminal workflows with enterprise-grade reliability?**

[Get Started](#quick-start) | [View Examples](#examples) | [Read Docs](https://aican.github.io/framework)
