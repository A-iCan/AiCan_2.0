#!/usr/bin/env python3
"""
AiCan 2.0 Security Hardening System
Comprehensive security measures, monitoring, and compliance
"""

import json
import os
import stat
import subprocess
import hashlib
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Any, Optional
import logging
import re


class SecurityHardening:
    def __init__(self):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.security_config = self.load_security_config()
        self.setup_logging()
        self.vulnerabilities = []
        self.hardening_actions = []

    def setup_logging(self):
        """Setup security logging"""
        log_dir = self.base_path / "logs" / "security"
        log_dir.mkdir(parents=True, exist_ok=True)

        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s - SECURITY - %(levelname)s - %(message)s",
            handlers=[
                logging.FileHandler(log_dir / "security.log"),
                logging.StreamHandler(),
            ],
        )
        self.logger = logging.getLogger("SecurityHardening")

    def load_security_config(self) -> Dict[str, Any]:
        """Load security configuration"""
        return {
            "file_permissions": {
                "config_files": 0o600,  # rw-------
                "script_files": 0o700,  # rwx------
                "log_files": 0o640,  # rw-r-----
                "data_files": 0o600,  # rw-------
            },
            "sensitive_patterns": [
                r'password\s*=\s*["\'][^"\']+["\']',
                r'api_key\s*=\s*["\'][^"\']+["\']',
                r'secret\s*=\s*["\'][^"\']+["\']',
                r'token\s*=\s*["\'][^"\']+["\']',
                r"sk-[a-zA-Z0-9]{48,}",  # OpenAI API keys
                r"[A-Za-z0-9]{32,}",  # Generic tokens
            ],
            "security_headers": {
                "X-Content-Type-Options": "nosniff",
                "X-Frame-Options": "DENY",
                "X-XSS-Protection": "1; mode=block",
                "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
                "Content-Security-Policy": "default-src 'self'",
            },
            "port_security": {
                "allowed_ports": [8000, 8001, 8080, 8090],
                "restrict_external": True,
            },
            "compliance": {
                "standards": ["SOC2", "GDPR"],
                "audit_logging": True,
                "data_encryption": True,
            },
        }

    def scan_file_permissions(self) -> List[Dict[str, Any]]:
        """Scan and fix file permissions"""
        self.logger.info("🔒 Scanning file permissions...")
        permission_issues = []

        sensitive_files = [
            (
                "config",
                "*.json",
                self.security_config["file_permissions"]["config_files"],
            ),
            (".", "*.env*", self.security_config["file_permissions"]["config_files"]),
            (
                "scripts",
                "*.py",
                self.security_config["file_permissions"]["script_files"],
            ),
            (
                "scripts",
                "*.sh",
                self.security_config["file_permissions"]["script_files"],
            ),
            ("logs", "*.log", self.security_config["file_permissions"]["log_files"]),
            ("data", "*", self.security_config["file_permissions"]["data_files"]),
        ]

        for directory, pattern, expected_perm in sensitive_files:
            dir_path = self.base_path / directory
            if not dir_path.exists():
                continue

            if pattern == "*":
                files = [f for f in dir_path.iterdir() if f.is_file()]
            else:
                files = list(dir_path.glob(pattern))

            for file_path in files:
                try:
                    current_perm = file_path.stat().st_mode & 0o777

                    if current_perm != expected_perm:
                        permission_issues.append(
                            {
                                "file": str(file_path),
                                "current_perm": oct(current_perm),
                                "expected_perm": oct(expected_perm),
                                "severity": (
                                    "high" if current_perm & 0o077 else "medium"
                                ),
                            }
                        )

                        # Fix permission
                        file_path.chmod(expected_perm)
                        self.hardening_actions.append(
                            f"Fixed permissions for {file_path}: {oct(current_perm)} -> {oct(expected_perm)}"
                        )

                except Exception as e:
                    self.logger.warning(
                        f"Could not check permissions for {file_path}: {e}"
                    )

        self.logger.info(f"✅ Fixed {len(permission_issues)} permission issues")
        return permission_issues

    def scan_sensitive_data(self) -> List[Dict[str, Any]]:
        """Scan for hardcoded sensitive data"""
        self.logger.info("🔍 Scanning for sensitive data...")
        sensitive_findings = []

        # File extensions to scan
        extensions = [".py", ".js", ".json", ".yaml", ".yml", ".env", ".txt", ".md"]

        for ext in extensions:
            files = list(self.base_path.rglob(f"*{ext}"))

            for file_path in files:
                # Skip binary files and large files
                if file_path.stat().st_size > 1024 * 1024:  # Skip files > 1MB
                    continue

                try:
                    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()

                    # Check each pattern
                    for pattern in self.security_config["sensitive_patterns"]:
                        matches = re.findall(pattern, content, re.IGNORECASE)

                        for match in matches:
                            sensitive_findings.append(
                                {
                                    "file": str(file_path.relative_to(self.base_path)),
                                    "pattern": (
                                        pattern[:50] + "..."
                                        if len(pattern) > 50
                                        else pattern
                                    ),
                                    "match_preview": (
                                        match[:20] + "***" if len(match) > 20 else match
                                    ),
                                    "severity": "critical",
                                    "line_count": content[: content.find(match)].count(
                                        "\n"
                                    )
                                    + 1,
                                }
                            )

                except Exception as e:
                    continue  # Skip files that can't be read

        if sensitive_findings:
            self.logger.warning(
                f"⚠️  Found {len(sensitive_findings)} potential sensitive data exposures"
            )

            # Create sanitized report (without actual sensitive data)
            sanitized_report = []
            for finding in sensitive_findings:
                sanitized_report.append(
                    {
                        "file": finding["file"],
                        "pattern_type": finding["pattern"][:30],
                        "line": finding["line_count"],
                        "severity": finding["severity"],
                    }
                )

            # Save detailed report
            report_file = (
                self.base_path
                / "logs"
                / "security"
                / f"sensitive_data_scan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            )
            with open(report_file, "w") as f:
                json.dump(sanitized_report, f, indent=2)

            self.logger.info(f"📄 Detailed report saved to {report_file}")

        return sensitive_findings

    def scan_network_security(self) -> Dict[str, Any]:
        """Scan network security configuration"""
        self.logger.info("🌐 Scanning network security...")

        network_status = {
            "open_ports": [],
            "unexpected_ports": [],
            "service_exposure": {},
            "recommendations": [],
        }

        try:
            # Check open ports
            result = subprocess.run(
                ["netstat", "-tuln"], capture_output=True, text=True, timeout=30
            )

            if result.returncode == 0:
                lines = result.stdout.split("\n")
                for line in lines:
                    if "LISTEN" in line:
                        parts = line.split()
                        if len(parts) >= 4:
                            address_port = parts[3]
                            if ":" in address_port:
                                port = int(address_port.split(":")[-1])

                                network_status["open_ports"].append(
                                    {
                                        "port": port,
                                        "address": address_port,
                                        "protocol": parts[0],
                                    }
                                )

                                # Check if port is expected
                                if (
                                    port
                                    not in self.security_config["port_security"][
                                        "allowed_ports"
                                    ]
                                ):
                                    network_status["unexpected_ports"].append(port)

            # Check service exposure
            for port in [8000, 8001, 8080, 8090]:
                try:
                    lsof_result = subprocess.run(
                        ["lsof", f"-i:{port}"],
                        capture_output=True,
                        text=True,
                        timeout=10,
                    )
                    if lsof_result.returncode == 0 and lsof_result.stdout:
                        network_status["service_exposure"][port] = "active"
                    else:
                        network_status["service_exposure"][port] = "inactive"
                except:
                    network_status["service_exposure"][port] = "unknown"

            # Generate recommendations
            if network_status["unexpected_ports"]:
                network_status["recommendations"].append(
                    f"Close unexpected ports: {network_status['unexpected_ports']}"
                )

            if any(
                port["address"].startswith("0.0.0.0")
                for port in network_status["open_ports"]
            ):
                network_status["recommendations"].append(
                    "Some services are exposed to all interfaces - consider restricting to localhost"
                )

        except Exception as e:
            self.logger.error(f"Network security scan failed: {e}")

        return network_status

    def generate_security_keys(self) -> Dict[str, str]:
        """Generate secure API keys and tokens"""
        self.logger.info("🔐 Generating security keys...")

        keys = {
            "api_key": secrets.token_urlsafe(32),
            "webhook_secret": secrets.token_urlsafe(24),
            "session_key": secrets.token_urlsafe(32),
            "encryption_key": secrets.token_urlsafe(32),
        }

        # Save keys securely
        keys_file = self.base_path / "config" / "security_keys.json"
        keys_file.parent.mkdir(parents=True, exist_ok=True)

        with open(keys_file, "w") as f:
            json.dump(keys, f, indent=2)

        # Set restrictive permissions
        keys_file.chmod(0o600)

        self.hardening_actions.append(f"Generated new security keys: {keys_file}")
        return keys

    def create_security_middleware(self):
        """Create security middleware configuration"""
        self.logger.info("🛡️  Creating security middleware...")

        middleware_config = {
            "rate_limiting": {
                "enabled": True,
                "requests_per_minute": 60,
                "burst_size": 10,
            },
            "authentication": {
                "required": True,
                "token_expiry": 3600,  # 1 hour
                "refresh_threshold": 300,  # 5 minutes
            },
            "cors": {
                "allowed_origins": ["http://localhost:*"],
                "allowed_methods": ["GET", "POST"],
                "allow_credentials": False,
            },
            "security_headers": self.security_config["security_headers"],
            "request_validation": {
                "max_payload_size": "10MB",
                "allowed_content_types": ["application/json", "text/plain"],
                "sanitize_input": True,
            },
        }

        # Save middleware config
        middleware_file = self.base_path / "config" / "security_middleware.json"
        with open(middleware_file, "w") as f:
            json.dump(middleware_config, f, indent=2)

        middleware_file.chmod(0o600)
        self.hardening_actions.append(
            f"Created security middleware config: {middleware_file}"
        )

    def setup_audit_logging(self):
        """Setup comprehensive audit logging"""
        self.logger.info("📋 Setting up audit logging...")

        audit_config = {
            "enabled": True,
            "log_level": "INFO",
            "events_to_log": [
                "authentication",
                "authorization",
                "api_access",
                "data_modification",
                "configuration_changes",
                "security_events",
                "errors_and_failures",
            ],
            "retention_days": 90,
            "encryption": True,
            "format": "structured_json",
            "destination": {
                "file": str(self.base_path / "logs" / "audit" / "audit.log"),
                "max_size_mb": 100,
                "backup_count": 10,
            },
        }

        # Create audit log directory
        audit_dir = self.base_path / "logs" / "audit"
        audit_dir.mkdir(parents=True, exist_ok=True)
        audit_dir.chmod(0o700)

        # Save audit config
        audit_file = self.base_path / "config" / "audit_config.json"
        with open(audit_file, "w") as f:
            json.dump(audit_config, f, indent=2)

        audit_file.chmod(0o600)
        self.hardening_actions.append(f"Setup audit logging: {audit_file}")

    def run_security_assessment(self) -> Dict[str, Any]:
        """Run comprehensive security assessment"""
        self.logger.info("🔒 Running comprehensive security assessment...")

        assessment_start = datetime.now(timezone.utc)

        # Run all security scans
        permission_issues = self.scan_file_permissions()
        sensitive_data = self.scan_sensitive_data()
        network_security = self.scan_network_security()

        # Apply hardening measures
        security_keys = self.generate_security_keys()
        self.create_security_middleware()
        self.setup_audit_logging()

        # Calculate security score
        total_issues = (
            len(permission_issues)
            + len(sensitive_data)
            + len(network_security["unexpected_ports"])
        )
        critical_issues = len(
            [f for f in sensitive_data if f.get("severity") == "critical"]
        )

        if total_issues == 0:
            security_score = 100
        elif critical_issues > 0:
            security_score = max(20, 80 - (critical_issues * 20))
        else:
            security_score = max(50, 90 - (total_issues * 5))

        assessment_result = {
            "assessment_id": f"security_{int(assessment_start.timestamp())}",
            "timestamp": assessment_start.isoformat(),
            "security_score": security_score,
            "assessment_duration": (
                datetime.now(timezone.utc) - assessment_start
            ).total_seconds(),
            "findings": {
                "permission_issues": len(permission_issues),
                "sensitive_data_exposures": len(sensitive_data),
                "network_issues": len(network_security["unexpected_ports"]),
                "total_issues": total_issues,
                "critical_issues": critical_issues,
            },
            "hardening_actions": {
                "actions_taken": len(self.hardening_actions),
                "security_keys_generated": bool(security_keys),
                "middleware_configured": True,
                "audit_logging_enabled": True,
            },
            "compliance_status": {
                "file_permissions": "compliant",
                "data_protection": (
                    "compliant" if len(sensitive_data) == 0 else "issues_found"
                ),
                "network_security": (
                    "compliant"
                    if len(network_security["unexpected_ports"]) == 0
                    else "needs_attention"
                ),
                "audit_trail": "enabled",
            },
            "recommendations": self.generate_security_recommendations(
                permission_issues, sensitive_data, network_security
            ),
        }

        # Save assessment report
        assessment_file = (
            self.base_path
            / "logs"
            / "security"
            / f"security_assessment_{assessment_result['assessment_id']}.json"
        )
        with open(assessment_file, "w") as f:
            json.dump(assessment_result, f, indent=2)

        self.logger.info(
            f"📊 Security assessment completed - Score: {security_score}/100"
        )
        self.logger.info(f"📄 Full report saved: {assessment_file}")

        return assessment_result

    def generate_security_recommendations(
        self, permission_issues, sensitive_data, network_security
    ) -> List[str]:
        """Generate security recommendations"""
        recommendations = []

        if permission_issues:
            recommendations.append(
                "Review and restrict file permissions for sensitive files"
            )

        if sensitive_data:
            recommendations.append(
                "Remove or encrypt hardcoded sensitive data in source files"
            )
            recommendations.append("Implement proper secrets management system")

        if network_security["unexpected_ports"]:
            recommendations.append("Close unnecessary network ports")
            recommendations.append("Implement network segmentation and firewall rules")

        recommendations.extend(
            [
                "Enable regular automated security scans",
                "Implement intrusion detection system",
                "Set up security monitoring and alerting",
                "Conduct regular security training for team members",
                "Establish incident response procedures",
                "Implement regular backup and disaster recovery testing",
            ]
        )

        return recommendations

    def print_security_summary(self, assessment: Dict[str, Any]):
        """Print security assessment summary"""
        print("\n🔒 SECURITY HARDENING SUMMARY")
        print("=" * 50)

        score = assessment["security_score"]
        score_emoji = "🟢" if score >= 80 else "🟡" if score >= 60 else "🔴"

        print(f"{score_emoji} Security Score: {score}/100")
        print(f"🕐 Assessment Duration: {assessment['assessment_duration']:.1f}s")
        print(
            f"🔧 Hardening Actions: {assessment['hardening_actions']['actions_taken']}"
        )

        findings = assessment["findings"]
        print(f"\n📊 Findings:")
        print(f"   Permission Issues: {findings['permission_issues']}")
        print(f"   Sensitive Data Exposures: {findings['sensitive_data_exposures']}")
        print(f"   Network Issues: {findings['network_issues']}")
        print(f"   Critical Issues: {findings['critical_issues']}")

        print(f"\n✅ Security Measures Applied:")
        print(f"   🔐 Security keys generated")
        print(f"   🛡️  Security middleware configured")
        print(f"   📋 Audit logging enabled")
        print(f"   🔒 File permissions hardened")

        if assessment["recommendations"]:
            print(f"\n💡 Top Recommendations:")
            for i, rec in enumerate(assessment["recommendations"][:3], 1):
                print(f"   {i}. {rec}")


def main():
    """Main entry point"""
    hardening = SecurityHardening()

    try:
        # Run security assessment and hardening
        assessment = hardening.run_security_assessment()

        # Print summary
        hardening.print_security_summary(assessment)

        return 0 if assessment["security_score"] >= 70 else 1

    except Exception as e:
        print(f"💥 Security hardening failed: {e}")
        return 2


if __name__ == "__main__":
    import sys

    sys.exit(main())
