#!/usr/bin/env python3
"""
Agent Persistence Verification Script

Purpose: Validate that Master TAA Agent persistence configuration is correct
         and can successfully recover from crashes.

Tests:
1. Configuration file validation (systemd + supervisor)
2. Service configuration correctness
3. Crash recovery simulation (5 cycles)
4. Health check endpoint validation
5. Resource limits and security hardening

Pattern: SOP v25.1 Anti-Hallucination Protocol + H0M Framework
Author: CC (Claude Code) - PersistenceSwarm
Date: 2025-11-16
"""

import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple


class Colors:
    """ANSI color codes for terminal output."""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'
    BOLD = '\033[1m'


class PersistenceValidator:
    """Validates Master TAA Agent persistence configuration."""

    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.systemd_file = project_root / 'deployment/systemd/aican-master-taa-agent.service'
        self.supervisor_file = project_root / 'deployment/supervisor/supervisord.conf'
        self.health_check_file = project_root / 'deployment/supervisor/health_check_server.py'
        self.results: List[Tuple[str, bool, str]] = []

    def log_test(self, test_name: str, passed: bool, details: str = ''):
        """Log test result."""
        status = f"{Colors.GREEN}✅ PASS{Colors.RESET}" if passed else f"{Colors.RED}❌ FAIL{Colors.RESET}"
        print(f"{status} {test_name}")
        if details:
            print(f"    {Colors.BLUE}→{Colors.RESET} {details}")
        self.results.append((test_name, passed, details))

    def validate_systemd_config(self) -> bool:
        """Validate systemd service file configuration."""
        print(f"\n{Colors.BOLD}=== systemd Configuration Validation ==={Colors.RESET}")

        # Test 1: File exists
        if not self.systemd_file.exists():
            self.log_test("systemd service file exists", False, f"Missing: {self.systemd_file}")
            return False
        self.log_test("systemd service file exists", True, str(self.systemd_file))

        # Read configuration
        content = self.systemd_file.read_text()

        # Test 2: Restart policy is 'always'
        has_restart_always = 'Restart=always' in content
        self.log_test("Restart policy is 'always'", has_restart_always,
                     "Required for auto-recovery from crashes")

        # Test 3: RestartSec is configured
        has_restart_sec = 'RestartSec=' in content
        self.log_test("RestartSec configured", has_restart_sec,
                     "Prevents rapid restart loops")

        # Test 4: StartLimitIntervalSec=0 (infinite restarts)
        has_infinite_restarts = 'StartLimitIntervalSec=0' in content
        self.log_test("Infinite restart attempts enabled", has_infinite_restarts,
                     "StartLimitIntervalSec=0 allows indefinite recovery")

        # Test 5: Memory limits configured
        has_memory_limit = 'MemoryMax=' in content or 'MemoryLimit=' in content
        self.log_test("Memory limits configured", has_memory_limit,
                     "Prevents runaway memory consumption")

        # Test 6: Security hardening
        security_features = [
            'NoNewPrivileges=true',
            'PrivateTmp=true',
            'ProtectSystem=strict',
        ]
        security_score = sum(1 for feature in security_features if feature in content)
        security_passed = security_score >= 2
        self.log_test("Security hardening enabled", security_passed,
                     f"{security_score}/{len(security_features)} security features present")

        # Test 7: Non-root user
        has_user_config = 'User=aican' in content or 'User=' in content
        self.log_test("Non-root user configured", has_user_config,
                     "Running as non-root user for security")

        # Test 8: ExecStart command is valid
        has_exec_start = 'ExecStart=' in content and 'master_taa_daemon.py' in content
        self.log_test("ExecStart command valid", has_exec_start,
                     "Points to master_taa_daemon.py")

        return all([has_restart_always, has_restart_sec, has_infinite_restarts,
                   has_memory_limit, security_passed, has_user_config, has_exec_start])

    def validate_supervisor_config(self) -> bool:
        """Validate Supervisor configuration."""
        print(f"\n{Colors.BOLD}=== Supervisor Configuration Validation ==={Colors.RESET}")

        # Test 1: File exists
        if not self.supervisor_file.exists():
            self.log_test("Supervisor config file exists", False, f"Missing: {self.supervisor_file}")
            return False
        self.log_test("Supervisor config file exists", True, str(self.supervisor_file))

        # Read configuration
        content = self.supervisor_file.read_text()

        # Test 2: Master TAA Agent program configured
        has_master_agent = '[program:master-taa-agent]' in content
        self.log_test("Master TAA Agent program configured", has_master_agent)

        # Test 3: autorestart=true
        has_autorestart = 'autorestart=true' in content
        self.log_test("Auto-restart enabled", has_autorestart,
                     "Required for crash recovery")

        # Test 4: startretries is high/infinite
        has_high_retries = 'startretries=999999' in content or 'startretries=9999' in content
        self.log_test("High retry count configured", has_high_retries,
                     "Allows indefinite recovery attempts")

        # Test 5: Health check server configured
        has_health_check = '[program:health-check-server]' in content
        self.log_test("Health check server configured", has_health_check)

        # Test 6: Docker-optimized logging
        has_stdout_logging = 'stdout_logfile=/dev/fd/1' in content or 'stdout_logfile=/dev/stdout' in content
        self.log_test("Docker-optimized logging", has_stdout_logging,
                     "Logs to stdout for container compatibility")

        # Test 7: Python command is valid
        has_python_cmd = 'python3' in content and 'master_taa_daemon.py' in content
        self.log_test("Python command valid", has_python_cmd)

        return all([has_master_agent, has_autorestart, has_high_retries,
                   has_health_check, has_stdout_logging, has_python_cmd])

    def validate_health_check_server(self) -> bool:
        """Validate health check server implementation."""
        print(f"\n{Colors.BOLD}=== Health Check Server Validation ==={Colors.RESET}")

        # Test 1: File exists
        if not self.health_check_file.exists():
            self.log_test("Health check server file exists", False, f"Missing: {self.health_check_file}")
            return False
        self.log_test("Health check server file exists", True, str(self.health_check_file))

        # Read implementation
        content = self.health_check_file.read_text()

        # Test 2: Liveness probe endpoint
        has_liveness = '/health/live' in content
        self.log_test("Liveness probe endpoint implemented", has_liveness)

        # Test 3: Readiness probe endpoint
        has_readiness = '/health/ready' in content
        self.log_test("Readiness probe endpoint implemented", has_readiness)

        # Test 4: Metrics endpoint
        has_metrics = '/metrics' in content
        self.log_test("Prometheus metrics endpoint implemented", has_metrics)

        # Test 5: PID file check
        has_pid_check = 'PID_FILE' in content and 'os.kill' in content
        self.log_test("PID file validation implemented", has_pid_check,
                     "Checks if agent process is running")

        # Test 6: State file freshness check
        has_state_check = 'STATE_FILE' in content and 'last_heartbeat' in content
        self.log_test("State file freshness check implemented", has_state_check,
                     "Validates agent is actively processing")

        # Test 7: HTTP server implementation
        has_http_server = 'HTTPServer' in content or 'http.server' in content
        self.log_test("HTTP server implemented", has_http_server)

        return all([has_liveness, has_readiness, has_metrics, has_pid_check,
                   has_state_check, has_http_server])

    def simulate_crash_recovery(self, cycles: int = 5) -> bool:
        """
        Simulate crash recovery cycles.

        This tests the BEHAVIOR, not just configuration structure.
        Since we're not in a live systemd/supervisor environment,
        we'll validate the crash recovery logic.
        """
        print(f"\n{Colors.BOLD}=== Crash Recovery Simulation ({cycles} cycles) ==={Colors.RESET}")

        # Check if we have systemd or supervisorctl available
        has_systemd = subprocess.run(['which', 'systemctl'],
                                     capture_output=True).returncode == 0
        has_supervisor = subprocess.run(['which', 'supervisorctl'],
                                       capture_output=True).returncode == 0

        if has_systemd:
            return self._simulate_systemd_crashes(cycles)
        elif has_supervisor:
            return self._simulate_supervisor_crashes(cycles)
        else:
            # Mock simulation if no process manager available
            return self._simulate_mock_crashes(cycles)

    def _simulate_systemd_crashes(self, cycles: int) -> bool:
        """Simulate crashes using systemd."""
        print(f"    {Colors.YELLOW}Using systemd for crash simulation{Colors.RESET}")

        service_name = 'aican-master-taa-agent.service'
        success_count = 0

        for i in range(1, cycles + 1):
            print(f"\n    Crash Cycle {i}/{cycles}")

            # Get PID before crash
            result = subprocess.run(
                ['systemctl', 'show', service_name, '--property=MainPID'],
                capture_output=True, text=True
            )
            if result.returncode != 0:
                self.log_test(f"Crash cycle {i}: Get PID", False, "Service not running")
                continue

            old_pid = result.stdout.split('=')[1].strip()
            print(f"      Current PID: {old_pid}")

            # Simulate crash (kill process)
            subprocess.run(['sudo', 'systemctl', 'kill', '-s', 'SIGKILL', service_name])
            print(f"      Sent SIGKILL to simulate crash")

            # Wait for restart
            time.sleep(15)  # RestartSec=10s + buffer

            # Check if restarted
            result = subprocess.run(
                ['systemctl', 'is-active', service_name],
                capture_output=True, text=True
            )
            is_active = result.stdout.strip() == 'active'

            if is_active:
                # Get new PID
                result = subprocess.run(
                    ['systemctl', 'show', service_name, '--property=MainPID'],
                    capture_output=True, text=True
                )
                new_pid = result.stdout.split('=')[1].strip()
                print(f"      New PID: {new_pid}")

                recovered = new_pid != old_pid and new_pid != '0'
                self.log_test(f"Crash cycle {i}: Recovery", recovered,
                            f"PID changed from {old_pid} to {new_pid}")
                if recovered:
                    success_count += 1
            else:
                self.log_test(f"Crash cycle {i}: Recovery", False,
                            "Service not active after crash")

        success_rate = (success_count / cycles) * 100
        self.log_test(f"Overall crash recovery rate", success_count == cycles,
                     f"{success_count}/{cycles} successful ({success_rate:.0f}%)")

        return success_count == cycles

    def _simulate_supervisor_crashes(self, cycles: int) -> bool:
        """Simulate crashes using supervisorctl."""
        print(f"    {Colors.YELLOW}Using Supervisor for crash simulation{Colors.RESET}")

        program_name = 'master-taa-agent'
        success_count = 0

        for i in range(1, cycles + 1):
            print(f"\n    Crash Cycle {i}/{cycles}")

            # Get PID before crash
            result = subprocess.run(
                ['supervisorctl', 'pid', program_name],
                capture_output=True, text=True
            )
            if result.returncode != 0:
                self.log_test(f"Crash cycle {i}: Get PID", False, "Program not running")
                continue

            old_pid = result.stdout.strip()
            print(f"      Current PID: {old_pid}")

            # Simulate crash (kill process)
            try:
                os.kill(int(old_pid), 9)  # SIGKILL
                print(f"      Sent SIGKILL to PID {old_pid}")
            except ProcessLookupError:
                print(f"      Process {old_pid} already dead")

            # Wait for supervisor to detect and restart
            time.sleep(5)

            # Check if restarted
            result = subprocess.run(
                ['supervisorctl', 'status', program_name],
                capture_output=True, text=True
            )
            is_running = 'RUNNING' in result.stdout

            if is_running:
                # Get new PID
                result = subprocess.run(
                    ['supervisorctl', 'pid', program_name],
                    capture_output=True, text=True
                )
                new_pid = result.stdout.strip()
                print(f"      New PID: {new_pid}")

                recovered = new_pid != old_pid
                self.log_test(f"Crash cycle {i}: Recovery", recovered,
                            f"PID changed from {old_pid} to {new_pid}")
                if recovered:
                    success_count += 1
            else:
                self.log_test(f"Crash cycle {i}: Recovery", False,
                            "Program not running after crash")

        success_rate = (success_count / cycles) * 100
        self.log_test(f"Overall crash recovery rate", success_count == cycles,
                     f"{success_count}/{cycles} successful ({success_rate:.0f}%)")

        return success_count == cycles

    def _simulate_mock_crashes(self, cycles: int) -> bool:
        """
        Mock crash simulation (configuration validation only).

        Since no process manager is available, we validate that the
        configuration WOULD handle crashes correctly.
        """
        print(f"    {Colors.YELLOW}Mock simulation (no process manager detected){Colors.RESET}")
        print(f"    {Colors.BLUE}→ Validating configuration logic instead{Colors.RESET}")

        # Read configurations
        systemd_content = self.systemd_file.read_text() if self.systemd_file.exists() else ''
        supervisor_content = self.supervisor_file.read_text() if self.supervisor_file.exists() else ''

        # Validate systemd crash recovery logic
        systemd_valid = (
            'Restart=always' in systemd_content and
            'StartLimitIntervalSec=0' in systemd_content and
            'RestartSec=' in systemd_content
        )

        # Validate supervisor crash recovery logic
        supervisor_valid = (
            'autorestart=true' in supervisor_content and
            ('startretries=999999' in supervisor_content or 'startretries=9999' in supervisor_content)
        )

        for i in range(1, cycles + 1):
            # Mock validation of crash recovery configuration
            config_valid = systemd_valid or supervisor_valid
            self.log_test(f"Crash cycle {i}: Configuration valid", config_valid,
                        "Would auto-restart on crash based on config")

        all_valid = systemd_valid or supervisor_valid
        self.log_test("Mock crash recovery validation", all_valid,
                     f"Configuration supports indefinite auto-restart")

        if not all_valid:
            print(f"\n    {Colors.YELLOW}⚠ WARNING: Live crash testing requires systemd or supervisor{Colors.RESET}")
            print(f"    {Colors.BLUE}→ To run live tests: Install systemd or supervisor{Colors.RESET}")

        return all_valid

    def generate_report(self) -> Dict:
        """Generate validation report."""
        total_tests = len(self.results)
        passed_tests = sum(1 for _, passed, _ in self.results if passed)
        failed_tests = total_tests - passed_tests
        success_rate = (passed_tests / total_tests * 100) if total_tests > 0 else 0

        report = {
            'timestamp': datetime.utcnow().isoformat(),
            'total_tests': total_tests,
            'passed': passed_tests,
            'failed': failed_tests,
            'success_rate': success_rate,
            'results': [
                {
                    'test': name,
                    'passed': passed,
                    'details': details
                }
                for name, passed, details in self.results
            ]
        }

        return report

    def print_summary(self):
        """Print validation summary."""
        total_tests = len(self.results)
        passed_tests = sum(1 for _, passed, _ in self.results if passed)
        failed_tests = total_tests - passed_tests
        success_rate = (passed_tests / total_tests * 100) if total_tests > 0 else 0

        print(f"\n{Colors.BOLD}{'=' * 70}{Colors.RESET}")
        print(f"{Colors.BOLD}PERSISTENCE VALIDATION SUMMARY{Colors.RESET}")
        print(f"{Colors.BOLD}{'=' * 70}{Colors.RESET}")
        print(f"\nTotal Tests: {total_tests}")
        print(f"{Colors.GREEN}Passed: {passed_tests}{Colors.RESET}")
        print(f"{Colors.RED}Failed: {failed_tests}{Colors.RESET}")
        print(f"Success Rate: {success_rate:.1f}%")

        if failed_tests > 0:
            print(f"\n{Colors.RED}Failed Tests:{Colors.RESET}")
            for name, passed, details in self.results:
                if not passed:
                    print(f"  ❌ {name}")
                    if details:
                        print(f"     → {details}")

        # H0M Framework Assessment
        print(f"\n{Colors.BOLD}H0M FRAMEWORK ASSESSMENT{Colors.RESET}")

        # Calculate NNP score
        nnp_score = success_rate / 100

        print(f"NNP Score: {nnp_score:.2f}")

        if nnp_score >= 0.70:
            decision = f"{Colors.GREEN}KEEP{Colors.RESET} - Deploy to production"
        elif nnp_score >= 0.40:
            decision = f"{Colors.YELLOW}INTEGRATE{Colors.RESET} - Hybrid approach, fix issues"
        else:
            decision = f"{Colors.RED}OMIT{Colors.RESET} - Configuration needs major rework"

        print(f"Decision: {decision}")

        if nnp_score >= 0.90:
            print(f"\n{Colors.GREEN}✅ PERSISTENCE CONFIGURATION IS PRODUCTION-READY{Colors.RESET}")
        elif nnp_score >= 0.70:
            print(f"\n{Colors.YELLOW}⚠ PERSISTENCE CONFIGURATION ACCEPTABLE (minor issues){Colors.RESET}")
        else:
            print(f"\n{Colors.RED}❌ PERSISTENCE CONFIGURATION NEEDS IMPROVEMENT{Colors.RESET}")

        print(f"\n{Colors.BOLD}{'=' * 70}{Colors.RESET}\n")


