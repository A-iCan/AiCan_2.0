#!/usr/bin/env python3
"""
Configuration Audit Agent - Phase 2 Deep Analysis Subagent #5
Audits all config files for schema compliance, security, and configuration drift
"""

import json
import re
import time
import yaml
import toml
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
import hashlib

class ConfigAuditAgent:
    """Audit configuration files for security, compliance, and drift"""

    def __init__(self):
        self.base_dir = Path.home() / "DevAge"
        self.heartbeat_file = Path.home() / "DevAge" / "s23g" / "heartbeats" / "config_audit_agent.json"
        self.log_file = Path.home() / "DevAge" / "s23g" / "logs" / "config_audit_agent.log"
        self.results_file = Path.home() / "DevAge" / "s23g" / "analysis" / "config_audit.json"

        # Security patterns to detect
        self.secret_patterns = {
            "api_key": r'(?i)(api[_-]?key|apikey)\s*[:=]\s*["\']?([a-zA-Z0-9_\-]{20,})["\']?',
            "token": r'(?i)(token|auth[_-]?token)\s*[:=]\s*["\']?([a-zA-Z0-9_\-\.]{20,})["\']?',
            "password": r'(?i)(password|passwd|pwd)\s*[:=]\s*["\']?([^\s"\']{8,})["\']?',
            "secret": r'(?i)(secret|secret[_-]?key)\s*[:=]\s*["\']?([a-zA-Z0-9_\-]{20,})["\']?',
            "private_key": r'-----BEGIN (?:RSA|OPENSSH|ENCRYPTED) PRIVATE KEY-----',
            "aws_key": r'(?i)(aws[_-]?access[_-]?key[_-]?id|aws[_-]?secret[_-]?access[_-]?key)',
            "github_token": r'(?i)(gh[ops]_[a-zA-Z0-9]{36,})',
            "slack_token": r'(?i)(xox[baprs]-[a-zA-Z0-9-]{10,})',
        }

        # Config schemas to validate
        self.schemas = {
            "coordination_v2": {
                "required_fields": ["schema", "type", "action", "priority", "timestamp", "from", "to"],
                "valid_types": ["TASK", "RESULT", "STATUS", "BLOCKER", "APPROVAL"],
                "valid_priorities": ["P0_CRITICAL", "P1_HIGH", "P2_MEDIUM", "P3_LOW"]
            },
            "claude_config": {
                "required_fields": ["hooks"],
                "optional_fields": ["tools", "environments"]
            },
            "outcome_lock": {
                "required_fields": ["experiment_id", "hypothesis", "golden_signals", "protocol"],
                "protocol_values": ["H0M", "S23G-ACKv1", "ADSM"]
            }
        }

        # Configuration baselines (for drift detection)
        self.config_hashes = {}

        # Ensure directories exist
        self.heartbeat_file.parent.mkdir(parents=True, exist_ok=True)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        self.results_file.parent.mkdir(parents=True, exist_ok=True)

    def log(self, message: str) -> None:
        """Write to log file"""
        timestamp = datetime.now(timezone.utc).isoformat()
        with open(self.log_file, 'a') as f:
            f.write(f"[{timestamp}] {message}\n")
        print(f"[CONFIG-AUDIT] {message}")

    def find_config_files(self) -> Dict[str, List[Path]]:
        """Find all config files in DevAge directory"""
        config_files = {
            "json": [],
            "yaml": [],
            "toml": [],
            "env": []
        }

        # Search patterns
        patterns = {
            "json": "**/*.json",
            "yaml": "**/*.{yaml,yml}",
            "toml": "**/*.toml",
            "env": "**/.env*"
        }

        for file_type, pattern in patterns.items():
            # Handle multiple extensions for yaml
            if file_type == "yaml":
                for ext in ["yaml", "yml"]:
                    for file_path in self.base_dir.rglob(f"*.{ext}"):
                        if self._should_scan(file_path):
                            config_files[file_type].append(file_path)
            else:
                for file_path in self.base_dir.glob(pattern):
                    if self._should_scan(file_path):
                        config_files[file_type].append(file_path)

        return config_files

    def _should_scan(self, file_path: Path) -> bool:
        """Determine if file should be scanned"""
        # Skip hidden directories except .config
        parts = file_path.parts
        for part in parts:
            if part.startswith('.') and part not in ['.config', '.claude', '.env']:
                return False

        # Skip node_modules, venv, etc.
        skip_dirs = ['node_modules', 'venv', '__pycache__', '.git', 'dist', 'build']
        if any(skip_dir in parts for skip_dir in skip_dirs):
            return False

        # Skip very large files (>10MB)
        try:
            if file_path.stat().st_size > 10_000_000:
                return False
        except Exception:
            return False

        return True

    def scan_for_secrets(self, file_path: Path) -> List[Dict]:
        """Scan file for exposed secrets"""
        findings = []

        try:
            content = file_path.read_text(errors='ignore')

            for secret_type, pattern in self.secret_patterns.items():
                matches = re.finditer(pattern, content)
                for match in matches:
                    # Check if it's a placeholder or example
                    matched_text = match.group(0)
                    if self._is_placeholder(matched_text):
                        continue

                    findings.append({
                        "type": secret_type,
                        "file": str(file_path),
                        "line": content[:match.start()].count('\n') + 1,
                        "pattern_matched": pattern,
                        "severity": "CRITICAL" if secret_type in ["private_key", "aws_key"] else "HIGH",
                        "recommendation": f"Move {secret_type} to environment variable or secrets manager"
                    })

        except Exception as e:
            self.log(f"Error scanning {file_path}: {e}")

        return findings

    def _is_placeholder(self, text: str) -> bool:
        """Check if matched text is a placeholder/example"""
        placeholder_patterns = [
            r'(?i)(example|placeholder|your[_-]?|my[_-]?|xxx|test)',
            r'(?i)(TODO|FIXME|CHANGEME)',
            r'^\*+$',  # All asterisks
            r'^x+$',   # All x's
        ]

        for pattern in placeholder_patterns:
            if re.search(pattern, text):
                return True

        return False

    def validate_schema(self, file_path: Path, content: Any) -> List[Dict]:
        """Validate config against known schemas"""
        findings = []

        # Detect schema type
        schema_type = self._detect_schema_type(file_path, content)

        if schema_type and schema_type in self.schemas:
            schema = self.schemas[schema_type]

            # Check required fields
            if "required_fields" in schema:
                for field in schema["required_fields"]:
                    if field not in content:
                        findings.append({
                            "type": "schema_violation",
                            "file": str(file_path),
                            "schema": schema_type,
                            "severity": "HIGH",
                            "issue": f"Missing required field: {field}",
                            "recommendation": f"Add '{field}' field to comply with {schema_type} schema"
                        })

            # Validate enum values
            if "valid_types" in schema and "type" in content:
                if content["type"] not in schema["valid_types"]:
                    findings.append({
                        "type": "schema_violation",
                        "file": str(file_path),
                        "schema": schema_type,
                        "severity": "MEDIUM",
                        "issue": f"Invalid type value: {content['type']}",
                        "recommendation": f"Use one of: {', '.join(schema['valid_types'])}"
                    })

            if "valid_priorities" in schema and "priority" in content:
                if content["priority"] not in schema["valid_priorities"]:
                    findings.append({
                        "type": "schema_violation",
                        "file": str(file_path),
                        "schema": schema_type,
                        "severity": "MEDIUM",
                        "issue": f"Invalid priority value: {content['priority']}",
                        "recommendation": f"Use one of: {', '.join(schema['valid_priorities'])}"
                    })

        return findings

    def _detect_schema_type(self, file_path: Path, content: Any) -> Optional[str]:
        """Detect which schema this config uses"""
        if not isinstance(content, dict):
            return None

        # Coordination file v2
        if "coordination" in str(file_path) and "schema" in content and content.get("schema") == "v2":
            return "coordination_v2"

        # Claude config
        if "claude" in str(file_path).lower() and "hooks" in content:
            return "claude_config"

        # Outcome lock
        if "outcome" in str(file_path) and "experiment_id" in content:
            return "outcome_lock"

        return None

    def detect_drift(self, file_path: Path, content_hash: str) -> Optional[Dict]:
        """Detect configuration drift from baseline"""
        file_key = str(file_path)

        if file_key in self.config_hashes:
            if self.config_hashes[file_key] != content_hash:
                return {
                    "type": "config_drift",
                    "file": file_key,
                    "severity": "MEDIUM",
                    "issue": "Configuration changed since last audit",
                    "previous_hash": self.config_hashes[file_key],
                    "current_hash": content_hash,
                    "recommendation": "Review changes for unintended modifications"
                }

        # Update baseline
        self.config_hashes[file_key] = content_hash

        return None

    def audit_config_file(self, file_path: Path, file_type: str) -> Dict:
        """Audit a single config file"""
        findings = []
        content = None
        content_hash = None

        try:
            # Read and parse file
            if file_type == "json":
                with open(file_path) as f:
                    content = json.load(f)
            elif file_type == "yaml":
                with open(file_path) as f:
                    content = yaml.safe_load(f)
            elif file_type == "toml":
                with open(file_path) as f:
                    content = toml.load(f)
            elif file_type == "env":
                content = file_path.read_text()

            # Calculate content hash
            if content is not None:
                content_str = json.dumps(content, sort_keys=True) if isinstance(content, dict) else str(content)
                content_hash = hashlib.sha256(content_str.encode()).hexdigest()

            # Security scan
            secret_findings = self.scan_for_secrets(file_path)
            findings.extend(secret_findings)

            # Schema validation (for structured configs)
            if isinstance(content, dict):
                schema_findings = self.validate_schema(file_path, content)
                findings.extend(schema_findings)

            # Drift detection
            if content_hash:
                drift_finding = self.detect_drift(file_path, content_hash)
                if drift_finding:
                    findings.append(drift_finding)

            return {
                "file": str(file_path),
                "type": file_type,
                "status": "scanned",
                "findings_count": len(findings),
                "findings": findings,
                "content_hash": content_hash
            }

        except Exception as e:
            self.log(f"Error auditing {file_path}: {e}")
            return {
                "file": str(file_path),
                "type": file_type,
                "status": "error",
                "error": str(e),
                "findings_count": 0,
                "findings": []
            }

    def generate_security_recommendations(self, all_findings: List[Dict]) -> List[str]:
        """Generate security recommendations based on findings"""
        recommendations = []

        # Group findings by severity
        critical = [f for f in all_findings if f.get("severity") == "CRITICAL"]
        high = [f for f in all_findings if f.get("severity") == "HIGH"]
        medium = [f for f in all_findings if f.get("severity") == "MEDIUM"]

        if critical:
            recommendations.append(f"🔴 CRITICAL: {len(critical)} exposed secrets detected - IMMEDIATE ACTION REQUIRED")
            recommendations.append("   → Move all secrets to environment variables or secrets manager")
            recommendations.append("   → Rotate exposed credentials immediately")
            recommendations.append("   → Add .gitignore rules to prevent future exposure")

        if high:
            recommendations.append(f"🟠 HIGH: {len(high)} security issues detected")
            for finding in high:
                if "recommendation" in finding:
                    recommendations.append(f"   → {finding['recommendation']}")

        if medium:
            recommendations.append(f"🟡 MEDIUM: {len(medium)} configuration issues detected")
            recommendations.append("   → Review schema violations and drift alerts")

        # CLAUDE.md compliance check
        claude_files = [f for f in all_findings if "claude" in f.get("file", "").lower()]
        if claude_files:
            recommendations.append(f"📋 CLAUDE.md: {len(claude_files)} config issues in Claude-related files")
            recommendations.append("   → Ensure coordination file schema v2 compliance")
            recommendations.append("   → Validate hook configurations")

        return recommendations

    def update_heartbeat(self, audit_results: Dict) -> None:
        """Update heartbeat with audit status"""
        total_findings = sum(r["findings_count"] for r in audit_results["audits"])
        critical_count = sum(
            1 for r in audit_results["audits"]
            for f in r.get("findings", [])
            if f.get("severity") == "CRITICAL"
        )

        heartbeat_data = {
            "agent": "config_audit_agent",
            "status": "operational",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "metrics": {
                "files_scanned": audit_results["summary"]["total_files"],
                "findings_total": total_findings,
                "findings_critical": critical_count,
                "scan_duration_seconds": audit_results["summary"]["scan_duration_seconds"]
            },
            "golden_signals": {
                "latency_p95_ms": audit_results["summary"]["scan_duration_seconds"] * 1000,
                "error_rate": critical_count / max(audit_results["summary"]["total_files"], 1),
                "throughput": audit_results["summary"]["total_files"] / max(audit_results["summary"]["scan_duration_seconds"], 1),
                "saturation_cpu": 0  # Lightweight agent
            }
        }

        with open(self.heartbeat_file, 'w') as f:
            json.dump(heartbeat_data, f, indent=2)

    def run_audit(self) -> Dict:
        """Run complete configuration audit"""
        start_time = time.time()

        self.log("🔍 Starting configuration audit")

        # Find all config files
        config_files = self.find_config_files()
        total_files = sum(len(files) for files in config_files.values())

        self.log(f"Found {total_files} config files to audit")
        for file_type, files in config_files.items():
            if files:
                self.log(f"  {file_type}: {len(files)} files")

        # Audit each file
        audit_results = []
        all_findings = []

        for file_type, files in config_files.items():
            for file_path in files:
                result = self.audit_config_file(file_path, file_type)
                audit_results.append(result)
                all_findings.extend(result.get("findings", []))

        # Generate recommendations
        recommendations = self.generate_security_recommendations(all_findings)

        # Calculate summary
        scan_duration = time.time() - start_time

        summary = {
            "total_files": total_files,
            "files_by_type": {k: len(v) for k, v in config_files.items()},
            "total_findings": len(all_findings),
            "findings_by_severity": {
                "critical": sum(1 for f in all_findings if f.get("severity") == "CRITICAL"),
                "high": sum(1 for f in all_findings if f.get("severity") == "HIGH"),
                "medium": sum(1 for f in all_findings if f.get("severity") == "MEDIUM"),
                "low": sum(1 for f in all_findings if f.get("severity") == "LOW")
            },
            "scan_duration_seconds": round(scan_duration, 2),
            "scan_timestamp": datetime.now(timezone.utc).isoformat()
        }

        # Compile full report
        full_report = {
            "summary": summary,
            "audits": audit_results,
            "recommendations": recommendations
        }

        # Write results
        with open(self.results_file, 'w') as f:
            json.dump(full_report, f, indent=2)

        self.log(f"✅ Audit complete: {total_files} files, {len(all_findings)} findings")
        self.log(f"   Results: {self.results_file}")

        return full_report

    def run(self):
        """Main agent loop"""
        print("🔒 Configuration Audit Agent started")
        print(f"   Base directory: {self.base_dir}")
        print(f"   Scan interval: 15 minutes")
        print(f"   Heartbeat: {self.heartbeat_file}")
        print(f"   Results: {self.results_file}")
        print("=" * 60)

        while True:
            try:
                # Run audit
                audit_results = self.run_audit()

                # Update heartbeat
                self.update_heartbeat(audit_results)

                # Print summary
                print(f"\n📊 Audit Summary:")
                print(f"   Files scanned: {audit_results['summary']['total_files']}")
                print(f"   Total findings: {audit_results['summary']['total_findings']}")
                print(f"   Critical: {audit_results['summary']['findings_by_severity']['critical']}")
                print(f"   High: {audit_results['summary']['findings_by_severity']['high']}")
                print(f"   Medium: {audit_results['summary']['findings_by_severity']['medium']}")
                print(f"   Duration: {audit_results['summary']['scan_duration_seconds']}s")

                if audit_results['recommendations']:
                    print(f"\n💡 Recommendations:")
                    for rec in audit_results['recommendations'][:5]:  # Show top 5
                        print(f"   {rec}")

                # Sleep for 15 minutes
                time.sleep(15 * 60)

            except KeyboardInterrupt:
                self.log("🛑 Configuration Audit Agent stopped")
                break
            except Exception as e:
                self.log(f"❌ Error in audit loop: {e}")
                time.sleep(15 * 60)

if __name__ == "__main__":
    agent = ConfigAuditAgent()
    agent.run()
