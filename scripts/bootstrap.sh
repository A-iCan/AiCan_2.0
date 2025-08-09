#!/usr/bin/env bash
set -euo pipefail

echo "🚀 AiCan 2.0 Bootstrap Script"
echo "============================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if running in virtual environment
check_venv() {
    if [[ -z "${VIRTUAL_ENV:-}" ]]; then
        print_warning "Not running in a virtual environment"
        print_status "Creating virtual environment..."
        python -m venv venv
        source venv/bin/activate
        print_success "Virtual environment created and activated"
    else
        print_success "Running in virtual environment: $VIRTUAL_ENV"
    fi
}

# Install dependencies
install_dependencies() {
    print_status "Installing Python dependencies..."
    
    # Upgrade pip first
    python -m pip install --upgrade pip
    
    # Install the package in development mode
    pip install -e ".[dev]"
    
    print_success "Dependencies installed"
}

# Install pre-commit hooks
install_precommit() {
    print_status "Installing pre-commit hooks..."
    
    if ! command -v pre-commit >/dev/null 2>&1; then
        print_status "Installing pre-commit..."
        pip install pre-commit
    fi
    
    pre-commit install
    print_success "Pre-commit hooks installed"
}

# Create necessary directories
create_directories() {
    print_status "Creating necessary directories..."
    
    mkdir -p llm_recordings
    mkdir -p checkpoints
    mkdir -p logs
    
    print_success "Directories created"
}

# Setup environment file
setup_env() {
    print_status "Setting up environment configuration..."
    
    if [[ ! -f .env ]]; then
        if [[ -f .env.example ]]; then
            cp .env.example .env
            print_success "Environment file created from .env.example"
            print_warning "Please edit .env file to add your API keys and configuration"
        else
            print_warning "No .env.example found, skipping environment setup"
        fi
    else
        print_success "Environment file already exists"
    fi
}

# Run initial tests
run_tests() {
    print_status "Running initial tests..."
    
    # Run specific contract tests
    if python -m pytest aican/tests/test_contracts.py -q; then
        print_success "Contract tests passed"
    else
        print_error "Contract tests failed"
        return 1
    fi
    
    # Run engine reliability tests
    if python -m pytest aican/tests/test_engine_reliability.py -q; then
        print_success "Engine reliability tests passed"
    else
        print_error "Engine reliability tests failed"
        return 1
    fi
    
    # Run provider tests
    if python -m pytest aican/tests/test_provider_replay.py -q; then
        print_success "Provider tests passed"
    else
        print_error "Provider tests failed"
        return 1
    fi
    
    print_success "All foundation tests passed"
}

# Verify installation
verify_installation() {
    print_status "Verifying installation..."
    
    # Test basic imports
    if python -c "import aican; print('✓ AiCan imports successfully')"; then
        print_success "AiCan package imports correctly"
    else
        print_error "Failed to import AiCan package"
        return 1
    fi
    
    # Test specific modules
    if python -c "from aican.agents.base import BaseAgent; print('✓ Agent contracts available')"; then
        print_success "Agent contracts available"
    else
        print_error "Failed to import agent contracts"
        return 1
    fi
    
    if python -c "from aican.tools.base import BaseTool; print('✓ Tool contracts available')"; then
        print_success "Tool contracts available"
    else
        print_error "Failed to import tool contracts"
        return 1
    fi
    
    if python -c "from aican.workflows.engine import WorkflowEngine; print('✓ Workflow engine available')"; then
        print_success "Workflow engine available"
    else
        print_error "Failed to import workflow engine"
        return 1
    fi
    
    if python -c "from aican.providers.base import RecordReplayClient; print('✓ Provider abstractions available')"; then
        print_success "Provider abstractions available"
    else
        print_error "Failed to import provider abstractions"
        return 1
    fi
    
    print_success "All core components verified"
}

# Show next steps
show_next_steps() {
    echo ""
    echo "🎉 Bootstrap completed successfully!"
    echo ""
    echo "Next steps:"
    echo "==========="
    echo "1. Edit .env file with your API keys and configuration"
    echo "2. Run 'make lint' to check code quality"
    echo "3. Run 'make test' to run all tests"
    echo "4. Start building your agents using the base contracts in aican/agents/base.py"
    echo "5. Create tools using the contracts in aican/tools/base.py"
    echo "6. Build workflows using the engine in aican/workflows/engine.py"
    echo ""
    echo "Key features available:"
    echo "- Agent and Tool contracts with validation"
    echo "- Provider abstraction with record/replay and budgets"
    echo "- Reliable workflow engine with retries, timeouts, and checkpoints"
    echo "- Centralized configuration and settings"
    echo "- Observability with structured logging and Prometheus metrics"
    echo "- Pre-commit hooks for code quality"
    echo ""
    echo "Happy coding! 🚀"
}

# Main execution
main() {
    print_status "Starting AiCan 2.0 bootstrap process..."
    
    check_venv
    install_dependencies
    install_precommit
    create_directories
    setup_env
    
    # Run tests if --test flag is provided
    if [[ "${1:-}" == "--test" ]]; then
        run_tests
    fi
    
    verify_installation
    show_next_steps
}

# Handle script arguments
if [[ "${1:-}" == "--help" || "${1:-}" == "-h" ]]; then
    echo "AiCan 2.0 Bootstrap Script"
    echo "=========================="
    echo ""
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Options:"
    echo "  --test    Run tests after setup"
    echo "  --help    Show this help message"
    echo ""
    exit 0
fi

# Run main function
main "$@"