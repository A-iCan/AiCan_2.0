# 👨‍💻 AiCan 2.0 Developer Guide

## 🚀 **Complete Development Guide**

Comprehensive guide for developers building with, extending, and integrating AiCan 2.0 system components.

---

## 🎯 **Quick Start for Developers**

### 🛠️ **Prerequisites**
```bash
# Required software
- Python 3.9+
- Node.js 16+
- Git
- Docker (optional)

# Required API keys
- OpenAI API Key
- Notion API Token
- Claude API Key (optional)
```

### ⚡ **5-Minute Setup**
```bash
# 1. Clone and setup
git clone https://github.com/your-org/aican-2.0.git
cd aican-2.0
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
# Edit .env with your API keys

# 4. Verify installation
python system_health_monitor.py

# 5. Run first workflow
python deploy_real_notion_integration.py
```

### 🎯 **Hello World Example**
```python
from aican.agents.tu_notion_agent import create_tu_agent
import asyncio

async def hello_aican():
    """Your first AiCan 2.0 workflow"""
    tu = create_tu_agent()
    
    result = await tu.execute(
        request="Create a simple todo app with Python Flask",
        workflow_type="comprehensive_development"
    )
    
    print(f"✅ Workflow completed with {result.confidence_score:.0%} confidence")
    print(f"📄 Documentation: {result.notion_documentation}")
    return result

# Run the example
if __name__ == "__main__":
    asyncio.run(hello_aican())
```

---

## 🏗️ **Architecture Deep Dive**

### 🔧 **Core Components**

#### **1. Tu Agent (Master Orchestrator)**
```python
# aican/agents/tu_notion_agent.py
class TuAgent:
    """Master orchestrator with 16 specialized capabilities"""
    
    def __init__(self):
        self.capabilities = [
            "multi_agent_coordination",
            "workflow_management", 
            "task_decomposition",
            "real_time_documentation"
        ]
    
    async def execute(self, request: str, workflow_type: str) -> WorkflowResult:
        """Main execution method with intelligent coordination"""
        pass
```

#### **1.1. TypeScript Agent Twin**
```typescript
// ts-llm-notion-agent/src/agent.ts
export class TerminalAgent {
    /**
     * TypeScript twin with OpenAI tool-calling, Langfuse tracing, and Notion sync
     * Provides safe shell/Kubernetes/GCloud/Git/Terraform operations
     */
    
    async run(opts?: { 
        requireConfirm?: boolean; 
        goal?: string; 
        repo?: string | null 
    }): Promise<{ messages: any[]; sessionDir: string | null; traceId: string | null }>
}
```

Quick setup:
```bash
cd ts-llm-notion-agent
npm install
npm run repl        # Interactive terminal agent
npm run chat "help" # Single chat interaction
```

#### **2. Workflow Engine**
```python
# comprehensive_notion_workflow.py
class ComprehensiveNotionWorkflow:
    """Advanced workflow execution with 7 template types"""
    
    WORKFLOW_TEMPLATES = {
        "8_phase_workflow": EightPhaseWorkflow,
        "enterprise_remote_dev": EnterpriseRemoteDevWorkflow,
        "comprehensive_development": ComprehensiveDevelopmentWorkflow
    }
    
    async def execute_workflow_from_notion(self, workflow_type: str, request: str):
        """Execute workflow with real Notion integration"""
        pass
```

#### **3. Performance Engine**
```python
# performance_optimization_engine.py
class PerformanceOptimizer:
    """Advanced performance monitoring and optimization"""
    
    async def start_performance_optimization(self):
        """Start comprehensive performance monitoring"""
        pass
```

### 📊 **Data Flow Architecture**
```
User Request
    ↓
Tu Agent (Orchestrator)
    ↓
Workflow Selection & Planning
    ↓
Multi-Agent Coordination
    ↓
┌─────────────┬─────────────┬─────────────┐
│ Code Agent  │ Doc Agent   │ Test Agent  │
└─────────────┴─────────────┴─────────────┘
    ↓
Notion Documentation Sync
    ↓
Performance Monitoring
    ↓
Result & Metrics
```

---

## 🔧 **Development Environment Setup**

### 🐳 **Docker Development**
```dockerfile
# Dockerfile.dev
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["python", "aican_development_server.py"]
```

```yaml
# docker-compose.dev.yml
version: '3.8'
services:
  aican-dev:
    build:
      context: .
      dockerfile: Dockerfile.dev
    ports:
      - "8000:8000"
    volumes:
      - .:/app
    environment:
      - ENVIRONMENT=development
      - DEBUG=true
    env_file:
      - .env
```

