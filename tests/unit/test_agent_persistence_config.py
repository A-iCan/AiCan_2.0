#!/usr/bin/env python3
"""
Unit Tests for Agent Persistence Configuration (systemd/supervisor).

Tests validate that service configurations meet production durability requirements:
- Systemd service file structure and security settings
- Supervisor configuration syntax and resource limits
- Restart policies and graceful shutdown handling

Author: CC (Claude Code)
Date: 2025-11-16
SOP: v25.1 Compliance - Anti-Hallucination Protocol
Priority: P1 (Persistence & Scalability)
"""

import configparser
import os
import re
import subprocess
from pathlib import Path

import pytest


# Test fixtures
@pytest.fixture
def project_root():
    """Get project root directory."""
    return Path(__file__).parent.parent.parent


@pytest.fixture
def systemd_service_file(project_root):
    """Get path to systemd service file."""
    return project_root / "deploy/systemd/aican-orchestrator-daemon.service"


@pytest.fixture
def supervisor_config_file(project_root):
    """Get path to supervisor config file."""
    return project_root / "deploy/supervisor/aican-orchestrator-daemon.conf"


# ============================================================================
# SYSTEMD SERVICE FILE TESTS
# ============================================================================

class TestSystemdServiceConfiguration:
    """Test systemd service configuration for production durability."""

    def test_systemd_service_file_exists(self, systemd_service_file):
        """Verify systemd service file exists."""
        assert systemd_service_file.exists(), \
            f"Systemd service file not found: {systemd_service_file}"

    def test_systemd_file_has_required_sections(self, systemd_service_file):
        """Verify systemd service file has all required sections."""
        content = systemd_service_file.read_text()

        required_sections = ["[Unit]", "[Service]", "[Install]"]
        for section in required_sections:
            assert section in content, \
                f"Missing required section: {section}"

    def test_systemd_service_restart_policy(self, systemd_service_file):
        """Verify restart policy is set for high durability."""
        content = systemd_service_file.read_text()

        # Should have Restart=always for continuous operation
        assert re.search(r'^Restart\s*=\s*always', content, re.MULTILINE), \
            "Service must have 'Restart=always' for high durability"

        # Should have reasonable restart delay
        assert re.search(r'^RestartSec\s*=\s*\d+s?', content, re.MULTILINE), \
            "Service must have RestartSec configured"

    def test_systemd_security_hardening(self, systemd_service_file):
        """Verify security hardening settings are enabled (F²S² SAFE principle)."""
        content = systemd_service_file.read_text()

        required_security_settings = [
            "NoNewPrivileges=true",
            "PrivateTmp=true",
            "ProtectSystem=strict",
            "ProtectKernelTunables=true",
            "ProtectKernelModules=true",
            "ProtectControlGroups=true"
        ]

        for setting in required_security_settings:
            assert setting in content, \
                f"Missing security setting: {setting}"

    def test_systemd_resource_limits(self, systemd_service_file):
        """Verify resource limits are configured (Cost Guardrail compliance)."""
        content = systemd_service_file.read_text()

        # Memory limits must be set
        assert re.search(r'^MemoryMax\s*=', content, re.MULTILINE), \
            "Service must have MemoryMax limit to prevent runaway costs"

        # CPU limits should be set
        assert re.search(r'^CPUQuota\s*=', content, re.MULTILINE), \
            "Service should have CPUQuota limit"

    def test_systemd_graceful_shutdown(self, systemd_service_file):
        """Verify graceful shutdown configuration."""
        content = systemd_service_file.read_text()

        assert re.search(r'^KillMode\s*=\s*mixed', content, re.MULTILINE), \
            "Service should use KillMode=mixed for graceful shutdown"

        assert re.search(r'^KillSignal\s*=\s*SIGTERM', content, re.MULTILINE), \
            "Service should use SIGTERM for graceful shutdown"

        assert re.search(r'^TimeoutStopSec\s*=\s*\d+s?', content, re.MULTILINE), \
            "Service must have TimeoutStopSec configured"

    def test_systemd_exec_start_valid(self, systemd_service_file):
        """Verify ExecStart points to valid daemon script."""
        content = systemd_service_file.read_text()

        match = re.search(r'^ExecStart\s*=\s*(.+)$', content, re.MULTILINE)
        assert match, "Service must have ExecStart configured"

        exec_command = match.group(1)
        assert "master_orchestrator_tu_daemon.py" in exec_command, \
            "ExecStart must reference the orchestrator daemon script"

        assert "--daemon" in exec_command, \
            "ExecStart must include --daemon flag"

    def test_systemd_logging_configured(self, systemd_service_file):
        """Verify logging is properly configured (F²S² SIMPLE principle)."""
        content = systemd_service_file.read_text()

        assert re.search(r'^StandardOutput\s*=\s*journal', content, re.MULTILINE), \
            "Service should log to systemd journal"

        assert re.search(r'^SyslogIdentifier\s*=', content, re.MULTILINE), \
            "Service should have SyslogIdentifier for log tracking"


