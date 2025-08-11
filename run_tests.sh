#!/bin/bash
# Run pytest with PYTHONPATH set to workspace root for AiCan_2.0
export PYTHONPATH="$(pwd)"
pytest --maxfail=88 --disable-warnings --tb=short "$@"
