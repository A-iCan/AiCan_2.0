#!/bin/bash
# AiCan Code Quality Dashboard Service

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE_DIR="$(dirname "$SCRIPT_DIR")"
LOG_DIR="$BASE_DIR/logs/dashboard"

# Create log directory
mkdir -p "$LOG_DIR"

# Activate virtual environment if exists
if [ -d "$BASE_DIR/venv" ]; then
    source "$BASE_DIR/venv/bin/activate"
fi

# Start the dashboard
cd "$BASE_DIR"
export PYTHONPATH="$BASE_DIR:$PYTHONPATH"
export FLASK_APP="code_quality_dashboard.py"
export FLASK_ENV="production"

echo "Starting Code Quality Dashboard..."
python code_quality_dashboard.py >> "$LOG_DIR/dashboard.log" 2>&1
