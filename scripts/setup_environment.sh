#!/bin/bash
# Automated Environment Setup for AiCan 2.0
# Follows SOP v25.1 and CLAUDE.md anti-hallucination protocol

set -e  # Exit on error

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo "========================================"
echo "AiCan 2.0 Environment Setup Automation"
echo "========================================"
echo ""

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

log_success() { echo -e "${GREEN}✓${NC} $1"; }
log_error() { echo -e "${RED}✗${NC} $1"; }
log_info() { echo -e "${YELLOW}→${NC} $1"; }

# Step 1: Check Python version
log_info "Checking Python version..."
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
REQUIRED_VERSION="3.10"

if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" = "$REQUIRED_VERSION" ]; then
    log_success "Python $PYTHON_VERSION detected (>= $REQUIRED_VERSION required)"
else
    log_error "Python $PYTHON_VERSION is too old (>= $REQUIRED_VERSION required)"
    exit 1
fi

# Step 2: Check if requirements.txt exists
if [ ! -f "$PROJECT_ROOT/requirements.txt" ]; then
    log_error "requirements.txt not found at $PROJECT_ROOT/requirements.txt"
    exit 1
fi
log_success "requirements.txt found"

# Step 3: Install dependencies
log_info "Installing Python dependencies..."
pip3 install -q -r "$PROJECT_ROOT/requirements.txt" 2>&1 | grep -v "WARNING: Running pip as the 'root' user" | grep -v "WARNING: The directory" || true
log_success "Dependencies installed"

# Step 4: Verify critical packages
log_info "Verifying critical packages..."
CRITICAL_PACKAGES=("pytest" "pydantic" "httpx" "structlog" "openai" "anthropic")
ALL_INSTALLED=true

for package in "${CRITICAL_PACKAGES[@]}"; do
    if python3 -c "import $package" 2>/dev/null; then
        log_success "$package installed"
    else
        log_error "$package NOT installed"
        ALL_INSTALLED=false
    fi
done

if [ "$ALL_INSTALLED" = false ]; then
    log_error "Some critical packages failed to install"
    exit 1
fi

# Step 5: Configure PYTHONPATH
log_info "Configuring PYTHONPATH..."
export PYTHONPATH="$PROJECT_ROOT:$PYTHONPATH"

# Add to shell profile for persistence
SHELL_PROFILE=""
if [ -f "$HOME/.bashrc" ]; then
    SHELL_PROFILE="$HOME/.bashrc"
elif [ -f "$HOME/.zshrc" ]; then
    SHELL_PROFILE="$HOME/.zshrc"
fi

if [ -n "$SHELL_PROFILE" ]; then
    if ! grep -q "PYTHONPATH.*AiCan_2.0" "$SHELL_PROFILE"; then
        echo "" >> "$SHELL_PROFILE"
        echo "# AiCan 2.0 Python Path" >> "$SHELL_PROFILE"
        echo "export PYTHONPATH=\"$PROJECT_ROOT:\$PYTHONPATH\"" >> "$SHELL_PROFILE"
        log_success "PYTHONPATH added to $SHELL_PROFILE"
    else
        log_success "PYTHONPATH already configured in $SHELL_PROFILE"
    fi
fi

# Step 6: Verify aican module can be imported
log_info "Verifying aican module..."
if python3 -c "import sys; sys.path.insert(0, '$PROJECT_ROOT'); import aican" 2>/dev/null; then
    log_success "aican module can be imported"
else
    log_error "aican module cannot be imported"
    exit 1
fi

# Step 7: Check test discovery
log_info "Discovering tests..."
TEST_COUNT=$(python3 -m pytest "$PROJECT_ROOT/tests/" --collect-only -q 2>/dev/null | tail -1 || echo "0 items")
log_success "Test discovery: $TEST_COUNT"

# Step 8: Create environment status file
log_info "Creating environment status file..."
cat > "$PROJECT_ROOT/.env_status.json" <<EOF
{
  "setup_date": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
  "python_version": "$PYTHON_VERSION",
  "pythonpath": "$PROJECT_ROOT",
  "dependencies_installed": true,
  "aican_importable": true,
  "test_discovery": "$TEST_COUNT",
  "status": "operational"
}
EOF
log_success "Status file created at .env_status.json"

echo ""
echo "========================================"
log_success "Environment setup complete!"
echo "========================================"
echo ""
echo "Next steps:"
echo "  1. Run tests: python3 -m pytest tests/"
echo "  2. Check coverage: python3 -m pytest tests/ --cov=aican"
echo "  3. View status: cat .env_status.json"
echo ""
echo "To activate PYTHONPATH in current shell:"
echo "  export PYTHONPATH=\"$PROJECT_ROOT:\$PYTHONPATH\""
echo ""