### ⚙️ **VS Code Configuration**
```json
// .vscode/settings.json
{
    "python.defaultInterpreter": "./venv/bin/python",
    "python.formatting.provider": "black",
    "python.linting.enabled": true,
    "python.linting.pylintEnabled": true,
    "python.testing.pytestEnabled": true,
    "python.testing.pytestArgs": ["tests/"],
    "files.exclude": {
        "**/__pycache__": true,
        "**/*.pyc": true
    }
}
```

```json
// .vscode/launch.json
{
    "version": "0.2.0",
    "configurations": [
        {
            "name": "Debug Tu Agent",
            "type": "python",
            "request": "launch",
            "program": "${workspaceFolder}/aican/agents/tu_notion_agent.py",
            "args": ["--debug"],
            "console": "integratedTerminal",
            "envFile": "${workspaceFolder}/.env"
        }
    ]
}
```

### 🧪 **Testing Setup**
```python
# tests/conftest.py
import pytest
from aican.agents.tu_notion_agent import create_tu_agent

@pytest.fixture
async def tu_agent():
    """Fixture for Tu Agent testing"""
    agent = create_tu_agent()
    await agent.initialize()
    yield agent
    await agent.cleanup()

@pytest.fixture
def mock_notion_api():
    """Mock Notion API for testing"""
    with patch('notion_api.NotionClient') as mock:
        yield mock
```

```python
# tests/test_tu_agent.py
import pytest
from unittest.mock import AsyncMock, patch

@pytest.mark.asyncio
async def test_tu_agent_workflow_execution(tu_agent):
    """Test basic workflow execution"""
    result = await tu_agent.execute(
        request="Create a simple API",
        workflow_type="comprehensive_development"
    )
    
    assert result.status == "success"
    assert result.confidence_score > 0.8
    assert result.notion_documentation

@pytest.mark.asyncio
async def test_workflow_error_handling(tu_agent):
    """Test error handling in workflows"""
    with patch('aican.workflows.base.BaseWorkflow.execute') as mock_execute:
        mock_execute.side_effect = Exception("Test error")
        
        result = await tu_agent.execute(
            request="Invalid request",
            workflow_type="invalid_workflow"
        )
        
        assert result.status == "failed"
        assert "error" in result.details
```

---

## 🛠️ **Extending AiCan 2.0**

### 🤖 **Creating Custom Agents**
```python
# aican/agents/custom_agent.py
from aican.agents.base_agent import BaseAgent
from typing import Dict, Any, List

class CustomDataAnalysisAgent(BaseAgent):
    """Custom agent for specialized data analysis"""
    
    def __init__(self):
        super().__init__()
        self.name = "DataAnalysisAgent"
        self.capabilities = [
            "statistical_analysis",
            "data_visualization", 
            "predictive_modeling",
            "report_generation"
        ]
    
    async def execute_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute data analysis task"""
        
        # 1. Data preparation
        data = await self._prepare_data(task.get("data_source"))
        
        # 2. Analysis execution
        analysis_results = await self._perform_analysis(
            data, 
            task.get("analysis_type", "descriptive")
        )
        
        # 3. Visualization generation
        visualizations = await self._create_visualizations(
            analysis_results,
            task.get("chart_types", ["line", "bar"])
        )
        
        # 4. Report compilation
        report = await self._generate_report(
            analysis_results,
            visualizations,
            task.get("report_format", "notion")
        )
        
        return {
            "status": "success",
            "analysis_results": analysis_results,
            "visualizations": visualizations,
            "report": report,
            "confidence": self._calculate_confidence(analysis_results)
        }
    
    async def _prepare_data(self, data_source: str) -> pd.DataFrame:
        """Data preparation logic"""
        pass
    
    async def _perform_analysis(self, data: pd.DataFrame, analysis_type: str) -> Dict:
        """Core analysis logic"""
        pass
```