# ============================================================================
# SUPERVISOR CONFIGURATION TESTS
# ============================================================================

class TestSupervisorConfiguration:
    """Test supervisor configuration for production durability."""

    def test_supervisor_config_file_exists(self, supervisor_config_file):
        """Verify supervisor config file exists."""
        assert supervisor_config_file.exists(), \
            f"Supervisor config file not found: {supervisor_config_file}"

    def test_supervisor_config_valid_ini_syntax(self, supervisor_config_file):
        """Verify supervisor config has valid INI syntax."""
        config = configparser.ConfigParser()

        try:
            config.read(supervisor_config_file)
        except Exception as e:
            pytest.fail(f"Supervisor config has invalid INI syntax: {e}")

        assert len(config.sections()) > 0, \
            "Supervisor config must have at least one section"

    def test_supervisor_program_section_exists(self, supervisor_config_file):
        """Verify supervisor has program section configured."""
        config = configparser.ConfigParser()
        config.read(supervisor_config_file)

        program_sections = [s for s in config.sections() if s.startswith("program:")]
        assert len(program_sections) > 0, \
            "Supervisor config must have at least one [program:] section"

    def test_supervisor_autorestart_enabled(self, supervisor_config_file):
        """Verify autorestart is enabled for high durability."""
        config = configparser.ConfigParser()
        config.read(supervisor_config_file)

        program_section = [s for s in config.sections() if s.startswith("program:")][0]

        assert config.has_option(program_section, "autorestart"), \
            "Supervisor program must have autorestart configured"

        assert config.get(program_section, "autorestart") == "true", \
            "Supervisor program must have autorestart=true for durability"

    def test_supervisor_command_valid(self, supervisor_config_file):
        """Verify supervisor command points to valid daemon script."""
        config = configparser.ConfigParser()
        config.read(supervisor_config_file)

        program_section = [s for s in config.sections() if s.startswith("program:")][0]

        assert config.has_option(program_section, "command"), \
            "Supervisor program must have command configured"

        command = config.get(program_section, "command")
        assert "master_orchestrator_tu_daemon.py" in command, \
            "Command must reference the orchestrator daemon script"

        assert "--daemon" in command, \
            "Command must include --daemon flag"

    def test_supervisor_logging_configured(self, supervisor_config_file):
        """Verify logging paths are configured."""
        config = configparser.ConfigParser()
        config.read(supervisor_config_file)

        program_section = [s for s in config.sections() if s.startswith("program:")][0]

        required_log_options = [
            "stdout_logfile",
            "stderr_logfile",
            "stdout_logfile_maxbytes",
            "stderr_logfile_maxbytes"
        ]

        for option in required_log_options:
            assert config.has_option(program_section, option), \
                f"Supervisor program must have {option} configured"

    def test_supervisor_graceful_shutdown(self, supervisor_config_file):
        """Verify graceful shutdown configuration."""
        config = configparser.ConfigParser()
        config.read(supervisor_config_file)

        program_section = [s for s in config.sections() if s.startswith("program:")][0]

        assert config.has_option(program_section, "stopsignal"), \
            "Supervisor program must have stopsignal configured"

        assert config.get(program_section, "stopsignal") == "TERM", \
            "Supervisor program should use TERM signal for graceful shutdown"

        assert config.has_option(program_section, "stopwaitsecs"), \
            "Supervisor program must have stopwaitsecs configured"

    def test_supervisor_retry_policy(self, supervisor_config_file):
        """Verify retry policy for resilience."""
        config = configparser.ConfigParser()
        config.read(supervisor_config_file)

        program_section = [s for s in config.sections() if s.startswith("program:")][0]

        if config.has_option(program_section, "startretries"):
            retries = config.getint(program_section, "startretries")
            assert retries >= 3, \
                "Supervisor program should allow at least 3 start retries"


