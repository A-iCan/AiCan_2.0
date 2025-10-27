#!/usr/bin/env python3
"""Validate experiment spec against schema."""
import json
import sys
import pathlib
import yaml
from jsonschema import validate, ValidationError

def main():
    spec_path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "experiments/sample.yml")
    
    if not spec_path.exists():
        print(f"Error: Spec file not found: {spec_path}")
        sys.exit(1)
    
    schema_path = pathlib.Path("DevAge/schemas/experiment.schema.json")
    if not schema_path.exists():
        print(f"Error: Schema not found: {schema_path}")
        sys.exit(1)
    
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    data = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
    
    try:
        validate(data, schema)
        print(f"✅ Experiment spec valid: {data.get('id')}")
        print(f"   Hypothesis: {data.get('hypothesis')[:60]}...")
        return 0
    except ValidationError as e:
        print(f"❌ Invalid experiment spec: {e.message}")
        print(f"   Path: {' -> '.join(str(p) for p in e.path)}")
        return 1

if __name__ == "__main__":
    sys.exit(main())
