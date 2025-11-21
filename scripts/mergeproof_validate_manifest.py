#!/usr/bin/env python3
"""
MergeProof Manifest Validator

Validates experiment YAML against manifest.schema.json
Ensures experiments conform to H0M framework and gate requirements
"""

import json
import sys
import yaml
from pathlib import Path
from jsonschema import validate, ValidationError, Draft7Validator

def load_schema():
    """Load the manifest schema"""
    schema_path = Path("experiments/schema/manifest.schema.json")
    with open(schema_path) as f:
        return json.load(f)

def load_experiment(experiment_path):
    """Load experiment YAML/JSON"""
    path = Path(experiment_path)
    with open(path) as f:
        if path.suffix in ['.yaml', '.yml']:
            return yaml.safe_load(f)
        else:
            return json.load(f)

def validate_experiment(experiment_data, schema):
    """Validate experiment against schema"""
    try:
        validate(instance=experiment_data, schema=schema)
        return True, "Valid"
    except ValidationError as e:
        return False, str(e)

def check_h0m_framework(experiment_data):
    """Verify H0M (Hypothesis-Outcome-Measurement) framework present"""
    hypothesis = experiment_data.get('hypothesis', {})

    checks = {
        'statement': bool(hypothesis.get('statement')),
        'expected_outcome': bool(hypothesis.get('expected_outcome')),
        'baseline': bool(hypothesis.get('baseline')),
        'metrics': bool(experiment_data.get('metrics', []))
    }

    return all(checks.values()), checks

def check_gates_configuration(experiment_data):
    """Verify all three gates (EV, Science, Audit) configured"""
    gates = experiment_data.get('gates', {})

    checks = {
        'evidence_gate_enabled': gates.get('evidence_gate', {}).get('enabled', False),
        'science_gate_enabled': gates.get('science_gate', {}).get('enabled', False),
        'audit_gate_enabled': gates.get('audit_gate', {}).get('enabled', False),
    }

    return all(checks.values()), checks

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 mergeproof_validate_manifest.py <experiment_file>")
        sys.exit(1)

    experiment_path = sys.argv[1]

    try:
        # Load schema and experiment
        schema = load_schema()
        experiment = load_experiment(experiment_path)

        print(f"Validating: {experiment_path}")
        print()

        # 1. Schema validation
        print("1. JSON Schema Validation...")
        valid, msg = validate_experiment(experiment, schema)
        if valid:
            print("   ✅ PASS - Manifest conforms to schema")
        else:
            print(f"   ❌ FAIL - {msg}")
            return 1

        print()

        # 2. H0M Framework check
        print("2. H0M Framework Check...")
        h0m_valid, h0m_checks = check_h0m_framework(experiment)
        for check, passed in h0m_checks.items():
            status = "✅" if passed else "❌"
            print(f"   {status} {check}: {passed}")

        if not h0m_valid:
            print("   ❌ FAIL - Missing H0M components")
            return 1
        print("   ✅ PASS - H0M framework complete")

        print()

        # 3. Gates check
        print("3. Triple-Gate Configuration Check...")
        gates_valid, gates_checks = check_gates_configuration(experiment)
        for check, enabled in gates_checks.items():
            status = "✅" if enabled else "❌"
            print(f"   {status} {check}: {enabled}")

        if not gates_valid:
            print("   ❌ FAIL - Not all gates enabled")
            return 1
        print("   ✅ PASS - All gates configured")

        print()
        print("=" * 60)
        print("✅ MANIFEST VALID - Ready for PR #2415")
        print("=" * 60)

        return 0

    except FileNotFoundError as e:
        print(f"❌ ERROR: File not found: {e}")
        return 1
    except json.JSONDecodeError as e:
        print(f"❌ ERROR: Invalid JSON/YAML: {e}")
        return 1
    except Exception as e:
        print(f"❌ ERROR: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())
