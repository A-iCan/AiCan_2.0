#!/usr/bin/env python3
"""
Fast Security Scan
Quick security check of essential components
"""

import os
import sys
import time
import json
from pathlib import Path
import subprocess


def log(message):
    print(f"[{time.strftime('%H:%M:%S')}] {message}")


def check_file_permissions():
    """Quick file permission check"""
    issues = []
    sensitive_files = [".env", ".env.deployment", "config/secrets.json"]

    for file_path in sensitive_files:
        if os.path.exists(file_path):
            stat = os.stat(file_path)
            permissions = oct(stat.st_mode)[-3:]
            if permissions != "600":
                issues.append(
                    f"File {file_path} has permissions {permissions} (should be 600)"
                )

    return issues


def check_hardcoded_secrets():
    """Quick scan for hardcoded secrets in key files"""
    issues = []
    secret_patterns = ["password", "secret", "key", "token", "api_key"]

    # Only check Python files in current directory (fast scan)
    for py_file in Path(".").glob("*.py"):
        if py_file.name == __file__.split("/")[-1]:  # Skip this script
            continue

        try:
            with open(py_file) as f:
                content = f.read().lower()
                for pattern in secret_patterns:
                    if f'"{pattern}"' in content or f"'{pattern}'" in content:
                        if "todo" not in content and "example" not in content:
                            issues.append(
                                f"Potential hardcoded secret in {py_file}: {pattern}"
                            )
        except Exception:
            continue  # Skip files we can't read

    return issues


def check_database_security():
    """Check database file security"""
    issues = []
    db_files = list(Path("data").glob("**/*.db")) if Path("data").exists() else []

    for db_file in db_files:
        stat = os.stat(db_file)
        permissions = oct(stat.st_mode)[-3:]
        if permissions[1:] != "00":  # Only owner should have access
            issues.append(
                f"Database {db_file} has permissions {permissions} (should be 600)"
            )

    return issues


def main():
    log("🔍 Starting Fast Security Scan")

    all_issues = []

    # File permissions check
    log("📁 Checking file permissions...")
    permission_issues = check_file_permissions()
    all_issues.extend(permission_issues)

    # Hardcoded secrets check
    log("🔐 Checking for hardcoded secrets...")
    secret_issues = check_hardcoded_secrets()
    all_issues.extend(secret_issues)

    # Database security check
    log("💾 Checking database security...")
    db_issues = check_database_security()
    all_issues.extend(db_issues)

    # Generate report
    report = {
        "timestamp": time.time(),
        "scan_type": "fast_security_scan",
        "total_issues": len(all_issues),
        "issues": all_issues,
        "status": "PASS" if len(all_issues) == 0 else "WARNING",
    }

    # Save report
    report_path = Path("reports/fast_security_scan.json")
    report_path.parent.mkdir(exist_ok=True)

    with open(report_path, "w") as f:
        json.dump(report, f, indent=2)

    # Print results
    log(f"📊 Scan Results:")
    log(f"   Issues found: {len(all_issues)}")

    if all_issues:
        log("⚠️  Issues found:")
        for issue in all_issues:
            log(f"   • {issue}")
        log(f"🚨 Status: WARNING - {len(all_issues)} security issues need attention")
    else:
        log("✅ Status: PASS - No security issues found")

    log(f"📄 Report saved to: {report_path}")

    # Exit with appropriate code
    sys.exit(1 if len(all_issues) > 5 else 0)  # Only fail if many issues


if __name__ == "__main__":
    main()