### 📋 **Creating Custom Workflows**
```python
# aican/workflows/custom_ml_workflow.py
from aican.workflows.base_workflow import BaseWorkflow
from dataclasses import dataclass
from typing import List, Dict, Any

@dataclass
class MLWorkflowConfig:
    """Configuration for ML workflow"""
    model_type: str
    dataset_path: str
    target_column: str
    test_size: float = 0.2
    validation_strategy: str = "holdout"

class CustomMLWorkflow(BaseWorkflow):
    """Custom machine learning workflow"""
    
    def __init__(self):
        super().__init__()
        self.name = "Custom ML Pipeline"
        self.phases = [
            "data_exploration",
            "data_preprocessing", 
            "feature_engineering",
            "model_selection",
            "training",
            "evaluation",
            "deployment",
            "monitoring"
        ]
    
    async def execute(self, config: MLWorkflowConfig) -> Dict[str, Any]:
        """Execute complete ML workflow"""
        
        results = {}
        
        for phase in self.phases:
            phase_method = getattr(self, f"_execute_{phase}")
            phase_result = await phase_method(config, results)
            results[phase] = phase_result
            
            # Update progress
            progress = (len([r for r in results.values() if r["status"] == "success"]) / 
                       len(self.phases)) * 100
            await self._update_progress(progress)
        
        return {
            "status": "success" if all(r["status"] == "success" for r in results.values()) else "failed",
            "phases": results,
            "model_performance": results.get("evaluation", {}).get("metrics", {}),
            "deployment_url": results.get("deployment", {}).get("endpoint"),
            "monitoring_dashboard": results.get("monitoring", {}).get("dashboard_url")
        }
    
    async def _execute_data_exploration(self, config: MLWorkflowConfig, context: Dict) -> Dict:
        """Data exploration phase"""
        return {
            "status": "success",
            "dataset_shape": (1000, 25),
            "missing_values": 0.05,
            "target_distribution": {"class_0": 0.6, "class_1": 0.4}
        }
```

### 🔌 **Adding New Integrations**
```python
# aican/integrations/slack_integration.py
from aican.integrations.base_integration import BaseIntegration
import aiohttp
from typing import Dict, Any

class SlackIntegration(BaseIntegration):
    """Slack integration for notifications and collaboration"""
    
    def __init__(self, webhook_url: str, channel: str = "#aican-updates"):
        super().__init__()
        self.webhook_url = webhook_url
        self.channel = channel
        self.name = "Slack Integration"
    
    async def send_workflow_notification(self, workflow_result: Dict[str, Any]) -> bool:
        """Send workflow completion notification to Slack"""
        
        message = {
            "channel": self.channel,
            "username": "AiCan Bot",
            "icon_emoji": ":robot_face:",
            "text": f"🤖 Workflow Completed: {workflow_result['workflow_type']}",
            "attachments": [
                {
                    "color": "good" if workflow_result["status"] == "success" else "danger",
                    "fields": [
                        {
                            "title": "Status",
                            "value": workflow_result["status"].title(),
                            "short": True
                        },
                        {
                            "title": "Confidence",
                            "value": f"{workflow_result['confidence_score']:.0%}",
                            "short": True
                        },
                        {
                            "title": "Duration", 
                            "value": workflow_result.get("duration", "Unknown"),
                            "short": True
                        },
                        {
                            "title": "Documentation",
                            "value": f"<{workflow_result['notion_documentation']}|View in Notion>",
                            "short": True
                        }
                    ]
                }
            ]
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(self.webhook_url, json=message) as response:
                return response.status == 200
```

---

## 📊 **Performance & Monitoring**

### ⚡ **Performance Best Practices**
```python
# Performance optimization techniques
import asyncio
import time
from functools import wraps
from typing import Callable, Any

def performance_monitor(func: Callable) -> Callable:
    """Decorator to monitor function performance"""
    @wraps(func)
    async def wrapper(*args, **kwargs) -> Any:
        start_time = time.time()
        try:
            result = await func(*args, **kwargs)
            execution_time = time.time() - start_time
            
            # Log performance metrics
            print(f"⚡ {func.__name__} executed in {execution_time:.3f}s")
            
            # Store metrics for analysis
            await store_performance_metric(
                function_name=func.__name__,
                execution_time=execution_time,
                success=True
            )
            
            return result
        except Exception as e:
            execution_time = time.time() - start_time
            await store_performance_metric(
                function_name=func.__name__,
                execution_time=execution_time,
                success=False,
                error=str(e)
            )
            raise
    
    return wrapper

# Usage example
@performance_monitor
async def execute_heavy_workflow(workflow_type: str) -> Dict[str, Any]:
    """Heavy workflow with performance monitoring"""
    # Your workflow logic here
    pass
```

