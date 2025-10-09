#!/usr/bin/env python3
"""
Safe JSON I/O - Atomic writes with schema validation + safe reads with quarantine

H₀M Compliance:
- Hypothesis: Atomic write + schema validation reduces JSON parse errors to 0%
- Control: Current parse error rate (≈100% for test_cycle_*.json)
- One-Variable: Add atomic write guard + safe read fallback
- Outcome Lock: Generated after validation with error rate, latency, CPU metrics
"""

import json, os, tempfile, shutil

def atomic_json_write(path: str, obj):
    """
    Atomically write a JSON object. Reject non-dict/list content (floats).

    Args:
        path: File path to write
        obj: JSON-serializable object (must be dict or list)

    Raises:
        ValueError: If obj is float/int instead of dict/list
    """
    if isinstance(obj, (float, int)):
        raise ValueError(f"Invalid JSON payload type {type(obj).__name__} for {path}. Must be dict or list.")

    # Atomic write pattern
    dir_path = os.path.dirname(path)
    if dir_path:
        os.makedirs(dir_path, mode=0o755, exist_ok=True)
    tmp = tempfile.NamedTemporaryFile(mode='w', delete=False, dir=dir_path if dir_path else None, suffix='.tmp')
    try:
        json.dump(obj, tmp, indent=2)
        tmp.flush()
        os.fsync(tmp.fileno())
        tmp.close()
        shutil.move(tmp.name, path)
    except Exception as e:
        # Cleanup temp file on error
        if os.path.exists(tmp.name):
            os.remove(tmp.name)
        raise e

def safe_json_read(path: str):
    """
    Read JSON safely. If root is float/int, move to .bad and return None.

    Args:
        path: File path to read

    Returns:
        dict/list if valid JSON object, None if corrupted
    """
    try:
        with open(path, 'r') as f:
            data = json.load(f)

        # Schema validation: root must be dict or list
        if isinstance(data, (float, int)):
            raise ValueError(f"Root value is {type(data).__name__} for {path}")

        return data

    except Exception as e:
        # Quarantine corrupted file
        bad = path + ".bad"
        try:
            os.rename(path, bad)
            print(f"⚠️  Quarantined {path} → {bad} due to: {e}")
        except Exception as rename_err:
            print(f"⚠️  Failed to quarantine {path}: {rename_err}")

        return None

def example_usage():
    """Example usage demonstrating atomic write and safe read"""
    path = "/Users/nguythe/DevAge/s23g/test_cycle_42.json"

    # Write example
    payload = {
        "cycle": 42,
        "result": {
            "latency_ms": 12.3,
            "error_rate": 0.0,
            "status": "PASS"
        }
    }

    atomic_json_write(path, payload)
    print(f"✅ Wrote: {path}")

    # Read example
    data = safe_json_read(path)
    if data:
        print(f"✅ Loaded: cycle={data['cycle']}, status={data['result']['status']}")
    else:
        print(f"❌ Failed to load {path}")

if __name__ == "__main__":
    example_usage()
