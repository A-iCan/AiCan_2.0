"""
P1 Persistence Hardening: Supervisor Configuration Validation Test

Scientific Mode: Validates that the Supervisor configuration exists and has
valid format, ensuring agent persistence infrastructure is present.

This test guarantees the configuration is present, even if not yet deployed.
"""

import os
import configparser
from pathlib import Path
import pytest


@pytest.fixture
def supervisor_config_path():
    """Path to Supervisor configuration file"""
    repo_root = Path(__file__).parent.parent
    return repo_root / "config" / "devage" / "supervisord.conf"


@pytest.fixture
def supervisor_config(supervisor_config_path):
    """Parse Supervisor configuration"""
    if not supervisor_config_path.exists():
        pytest.skip(f"Supervisor config not found: {supervisor_config_path}")
    
    config = configparser.ConfigParser()
    config.read(supervisor_config_path)
    return config


class TestSupervisorPersistence:
    """Test suite for Supervisor persistence configuration"""
    
    def test_config_file_exists(self, supervisor_config_path):
        """P1: Supervisor configuration file must exist"""
        assert supervisor_config_path.exists(), \
            f"Supervisor config missing: {supervisor_config_path}"
    
    def test_config_valid_format(self, supervisor_config):
        """P1: Supervisor configuration must be valid INI format"""
        # If we can parse it, format is valid
        assert supervisor_config.sections(), "Config has no sections"
    
    def test_core_monetization_agents_configured(self, supervisor_config):
        """P1: Core monetization agents must be configured"""
        required_programs = [
            "program:taa_monetization_agent",
            "program:gumroad_sale_listener",
            "program:master_orchestrator_tu",
        ]
        
        for program in required_programs:
            assert program in supervisor_config, \
                f"Required program missing: {program}"
    
    def test_autostart_enabled_for_core_agents(self, supervisor_config):
        """P1: Core agents must have autostart=true for persistence"""
        core_programs = [
            "program:taa_monetization_agent",
            "program:gumroad_sale_listener",
            "program:master_orchestrator_tu",
        ]
        
        for program in core_programs:
            if program in supervisor_config:
                autostart = supervisor_config[program].get("autostart", "false")
                assert autostart.lower() == "true", \
                    f"{program} must have autostart=true for persistence"
    
    def test_autorestart_enabled_for_core_agents(self, supervisor_config):
        """P1: Core agents must have autorestart=true for resilience"""
        core_programs = [
            "program:taa_monetization_agent",
            "program:gumroad_sale_listener",
            "program:master_orchestrator_tu",
        ]
        
        for program in core_programs:
            if program in supervisor_config:
                autorestart = supervisor_config[program].get("autorestart", "false")
                assert autorestart.lower() == "true", \
                    f"{program} must have autorestart=true for resilience"
    
    def test_logging_configured(self, supervisor_config):
        """P1: All programs must have logging configured"""
        for section in supervisor_config.sections():
            if section.startswith("program:"):
                has_stdout = "stdout_logfile" in supervisor_config[section]
                has_stderr = "stderr_logfile" in supervisor_config[section]
                assert has_stdout or has_stderr, \
                    f"{section} must have logging configured"
    
    def test_environment_variables_set(self, supervisor_config):
        """P1: Core agents must have PYTHONUNBUFFERED set"""
        core_programs = [
            "program:taa_monetization_agent",
            "program:gumroad_sale_listener",
            "program:master_orchestrator_tu",
        ]
        
        for program in core_programs:
            if program in supervisor_config:
                env = supervisor_config[program].get("environment", "")
                assert "PYTHONUNBUFFERED" in env, \
                    f"{program} must set PYTHONUNBUFFERED in environment"
    
    def test_groups_configured(self, supervisor_config):
        """P1: Agent groups must be configured for management"""
        required_groups = [
            "group:monetization_agents",
            "group:orchestration_agents",
        ]
        
        for group in required_groups:
            assert group in supervisor_config, \
                f"Required group missing: {group}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