### 📈 **Custom Metrics Collection**
```python
# aican/monitoring/custom_metrics.py
from dataclasses import dataclass
from typing import Dict, List, Optional
import asyncio
import json

@dataclass
class CustomMetric:
    """Custom metric definition"""
    name: str
    value: float
    tags: Dict[str, str]
    timestamp: float
    unit: str = "count"

class CustomMetricsCollector:
    """Collect and export custom metrics"""
    
    def __init__(self):
        self.metrics: List[CustomMetric] = []
        self.exporters = []
    
    async def record_metric(self, name: str, value: float, tags: Dict[str, str] = None):
        """Record a custom metric"""
        metric = CustomMetric(
            name=name,
            value=value,
            tags=tags or {},
            timestamp=time.time()
        )
        self.metrics.append(metric)
        
        # Export to configured systems
        for exporter in self.exporters:
            await exporter.export_metric(metric)
    
    def add_exporter(self, exporter):
        """Add metric exporter (Prometheus, DataDog, etc.)"""
        self.exporters.append(exporter)

# Usage in workflows
metrics_collector = CustomMetricsCollector()

async def workflow_with_metrics():
    await metrics_collector.record_metric(
        "workflow.execution.started",
        1,
        tags={"workflow_type": "8_phase_workflow", "user_id": "user123"}
    )
    
    # ... workflow logic ...
    
    await metrics_collector.record_metric(
        "workflow.execution.completed", 
        1,
        tags={"workflow_type": "8_phase_workflow", "success": "true"}
    )
```

---

## 🔒 **Security Best Practices**

### 🛡️ **Secure API Key Management**
```python
# aican/security/credentials.py
import os
from cryptography.fernet import Fernet
from typing import Optional

class SecureCredentialManager:
    """Secure credential management"""
    
    def __init__(self):
        self.encryption_key = self._get_or_create_key()
        self.cipher = Fernet(self.encryption_key)
    
    def _get_or_create_key(self) -> bytes:
        """Get encryption key from environment or create new one"""
        key = os.getenv("AICAN_ENCRYPTION_KEY")
        if not key:
            key = Fernet.generate_key()
            print(f"⚠️  New encryption key generated. Set AICAN_ENCRYPTION_KEY={key.decode()}")
        return key.encode() if isinstance(key, str) else key
    
    def encrypt_credential(self, credential: str) -> str:
        """Encrypt sensitive credential"""
        return self.cipher.encrypt(credential.encode()).decode()
    
    def decrypt_credential(self, encrypted_credential: str) -> str:
        """Decrypt credential for use"""
        return self.cipher.decrypt(encrypted_credential.encode()).decode()
    
    def get_api_key(self, service: str) -> Optional[str]:
        """Securely retrieve API key"""
        encrypted_key = os.getenv(f"{service.upper()}_API_KEY_ENCRYPTED")
        if encrypted_key:
            return self.decrypt_credential(encrypted_key)
        
        # Fallback to plain environment variable (less secure)
        return os.getenv(f"{service.upper()}_API_KEY")

# Usage
credential_manager = SecureCredentialManager()
notion_token = credential_manager.get_api_key("notion")
```

### 🔐 **Input Validation & Sanitization**
```python
# aican/security/validation.py
from pydantic import BaseModel, validator
from typing import Dict, Any, List
import re

class WorkflowRequest(BaseModel):
    """Validated workflow request"""
    workflow_type: str
    request: str
    priority: str = "medium"
    options: Dict[str, Any] = {}
    
    @validator('workflow_type')
    def validate_workflow_type(cls, v):
        allowed_types = [
            "8_phase_workflow",
            "comprehensive_development", 
            "enterprise_remote_dev"
        ]
        if v not in allowed_types:
            raise ValueError(f"Invalid workflow type: {v}")
        return v
    
    @validator('request')
    def validate_request(cls, v):
        # Check for SQL injection patterns
        sql_patterns = [
            r"(\bUNION\b)|(\bSELECT\b)|(\bINSERT\b)|(\bUPDATE\b)|(\bDELETE\b)",
            r"(\bDROP\b)|(\bCREATE\b)|(\bALTER\b)"
        ]
        
        for pattern in sql_patterns:
            if re.search(pattern, v, re.IGNORECASE):
                raise ValueError("Request contains potentially harmful content")
        
        # Length validation
        if len(v) > 10000:
            raise ValueError("Request too long")
        
        return v
    
    @validator('priority')
    def validate_priority(cls, v):
        if v not in ["low", "medium", "high", "critical"]:
            raise ValueError("Invalid priority level")
        return v

# Usage in API endpoints
def validate_workflow_request(request_data: Dict[str, Any]) -> WorkflowRequest:
    """Validate and sanitize workflow request"""
    try:
        return WorkflowRequest(**request_data)
    except ValueError as e:
        raise ValidationError(f"Invalid request: {str(e)}")
```

