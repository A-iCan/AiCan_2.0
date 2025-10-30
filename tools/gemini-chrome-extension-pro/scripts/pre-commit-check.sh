#!/bin/bash
# PRE-COMMIT CHECK
# Prevents commits with syntax errors or failing tests
# Install: ln -s ../../scripts/pre-commit-check.sh .git/hooks/pre-commit

set -e

echo "🔍 Pre-commit validation..."

# Run quick test suite
./scripts/quick-test.sh

if [ $? -eq 0 ]; then
  echo "✅ All pre-commit checks passed"
  exit 0
else
  echo "❌ Pre-commit checks failed - fix errors before committing"
  exit 1
fi

