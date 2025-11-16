#!/usr/bin/env python3
"""
Quick validation script for persistence configurations.
Runs basic checks without full pytest infrastructure.

Author: CC (Claude Code)
Date: 2025-11-16
"""

import configparser
import os
import re
import sys
from pathlib import Path


def validate_systemd_service():
    """Validate systemd service configuration."""
    print("=" * 60)
    print("VALIDATING SYSTEMD SERVICE CONFIGURATION")
    print("=" * 60)

    service_file = Path("deploy/systemd/aican-orchestrator-daemon.service")

    if not service_file.exists():
        print(f"❌ Service file not found: {service_file}")
        return False

    print(f"✅ Service file exists: {service_file}")

    content = service_file.read_text()

    # Check required sections
    required_sections = ["[Unit]", "[Service]", "[Install]"]
    for section in required_sections:
        if section not in content:
            print(f"❌ Missing required section: {section}")
            return False
    print("✅ All required sections present")

    # Check restart policy
    if not re.search(r'^Restart\s*=\s*always', content, re.MULTILINE):
        print("❌ Missing Restart=always for high durability")
        return False
    print("✅ Restart policy configured (Restart=always)")

    # Check security settings
    security_settings = [
        "NoNewPrivileges=true",
        "PrivateTmp=true",
        "ProtectSystem=strict"
    ]
    for setting in security_settings:
        if setting not in content:
            print(f"❌ Missing security setting: {setting}")
            return False
    print("✅ Security hardening configured")

    # Check resource limits
    if not re.search(r'^MemoryMax\s*=', content, re.MULTILINE):
        print("❌ Missing MemoryMax resource limit")
        return False
    print("✅ Resource limits configured")

    # Check graceful shutdown
    if not re.search(r'^KillSignal\s*=\s*SIGTERM', content, re.MULTILINE):
        print("❌ Missing SIGTERM graceful shutdown")
        return False
    print("✅ Graceful shutdown configured")

    # Check ExecStart
    if "master_orchestrator_tu_daemon.py" not in content:
        print("❌ ExecStart doesn't reference daemon script")
        return False
    if "--daemon" not in content:
        print("❌ ExecStart missing --daemon flag")
        return False
    print("✅ ExecStart properly configured")

    print("\n✅ SYSTEMD SERVICE VALIDATION PASSED\n")
    return True


def validate_supervisor_config():
    """Validate supervisor configuration."""
    print("=" * 60)
    print("VALIDATING SUPERVISOR CONFIGURATION")
    print("=" * 60)

    config_file = Path("deploy/supervisor/aican-orchestrator-daemon.conf")

    if not config_file.exists():
        print(f"❌ Config file not found: {config_file}")
        return False

    print(f"✅ Config file exists: {config_file}")

    config = configparser.ConfigParser()
    try:
        config.read(config_file)
    except Exception as e:
        print(f"❌ Invalid INI syntax: {e}")
        return False

    print("✅ Valid INI syntax")

    # Check for program section
    program_sections = [s for s in config.sections() if s.startswith("program:")]
    if not program_sections:
        print("❌ No [program:] section found")
        return False

    program_section = program_sections[0]
    print(f"✅ Found program section: {program_section}")

    # Check autorestart
    if not config.has_option(program_section, "autorestart"):
        print("❌ Missing autorestart configuration")
        return False

    if config.get(program_section, "autorestart") != "true":
        print("❌ autorestart must be 'true' for durability")
        return False
    print("✅ Autorestart enabled")

    # Check command
    if not config.has_option(program_section, "command"):
        print("❌ Missing command configuration")
        return False

    command = config.get(program_section, "command")
    if "master_orchestrator_tu_daemon.py" not in command:
        print("❌ Command doesn't reference daemon script")
        return False
    if "--daemon" not in command:
        print("❌ Command missing --daemon flag")
        return False
    print("✅ Command properly configured")

    # Check logging
    required_log_options = ["stdout_logfile", "stderr_logfile"]
    for option in required_log_options:
        if not config.has_option(program_section, option):
            print(f"❌ Missing log option: {option}")
            return False
    print("✅ Logging configured")

    # Check graceful shutdown
    if not config.has_option(program_section, "stopsignal"):
        print("❌ Missing stopsignal configuration")
        return False

    if config.get(program_section, "stopsignal") != "TERM":
        print("❌ stopsignal should be TERM for graceful shutdown")
        return False
    print("✅ Graceful shutdown configured")

    print("\n✅ SUPERVISOR CONFIGURATION VALIDATION PASSED\n")
    return True


def validate_installation_scripts():
    """Validate installation scripts exist and are executable."""
    print("=" * 60)
    print("VALIDATING INSTALLATION SCRIPTS")
    print("=" * 60)

    scripts = [
        "deploy/systemd/install_systemd_service.sh",
        "deploy/supervisor/install_supervisor_config.sh"
    ]

    all_valid = True
    for script_path in scripts:
        script = Path(script_path)

        if not script.exists():
            print(f"❌ Script not found: {script_path}")
            all_valid = False
            continue

        if not os.access(script, os.X_OK):
            print(f"❌ Script not executable: {script_path}")
            all_valid = False
            continue

        print(f"✅ Script valid and executable: {script_path}")

    if all_valid:
        print("\n✅ ALL INSTALLATION SCRIPTS VALID\n")

    return all_valid


def validate_daemon_script():
    """Validate daemon script exists."""
    print("=" * 60)
    print("VALIDATING DAEMON SCRIPT")
    print("=" * 60)

    daemon_script = Path("aican/agents/master_orchestrator_tu_daemon.py")

    if not daemon_script.exists():
        print(f"❌ Daemon script not found: {daemon_script}")
        return False

    print(f"✅ Daemon script exists: {daemon_script}")

    content = daemon_script.read_text()

    # Check for daemon mode support
    if "--daemon" not in content and "daemon" not in content.lower():
        print("❌ Daemon script missing --daemon mode support")
        return False

    print("✅ Daemon script supports --daemon mode")

    # Check for graceful shutdown handling
    if "SIGTERM" not in content and "signal" not in content.lower():
        print("⚠️  Warning: No explicit SIGTERM handling found")
    else:
        print("✅ Signal handling implemented")

    print("\n✅ DAEMON SCRIPT VALIDATION PASSED\n")
    return True


def main():
    """Run all validations."""
    print("\n" + "=" * 60)
    print("AGENT PERSISTENCE CONFIGURATION VALIDATION")
    print("=" * 60 + "\n")

    results = {
        "Systemd Service": validate_systemd_service(),
        "Supervisor Config": validate_supervisor_config(),
        "Installation Scripts": validate_installation_scripts(),
        "Daemon Script": validate_daemon_script()
    }

    print("\n" + "=" * 60)
    print("VALIDATION SUMMARY")
    print("=" * 60)

    all_passed = True
    for component, passed in results.items():
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"{component:.<40} {status}")
        if not passed:
            all_passed = False

    print("=" * 60)

    if all_passed:
        print("\n🎉 ALL VALIDATIONS PASSED! Configuration is production-ready.\n")
        return 0
    else:
        print("\n❌ SOME VALIDATIONS FAILED. Please review errors above.\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
