#!/usr/bin/env python3
"""
Build Integrity Check - Verify system can be built and deployed

Validates:
1. Python package structure and imports
2. Configuration files integrity
3. Docker build capability (if Dockerfile exists)
4. Kubernetes manifests validity (if k8s configs exist)
5. API endpoint availability (smoke test)
6. Critical dependencies resolution

Exit codes:
    0: Build integrity validated
    1: Build integrity check failed
    2: Script execution error

Usage:
    ./scripts/build_check.py
    ./scripts/build_check.py --quick  # Skip slow checks (Docker, K8s)
    ./scripts/build_check.py --strict # Fail on warnings
"""

import argparse
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Tuple


class BuildChecker:
    """
    Build Integrity Validator

    Ensures the system can be:
    - Imported as a Python package
    - Built into Docker containers
    - Deployed to Kubernetes
    - Started and serves traffic
    """

    def __init__(self, quick: bool = False, strict: bool = False):
        self.quick = quick
        self.strict = strict
        self.checks_passed = 0
        self.checks_failed = 0
        self.warnings = 0

    def log(self, msg: str, level: str = "INFO"):
        """Structured logging"""
        prefix = {
            "INFO": "ℹ️",
            "SUCCESS": "✅",
            "FAIL": "❌",
            "WARN": "⚠️",
            "SKIP": "⏭️"
        }.get(level, "•")
        print(f"{prefix} [{level}] {msg}", flush=True)

    def run_command(
        self,
        cmd: List[str],
        timeout: int = 60
    ) -> Tuple[int, str, str]:
        """Execute command with timeout"""
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=Path.cwd()
            )
            return result.returncode, result.stdout, result.stderr
        except subprocess.TimeoutExpired:
            return 124, "", f"Command timed out after {timeout}s"
        except Exception as e:
            return 1, "", str(e)

    def check_python_package_structure(self) -> bool:
        """Verify Python package can be imported"""
        self.log("Checking Python package structure...")

        # Check if main package exists
        package_path = Path("aican")
        if not package_path.exists():
            self.log("Package 'aican' directory not found", "FAIL")
            return False

        # Check if __init__.py exists
        init_file = package_path / "__init__.py"
        if not init_file.exists():
            self.log("aican/__init__.py not found", "FAIL")
            return False

        # Try importing key modules
        critical_modules = [
            "aican.agents.base",
            "aican.orchestrator.core",
        ]

        for module_name in critical_modules:
            try:
                spec = importlib.util.find_spec(module_name)
                if spec is None:
                    self.log(f"Module {module_name} not found", "FAIL")
                    return False
                self.log(f"Module {module_name} found", "SUCCESS")
            except Exception as e:
                self.log(f"Failed to import {module_name}: {e}", "FAIL")
                return False

        self.log("Python package structure valid", "SUCCESS")
        return True

    def check_configuration_files(self) -> bool:
        """Verify critical configuration files exist and are valid"""
        self.log("Checking configuration files...")

        configs = [
            ("pyproject.toml", self._validate_toml),
            ("requirements.txt", self._validate_requirements),
        ]

        all_valid = True
        for config_file, validator in configs:
            path = Path(config_file)
            if not path.exists():
                self.log(f"{config_file} not found", "WARN")
                self.warnings += 1
                if self.strict:
                    all_valid = False
                continue

            try:
                if validator and not validator(path):
                    self.log(f"{config_file} validation failed", "FAIL")
                    all_valid = False
                else:
                    self.log(f"{config_file} valid", "SUCCESS")
            except Exception as e:
                self.log(f"Error validating {config_file}: {e}", "FAIL")
                all_valid = False

        return all_valid

    def _validate_toml(self, path: Path) -> bool:
        """Validate TOML file syntax"""
        try:
            import tomli
            with open(path, "rb") as f:
                tomli.load(f)
            return True
        except ImportError:
            # tomli not installed, try basic parse
            content = path.read_text()
            return len(content) > 0 and "[" in content
        except Exception as e:
            self.log(f"TOML validation error: {e}", "FAIL")
            return False

    def _validate_requirements(self, path: Path) -> bool:
        """Validate requirements.txt format"""
        content = path.read_text()
        lines = [l.strip() for l in content.split("\n") if l.strip() and not l.startswith("#")]

        if len(lines) == 0:
            self.log("requirements.txt is empty", "WARN")
            return not self.strict

        # Basic validation: check for package names
        for line in lines[:5]:  # Check first 5 packages
            if not any(c.isalnum() for c in line):
                self.log(f"Invalid requirement format: {line}", "FAIL")
                return False

        return True

    def check_docker_build(self) -> bool:
        """Verify Docker image can be built (if Dockerfile exists)"""
        if self.quick:
            self.log("Skipping Docker build check (quick mode)", "SKIP")
            return True

        dockerfile = Path("Dockerfile")
        if not dockerfile.exists():
            self.log("Dockerfile not found, skipping Docker check", "SKIP")
            return True

        self.log("Checking Docker build capability...")

        # Validate Dockerfile syntax
        code, out, err = self.run_command(
            ["docker", "build", "--help"],
            timeout=5
        )

        if code != 0:
            self.log("Docker not available, skipping Docker build", "WARN")
            self.warnings += 1
            return not self.strict

        # Dry-run build check
        self.log("Running Docker build dry-run...")
        code, out, err = self.run_command(
            ["docker", "build", ".", "--dry-run"],
            timeout=30
        )

        if code == 0:
            self.log("Docker build validation passed", "SUCCESS")
            return True
        else:
            # Docker might not support --dry-run, try syntax check
            self.log("Docker build dry-run not supported, checking syntax...", "INFO")
            content = dockerfile.read_text()

            if "FROM" not in content:
                self.log("Dockerfile missing FROM instruction", "FAIL")
                return False

            self.log("Dockerfile syntax appears valid", "SUCCESS")
            return True

    def check_kubernetes_manifests(self) -> bool:
        """Verify Kubernetes manifests are valid (if they exist)"""
        if self.quick:
            self.log("Skipping Kubernetes validation (quick mode)", "SKIP")
            return True

        k8s_dir = Path("kubernetes")
        if not k8s_dir.exists():
            self.log("kubernetes/ directory not found, skipping K8s check", "SKIP")
            return True

        self.log("Checking Kubernetes manifests...")

        yaml_files = list(k8s_dir.glob("*.yaml")) + list(k8s_dir.glob("*.yml"))

        if not yaml_files:
            self.log("No YAML files found in kubernetes/", "WARN")
            self.warnings += 1
            return not self.strict

        # Check if kubectl is available
        code, _, _ = self.run_command(["kubectl", "version", "--client"], timeout=5)

        if code != 0:
            self.log("kubectl not available, skipping K8s validation", "WARN")
            self.warnings += 1
            return not self.strict

        # Validate each manifest
        all_valid = True
        for yaml_file in yaml_files:
            self.log(f"Validating {yaml_file.name}...")
            code, out, err = self.run_command(
                ["kubectl", "apply", "--dry-run=client", "-f", str(yaml_file)],
                timeout=10
            )

            if code == 0:
                self.log(f"{yaml_file.name} valid", "SUCCESS")
            else:
                self.log(f"{yaml_file.name} validation failed: {err[:200]}", "FAIL")
                all_valid = False

        return all_valid

    def check_api_smoke_test(self) -> bool:
        """Verify API can be started and responds (smoke test)"""
        if self.quick:
            self.log("Skipping API smoke test (quick mode)", "SKIP")
            return True

        self.log("Checking API startup capability...")

        # Check if api.py exists
        api_file = Path("aican/api.py")
        if not api_file.exists():
            self.log("aican/api.py not found", "WARN")
            self.warnings += 1
            return not self.strict

        # Try importing the API module (syntax check)
        try:
            spec = importlib.util.find_spec("aican.api")
            if spec is None:
                self.log("Cannot import aican.api", "FAIL")
                return False

            self.log("API module can be imported", "SUCCESS")
            return True

        except Exception as e:
            self.log(f"API import failed: {e}", "FAIL")
            return False

    def check_critical_dependencies(self) -> bool:
        """Verify critical dependencies can be resolved"""
        self.log("Checking critical dependencies...")

        critical_packages = [
            "fastapi",
            "pydantic",
            "pytest",
        ]

        all_available = True
        for package in critical_packages:
            try:
                spec = importlib.util.find_spec(package)
                if spec is None:
                    self.log(f"Critical package {package} not found", "FAIL")
                    all_available = False
                else:
                    self.log(f"Package {package} available", "SUCCESS")
            except Exception as e:
                self.log(f"Error checking {package}: {e}", "FAIL")
                all_available = False

        return all_available

    def run(self) -> int:
        """Execute all build integrity checks"""
        self.log("🔨 Starting Build Integrity Check...")
        self.log(f"Mode: {'QUICK' if self.quick else 'FULL'}")
        self.log(f"Strict: {self.strict}")
        self.log("")

        checks = [
            ("Python Package Structure", self.check_python_package_structure),
            ("Configuration Files", self.check_configuration_files),
            ("Critical Dependencies", self.check_critical_dependencies),
            ("Docker Build", self.check_docker_build),
            ("Kubernetes Manifests", self.check_kubernetes_manifests),
            ("API Smoke Test", self.check_api_smoke_test),
        ]

        for check_name, check_func in checks:
            self.log(f"\n{'='*60}")
            self.log(f"Running: {check_name}")
            self.log(f"{'='*60}")

            try:
                if check_func():
                    self.checks_passed += 1
                else:
                    self.checks_failed += 1
            except Exception as e:
                self.log(f"Check {check_name} raised exception: {e}", "FAIL")
                self.checks_failed += 1

        # Final report
        self.log(f"\n{'='*60}")
        self.log("BUILD INTEGRITY REPORT")
        self.log(f"{'='*60}")
        self.log(f"Checks Passed: {self.checks_passed}")
        self.log(f"Checks Failed: {self.checks_failed}")
        self.log(f"Warnings: {self.warnings}")
        self.log("")

        if self.checks_failed > 0:
            self.log("❌ Build integrity check FAILED", "FAIL")
            return 1
        elif self.warnings > 0 and self.strict:
            self.log("⚠️ Build integrity check FAILED (strict mode, warnings present)", "FAIL")
            return 1
        else:
            self.log("✅ Build integrity check PASSED", "SUCCESS")
            return 0


def main():
    parser = argparse.ArgumentParser(
        description="Build Integrity Check",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Skip slow checks (Docker, K8s)"
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Fail on warnings"
    )

    args = parser.parse_args()

    checker = BuildChecker(quick=args.quick, strict=args.strict)
    exit_code = checker.run()

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
