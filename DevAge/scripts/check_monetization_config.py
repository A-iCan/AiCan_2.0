#!/usr/bin/env python3
"""
Monetization Configuration Validator

Validates YAML and JSON configuration files for structural integrity.
Used by Scientific Gate CI to prevent corrupted configs from being merged.

Critical for zero-regression mandate.
"""
import argparse
import json
import sys
from pathlib import Path
from typing import List, Tuple

try:
    import yaml
except ImportError:
    print("❌ Error: PyYAML not installed. Install with: pip install pyyaml", file=sys.stderr)
    sys.exit(1)


def validate_yaml_file(path: Path) -> Tuple[bool, str]:
    """
    Validate YAML file structure.
    
    Returns:
        (is_valid, error_message)
    """
    try:
        with open(path, 'r') as f:
            data = yaml.safe_load(f)
        
        if data is None:
            return False, "File is empty or contains only comments"
        
        # Basic structure check (should be dict/list)
        if not isinstance(data, (dict, list)):
            return False, f"Root element must be dict or list, got {type(data).__name__}"
        
        return True, "Valid YAML"
    
    except yaml.YAMLError as e:
        return False, f"YAML syntax error: {e}"
    except Exception as e:
        return False, f"Error reading file: {e}"


def validate_json_file(path: Path) -> Tuple[bool, str]:
    """
    Validate JSON file structure.
    
    Returns:
        (is_valid, error_message)
    """
    try:
        with open(path, 'r') as f:
            data = json.load(f)
        
        if data is None:
            return False, "File is empty or null"
        
        # Basic structure check
        if not isinstance(data, (dict, list)):
            return False, f"Root element must be dict or list, got {type(data).__name__}"
        
        return True, "Valid JSON"
    
    except json.JSONDecodeError as e:
        return False, f"JSON syntax error: {e}"
    except Exception as e:
        return False, f"Error reading file: {e}"


def validate_config_file(path: Path) -> Tuple[bool, str]:
    """Validate a single config file (YAML or JSON)."""
    if not path.exists():
        return False, f"File not found: {path}"
    
    if path.suffix in ['.yaml', '.yml']:
        return validate_yaml_file(path)
    elif path.suffix == '.json':
        return validate_json_file(path)
    else:
        return False, f"Unsupported file type: {path.suffix}"


def validate_all_projects() -> bool:
    """Validate all monetization config files."""
    config_files = [
        Path("monetization/EXPERIMENTS_MERGEPROOF.yaml"),
        Path("monetization/EXPERIMENTS_OFFERSLOT.yaml"),  # If exists
        Path("monetization/offer_slots.json"),  # If exists
    ]
    
    all_valid = True
    
    for config_path in config_files:
        if config_path.exists():
            is_valid, message = validate_config_file(config_path)
            if is_valid:
                print(f"✅ {config_path}: {message}")
            else:
                print(f"❌ {config_path}: {message}", file=sys.stderr)
                all_valid = False
        else:
            # File doesn't exist - not an error, just skip
            pass
    
    return all_valid


def main():
    parser = argparse.ArgumentParser(
        description="Validate monetization configuration files"
    )
    parser.add_argument(
        "--all-projects",
        action="store_true",
        help="Validate all project config files"
    )
    parser.add_argument(
        "--file",
        type=Path,
        help="Validate a specific file"
    )
    
    args = parser.parse_args()
    
    if args.all_projects:
        success = validate_all_projects()
        sys.exit(0 if success else 1)
    elif args.file:
        is_valid, message = validate_config_file(args.file)
        if is_valid:
            print(f"✅ {args.file}: {message}")
            sys.exit(0)
        else:
            print(f"❌ {args.file}: {message}", file=sys.stderr)
            sys.exit(1)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()

