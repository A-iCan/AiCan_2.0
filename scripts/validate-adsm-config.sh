#!/bin/bash
# ADSM Config Validator
# Ensures all experiment YAML files conform to the required schema

set -e

EXPERIMENTS_DIR="DevAge/experiments"

if [ ! -d "$EXPERIMENTS_DIR" ]; then
    echo "❌ VALIDATION FAILED: DevAge/experiments directory not found"
    exit 1
fi

# Check each experiment YAML file
for yaml_file in "$EXPERIMENTS_DIR"/*.yaml; do
    echo "Validating: $yaml_file"
    
    # Check for required fields
    for required_field in "id" "hypothesis" "metrics" "guardrails"; do
        if ! grep -q "^$required_field:" "$yaml_file"; then
            echo "❌ VALIDATION FAILED: Missing required field '$required_field' in $yaml_file"
            exit 1
        fi
    done
    
    echo "✅ $yaml_file: Valid"
done

echo "✅ All ADSM experiment configs are valid"