---

## 🚀 **Deployment Strategies**

### 🐳 **Production Docker Setup**
```dockerfile
# Dockerfile.prod
FROM python:3.9-slim as builder

# Install build dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Production image
FROM python:3.9-slim

# Create non-root user
RUN groupadd -r aican && useradd -r -g aican aican

# Copy application
WORKDIR /app
COPY --from=builder /usr/local/lib/python3.9/site-packages/ /usr/local/lib/python3.9/site-packages/
COPY --chown=aican:aican . .

# Security hardening
RUN chmod -R 755 /app && \
    chown -R aican:aican /app

USER aican

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python health_check.py

CMD ["python", "production_server.py"]
```

### ☸️ **Kubernetes Deployment**
```yaml
# k8s/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: aican-2-0
  labels:
    app: aican-2-0
spec:
  replicas: 3
  selector:
    matchLabels:
      app: aican-2-0
  template:
    metadata:
      labels:
        app: aican-2-0
    spec:
      containers:
      - name: aican
        image: aican/aican-2-0:latest
        ports:
        - containerPort: 8000
        env:
        - name: ENVIRONMENT
          value: "production"
        - name: NOTION_API_TOKEN
          valueFrom:
            secretKeyRef:
              name: aican-secrets
              key: notion-token
        resources:
          requests:
            memory: "512Mi"
            cpu: "250m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: aican-service
spec:
  selector:
    app: aican-2-0
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8000
  type: LoadBalancer
```

### 🔄 **CI/CD Pipeline**
```yaml
# .github/workflows/deploy.yml
name: AiCan 2.0 CI/CD Pipeline

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: [3.9, 3.10, 3.11]
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python ${{ matrix.python-version }}
      uses: actions/setup-python@v3
      with:
        python-version: ${{ matrix.python-version }}
    
    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt
        pip install -r requirements-dev.txt
    
    - name: Run linting
      run: |
        black --check .
        flake8 .
        pylint aican/
    
    - name: Run type checking
      run: mypy aican/
    
    - name: Run tests
      run: |
        pytest tests/ --cov=aican --cov-report=xml
    
    - name: Upload coverage
      uses: codecov/codecov-action@v3
  
  security-scan:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v3
    - name: Run security scan
      run: |
        pip install bandit safety
        bandit -r aican/
        safety check
  
  build-and-deploy:
    needs: [test, security-scan]
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Build Docker image
      run: |
        docker build -f Dockerfile.prod -t aican/aican-2-0:${{ github.sha }} .
        docker tag aican/aican-2-0:${{ github.sha }} aican/aican-2-0:latest
    
    - name: Push to registry
      run: |
        echo ${{ secrets.DOCKER_PASSWORD }} | docker login -u ${{ secrets.DOCKER_USERNAME }} --password-stdin
        docker push aican/aican-2-0:${{ github.sha }}
        docker push aican/aican-2-0:latest
    
    - name: Deploy to production
      run: |
        kubectl set image deployment/aican-2-0 aican=aican/aican-2-0:${{ github.sha }}
        kubectl rollout status deployment/aican-2-0
```

---

## 🛠️ **Development Tools & Utilities**

