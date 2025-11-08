#!/usr/bin/env bash
set -euo pipefail

echo "🚀 AiCan Production Bootstrap"
echo "============================="

# Check Python version
python_version=$(python3 --version 2>&1 | cut -d' ' -f2 | cut -d'.' -f1,2)
required_version="3.9"

if ! python3 -c "import sys; exit(0 if sys.version_info >= (3, 9) else 1)" 2>/dev/null; then
    echo "❌ Python 3.9+ required. Found: $python_version"
    exit 1
fi

echo "✅ Python version: $python_version"

# Install pre-commit if not available
if ! command -v pre-commit >/dev/null 2>&1; then
  echo "📦 Installing pre-commit..."
  pip install pre-commit
fi

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "⬆️  Upgrading pip..."
pip install --upgrade pip

# Install the package in development mode
echo "📦 Installing AiCan in development mode..."
pip install -e .[dev]

# Install pre-commit hooks
echo "🪝 Installing pre-commit hooks..."
pre-commit install

# Create .env if it doesn't exist
if [ ! -f ".env" ]; then
    echo "⚙️  Creating .env from template..."
    cp .env.example .env
    echo "📝 Please edit .env with your actual configuration values"
else
    echo "✅ .env already exists"
fi

# Create required directories
echo "📁 Creating required directories..."
mkdir -p logs cassettes checkpoints

# Test installation
echo "🧪 Testing installation..."
python -c "
try:
    from aican.agents.base import BaseAgent
    from aican.tools.base import BaseTool
    from workflows.engine import WorkflowEngine
    from providers.base import OpenAIProvider
    from observability.logging import configure_logging
    from observability.metrics import start_metrics_server
    from configs.settings import settings
    print('✅ All production components imported successfully')
except ImportError as e:
    print(f'❌ Import error: {e}')
    exit(1)
"

# Run a quick test
echo "🧪 Running quick tests..."
python -m pytest tests/test_contracts.py::test_message_creation -v

echo ""
echo "🎉 Bootstrap complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env with your API keys and configuration"
echo "2. Run tests: make test"
echo "3. Start development: make start-dev"
echo "4. View documentation: cat README.md"
echo ""
echo "Production commands:"
echo "- make lint         # Lint code"
echo "- make format       # Format code" 
echo "- make test-cov     # Run tests with coverage"
echo "- make security     # Security scan"
echo ""