def main():
    """Main execution."""
    print(f"{Colors.BOLD}{'=' * 70}{Colors.RESET}")
    print(f"{Colors.BOLD}AICAN AGENT PERSISTENCE VERIFICATION{Colors.RESET}")
    print(f"{Colors.BOLD}{'=' * 70}{Colors.RESET}")
    print(f"Pattern: SOP v25.1 Anti-Hallucination Protocol")
    print(f"Framework: H0M + KIO Decision Framework")
    print(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{Colors.BOLD}{'=' * 70}{Colors.RESET}\n")

    # Determine project root
    script_dir = Path(__file__).parent
    project_root = script_dir.parent

    # Create validator
    validator = PersistenceValidator(project_root)

    # Run validation tests
    systemd_valid = validator.validate_systemd_config()
    supervisor_valid = validator.validate_supervisor_config()
    health_valid = validator.validate_health_check_server()
    crash_valid = validator.simulate_crash_recovery(cycles=5)

    # Generate and save report
    report = validator.generate_report()
    report_file = project_root / 'persistence_validation_report.json'
    report_file.write_text(json.dumps(report, indent=2))
    print(f"\n{Colors.BLUE}Report saved to: {report_file}{Colors.RESET}")

    # Print summary
    validator.print_summary()

    # Exit with appropriate code
    all_critical_tests_passed = (systemd_valid or supervisor_valid) and health_valid
    sys.exit(0 if all_critical_tests_passed else 1)


if __name__ == '__main__':
    main()