### 🔧 **Command Line Interface**
```python
# cli/aican_cli.py
import click
import asyncio
from aican.agents.tu_notion_agent import create_tu_agent

@click.group()
def cli():
    """AiCan 2.0 Command Line Interface"""
    pass

@cli.command()
@click.option('--workflow-type', '-w', default='8_phase_workflow', 
              help='Workflow type to execute')
@click.option('--request', '-r', required=True, 
              help='Workflow request description')
@click.option('--notion-docs', is_flag=True, 
              help='Create Notion documentation')
def execute(workflow_type, request, notion_docs):
    """Execute a workflow"""
    async def run_workflow():
        tu = create_tu_agent()
        result = await tu.execute(
            request=request,
            workflow_type=workflow_type,
            options={"create_notion_docs": notion_docs}
        )
        click.echo(f"✅ Workflow completed: {result.confidence_score:.0%} confidence")
        if result.notion_documentation:
            click.echo(f"📄 Documentation: {result.notion_documentation}")
    
    asyncio.run(run_workflow())

@cli.command()
def health():
    """Check system health"""
    from system_health_monitor import SystemHealthMonitor
    
    async def check_health():
        monitor = SystemHealthMonitor()
        health = await monitor.check_comprehensive_health()
        
        if health["overall_health_score"] > 0.9:
            click.echo("🟢 System is healthy")
        else:
            click.echo("🔴 System has issues")
        
        for component, status in health["component_health"].items():
            icon = "✅" if status["status"] == "healthy" else "❌"
            click.echo(f"  {icon} {component}: {status['status']}")
    
    asyncio.run(check_health())

@cli.command()
@click.option('--duration', '-d', default=60, help='Monitoring duration in seconds')
def monitor(duration):
    """Start performance monitoring"""
    from performance_optimization_engine import PerformanceOptimizer
    
    async def start_monitoring():
        optimizer = PerformanceOptimizer()
        click.echo(f"🔍 Starting monitoring for {duration} seconds...")
        await optimizer.start_performance_optimization(duration_seconds=duration)
        click.echo("📊 Monitoring completed")
    
    asyncio.run(start_monitoring())

if __name__ == '__main__':
    cli()
```

### 📊 **Development Dashboard**
```python
# dev_tools/dashboard.py
from flask import Flask, render_template, jsonify
import asyncio
from aican.monitoring.system_health import SystemHealthMonitor

app = Flask(__name__)

@app.route('/')
def dashboard():
    """Main development dashboard"""
    return render_template('dashboard.html')

@app.route('/api/health')
def api_health():
    """Health check API endpoint"""
    async def get_health():
        monitor = SystemHealthMonitor()
        return await monitor.check_comprehensive_health()
    
    health = asyncio.run(get_health())
    return jsonify(health)

@app.route('/api/workflows/recent')
def recent_workflows():
    """Get recent workflow executions"""
    # Mock data for development
    return jsonify({
        "workflows": [
            {
                "id": "exec_123",
                "type": "8_phase_workflow",
                "status": "completed",
                "confidence": 0.95,
                "duration": "42 minutes"
            }
        ]
    })

if __name__ == '__main__':
    app.run(debug=True, port=5000)
```

---

## 📋 **Code Quality & Standards**

### 🎯 **Code Style Guidelines**
```python
# .pylintrc configuration
[MESSAGES CONTROL]
disable=C0111,R0903,R0913,W0613

[FORMAT]
max-line-length=88
indent-string='    '

[VARIABLES]
good-names=i,j,k,ex,Run,_,tu,ai
```

```python
# pyproject.toml
[tool.black]
line-length = 88
target-version = ['py39']
include = '\.pyi?$'

[tool.isort]
profile = "black"
multi_line_output = 3

[tool.mypy]
python_version = "3.9"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true
```

### 🧪 **Test Coverage Requirements**
```python
# pytest.ini
[tool:pytest]
minversion = 6.0
addopts = 
    --cov=aican
    --cov-report=html
    --cov-report=term-missing
    --cov-fail-under=80
testpaths = tests
```

---

## 📚 **Contributing Guidelines**

### 🔄 **Development Workflow**
1. **Fork & Clone**: Fork repository and clone locally
2. **Branch**: Create feature branch (`git checkout -b feature/new-feature`)
3. **Develop**: Implement changes with tests
4. **Test**: Run full test suite (`pytest`)
5. **Lint**: Check code style (`black . && flake8`)
6. **Commit**: Use conventional commits
7. **Push**: Push to feature branch
8. **PR**: Create pull request with description

### 📝 **Commit Message Format**
```
type(scope): description

feat(tu-agent): add new workflow delegation capability
fix(notion): resolve API rate limiting issue
docs(api): update authentication documentation
test(workflow): add integration tests for 8-phase workflow
refactor(performance): optimize memory usage in workflow engine
```

### 🐛 **Bug Report Template**
```markdown
## Bug Description
Brief description of the issue

## Steps to Reproduce
1. Step one
2. Step two
3. Observed issue

## Expected Behavior
What should happen

## Environment
- AiCan Version: 2.0.x
- Python Version: 3.9.x
- OS: macOS/Linux/Windows

## Additional Context
Any other relevant information
```

---

**Ready to build the future with AiCan 2.0? Start developing today!** 🚀

*🤖 Developer guide generated by Tu Agent v2.0*  
*Last updated: 2025-08-02*  
*Developer Tools: 🟢 PRODUCTION READY*