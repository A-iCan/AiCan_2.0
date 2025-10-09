#!/usr/bin/env python3
"""
TAA (Technical Audit Agent) - API 400 Error Prevention
Proactive monitoring and prevention of API errors
"""
import json, sys, time
from pathlib import Path
from datetime import datetime
sys.path.insert(0, str(Path.home() / "DevAge/s23g"))
from tools.safety.api_safe_json import (
    sanitize_unicode,
    sanitize_dict,
    api_safe_json_write,
    MAX_JSON_SIZE_BYTES,
    MAX_STRING_LENGTH
)

BASE = Path.home() / "DevAge/s23g"
TAA_LOG = BASE / "monitors/taa_api_400_prevention.jsonl"

class API400Auditor:
    """
    Proactive auditor to prevent API 400 errors
    Root causes:
    1. Unicode corruption (S²³G → S\ufffd3G)
    2. Large payloads exceeding limits
    3. Invalid JSON structure
    4. Special characters in keys/values
    """

    def __init__(self):
        self.issues_found = []
        self.files_checked = 0
        self.files_fixed = 0

    def audit_json_file(self, filepath: Path) -> dict:
        """
        Audit single JSON file for API 400 risks
        Returns: {"status": "ok|warning|error", "issues": [...]}
        """
        issues = []

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
                data = json.loads(content)

            # Check 1: File size
            size_bytes = len(content.encode('utf-8'))
            if size_bytes > MAX_JSON_SIZE_BYTES:
                issues.append({
                    "type": "size_limit",
                    "severity": "error",
                    "message": f"File too large: {size_bytes} bytes (max: {MAX_JSON_SIZE_BYTES})",
                    "fix": "Truncate or split file"
                })

            # Check 2: Unicode corruption
            if '\ufffd' in content:
                issues.append({
                    "type": "unicode_corruption",
                    "severity": "error",
                    "message": "Unicode replacement character detected (data loss)",
                    "fix": "Re-encode with sanitize_unicode()"
                })

            # Check 3: Special characters
            special_chars = ['²', '³', '₀', '₁', '₂', '₃']
            for char in special_chars:
                if char in content:
                    issues.append({
                        "type": "special_char",
                        "severity": "warning",
                        "message": f"Special character '{char}' may cause encoding issues",
                        "fix": "Use ASCII equivalents"
                    })

            # Check 4: String length limits
            def check_strings(obj, path=""):
                if isinstance(obj, str):
                    if len(obj) > MAX_STRING_LENGTH:
                        issues.append({
                            "type": "string_too_long",
                            "severity": "warning",
                            "message": f"String at {path} exceeds {MAX_STRING_LENGTH} chars",
                            "fix": "Truncate string"
                        })
                elif isinstance(obj, dict):
                    for key, value in obj.items():
                        check_strings(value, f"{path}.{key}")
                elif isinstance(obj, list):
                    for i, item in enumerate(obj):
                        check_strings(item, f"{path}[{i}]")

            check_strings(data)

            # Check 5: Invalid key characters
            def check_keys(obj, path=""):
                if isinstance(obj, dict):
                    for key in obj.keys():
                        if not key.isascii() or any(c in key for c in ['\n', '\r', '\t']):
                            issues.append({
                                "type": "invalid_key",
                                "severity": "error",
                                "message": f"Non-ASCII or control chars in key at {path}.{key}",
                                "fix": "Sanitize key name"
                            })
                        check_keys(obj[key], f"{path}.{key}")
                elif isinstance(obj, list):
                    for i, item in enumerate(obj):
                        check_keys(item, f"{path}[{i}]")

            check_keys(data)

            status = "ok"
            if any(issue["severity"] == "error" for issue in issues):
                status = "error"
            elif any(issue["severity"] == "warning" for issue in issues):
                status = "warning"

            return {
                "filepath": str(filepath),
                "status": status,
                "size_bytes": size_bytes,
                "issues": issues
            }

        except Exception as e:
            return {
                "filepath": str(filepath),
                "status": "error",
                "issues": [{
                    "type": "parse_error",
                    "severity": "error",
                    "message": f"Failed to parse: {e}",
                    "fix": "Manual inspection required"
                }]
            }

    def auto_fix_file(self, filepath: Path) -> bool:
        """
        Attempt to auto-fix API 400 risks
        Returns: True if fixed successfully
        """
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # Sanitize all data
            safe_data = sanitize_dict(data)

            # Write back with API-safe function
            api_safe_json_write(filepath, safe_data)

            return True

        except Exception as e:
            print(f"[TAA] Failed to auto-fix {filepath}: {e}")
            return False

    def audit_directory(self, directory: Path, auto_fix=False):
        """
        Audit all JSON files in directory
        Args:
            auto_fix: Automatically fix issues if True
        """
        print(f"[TAA] Auditing {directory}...")

        json_files = list(directory.glob("**/*.json"))
        print(f"[TAA] Found {len(json_files)} JSON files")

        for filepath in json_files:
            self.files_checked += 1
            audit_result = self.audit_json_file(filepath)

            if audit_result["status"] != "ok":
                self.issues_found.append(audit_result)
                print(f"[TAA] {audit_result['status'].upper()}: {filepath.name}")
                for issue in audit_result["issues"]:
                    print(f"  - {issue['severity']}: {issue['message']}")

                if auto_fix and audit_result["status"] in ["warning", "error"]:
                    print(f"[TAA] Attempting auto-fix...")
                    if self.auto_fix_file(filepath):
                        self.files_fixed += 1
                        print(f"[TAA] ✓ Fixed {filepath.name}")
                    else:
                        print(f"[TAA] ✗ Auto-fix failed for {filepath.name}")

        # Log audit report
        self.log_audit_report()

    def log_audit_report(self):
        """Log audit report to JSONL"""
        report = {
            "ts": datetime.utcnow().isoformat() + "Z",
            "files_checked": self.files_checked,
            "files_fixed": self.files_fixed,
            "issues_found": len(self.issues_found),
            "critical_issues": sum(
                1 for audit in self.issues_found
                if any(issue["severity"] == "error" for issue in audit["issues"])
            ),
            "warnings": sum(
                1 for audit in self.issues_found
                if audit["status"] == "warning"
            )
        }

        TAA_LOG.parent.mkdir(parents=True, exist_ok=True)
        with open(TAA_LOG, 'a') as f:
            f.write(json.dumps(report) + "\n")

        print(f"\n[TAA] Audit complete:")
        print(f"  Files checked: {report['files_checked']}")
        print(f"  Issues found: {report['issues_found']}")
        print(f"  Critical issues: {report['critical_issues']}")
        print(f"  Warnings: {report['warnings']}")
        print(f"  Files fixed: {report['files_fixed']}")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="TAA API 400 Prevention Auditor")
    parser.add_argument("--dir", default=str(BASE / "outcome_locks"),
                       help="Directory to audit")
    parser.add_argument("--auto-fix", action="store_true",
                       help="Automatically fix issues")
    args = parser.parse_args()

    auditor = API400Auditor()
    auditor.audit_directory(Path(args.dir), auto_fix=args.auto_fix)
