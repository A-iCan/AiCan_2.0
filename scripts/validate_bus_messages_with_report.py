#!/usr/bin/env python3
import argparse, json, sys, time

REQUIRED_TOP_LEVEL = ["from","to","priority","sop","type","correlation_id","verification"]

def validate_line(obj):
    missing = [k for k in REQUIRED_TOP_LEVEL if k not in obj]
    if "verification" in obj and isinstance(obj["verification"], dict):
        for sub in ["mvg_timestamp","freshness_seconds"]:
            if sub not in obj["verification"]:
                missing.append(f"verification.{sub}")
    else:
        missing.append("verification(missing or not object)")
    return missing

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True)
    p.add_argument("--report", required=True)
    args = p.parse_args()

    violations = []
    with open(args.input, "r", encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line: 
                continue
            try:
                obj = json.loads(line)
            except Exception as e:
                violations.append({"line": i, "error": "invalid_json", "detail": str(e)})
                continue
            missing = validate_line(obj)
            if missing:
                violations.append({"line": i, "error": "missing_fields", "fields": missing})

    report = {"status":"OK" if not violations else "VIOLATIONS", "count": len(violations), "violations": violations, "ts": time.time()}
    with open(args.report,"w",encoding="utf-8") as out:
        json.dump(report,out)
    # nonzero exit to surface failure in the run summary
    sys.exit(0 if not violations else 2)

if __name__ == "__main__":
    main()