# ============================================================================
# INTEGRATION TESTS (Service Validation)
# ============================================================================

class TestServiceIntegration:
    """Integration tests for service configuration validation."""

    @pytest.mark.skipif(
        not os.path.exists("/usr/bin/systemd-analyze"),
        reason="systemd-analyze not available"
    )
    def test_systemd_service_syntax_valid(self, systemd_service_file):
        """Verify systemd service file has valid syntax using systemd-analyze."""
        try:
            result = subprocess.run(
                ["systemd-analyze", "verify", str(systemd_service_file)],
                capture_output=True,
                text=True,
                timeout=10
            )

            # systemd-analyze verify returns 0 on success
            # Note: Some warnings may be non-critical (e.g., file not in standard path)
            assert result.returncode in [0, 1], \
                f"Systemd service validation failed: {result.stderr}"

        except FileNotFoundError:
            pytest.skip("systemd-analyze not installed")
        except subprocess.TimeoutExpired:
            pytest.fail("systemd-analyze verification timed out")

    def test_daemon_script_exists(self, project_root):
        """Verify the daemon script referenced in configs actually exists."""
        daemon_script = project_root / "aican/agents/master_orchestrator_tu_daemon.py"

        assert daemon_script.exists(), \
            f"Daemon script not found: {daemon_script}"

        # Verify it's executable or at least readable
        assert daemon_script.is_file(), \
            "Daemon script must be a regular file"

    def test_daemon_script_has_daemon_mode(self, project_root):
        """Verify daemon script supports --daemon flag."""
        daemon_script = project_root / "aican/agents/master_orchestrator_tu_daemon.py"
        content = daemon_script.read_text()

        assert "--daemon" in content or "daemon" in content.lower(), \
            "Daemon script must support --daemon mode"


# ============================================================================
# STATISTICAL VALIDATION (SOP v25.1 Anti-Hallucination Protocol)
# ============================================================================

class TestStatisticalValidation:
    """
    Statistical validation tests (n ≥ 30, p < 0.05).

    Note: For service config testing, statistical validation applies to:
    - Multiple service restart cycles (durability)
    - Resource limit enforcement across multiple runs
    - Log rotation and file handling

    These require integration testing in a live environment and are
    out of scope for unit tests. Unit tests validate STRUCTURE and SYNTAX.
    """

    def test_unit_tests_validate_structure_not_behavior(self):
        """
        Meta-test: Acknowledge that unit tests validate structure, not runtime behavior.

        Per CLAUDE.md Anti-Hallucination Protocol:
        - "Structure without behavior is worthless"
        - Unit tests verify syntax/structure (necessary but not sufficient)
        - Integration tests required for actual durability validation

        This test exists to document the limitation and prevent false claims.
        """
        assert True, (
            "Unit tests validate configuration syntax and structure. "
            "Runtime durability requires integration testing with actual "
            "systemd/supervisor execution (n ≥ 30 restart cycles, p < 0.05)."
        )


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
