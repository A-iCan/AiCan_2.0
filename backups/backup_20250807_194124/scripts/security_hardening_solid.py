#!/usr/bin/env python3
"""
SOLID-Compliant Security Hardening System
Refactored to strictly follow SOLID principles
"""

import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Any, Protocol
import logging

# Step 1: Define interfaces first (SOLID: Interface Segregation)
class ISecurityScanner(Protocol):
    """Interface for security scanners"""
    def scan(self) -> Dict[str, Any]: ...

class ISecurityHardener(Protocol):
    """Interface for security hardening actions"""
    def harden(self) -> List[str]: ...

class ISecurityReporter(Protocol):
    """Interface for security reporting"""
    def generate_report(self, results: Dict[str, Any]) -> Dict[str, Any]: ...

class ILogger(Protocol):
    """Interface for logging"""
    def log(self, level: str, message: str) -> None: ...

# Step 2: Single-responsibility implementations

class SecurityLogger:
    """Single responsibility: Security logging"""
    
    def __init__(self, base_path: Path):
        self._base_path = base_path
        self._setup_logging()
    
    def _setup_logging(self):
        """Setup security logging"""
        log_dir = self._base_path / "logs" / "security"
        log_dir.mkdir(parents=True, exist_ok=True)
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - SECURITY - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_dir / "security.log"),
                logging.StreamHandler()
            ]
        )
        self._logger = logging.getLogger('SecurityHardening')
    
    def log(self, level: str, message: str) -> None:
        """Log security message"""
        getattr(self._logger, level.lower())(message)

class FilePermissionScanner:
    """Single responsibility: File permission scanning"""
    
    def __init__(self, base_path: Path, logger: ILogger):
        self._base_path = base_path
        self._logger = logger
        self._security_config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load file permission configuration"""
        return {
            'config_files': 0o600,
            'script_files': 0o700,
            'log_files': 0o640,
            'data_files': 0o600
        }
    
    def scan(self) -> Dict[str, Any]:
        """Scan file permissions"""
        self._logger.log('info', "🔒 Scanning file permissions...")
        
        permission_issues = []
        sensitive_files = [
            ('config', '*.json', self._security_config['config_files']),
            ('scripts', '*.py', self._security_config['script_files']),
            ('logs', '*.log', self._security_config['log_files'])
        ]
        
        for directory, pattern, expected_perm in sensitive_files:
            issues = self._scan_directory(directory, pattern, expected_perm)
            permission_issues.extend(issues)
        
        return {
            'scanner': 'FilePermissionScanner',
            'issues': permission_issues,
            'count': len(permission_issues)
        }
    
    def _scan_directory(self, directory: str, pattern: str, expected_perm: int) -> List[Dict[str, Any]]:
        """Scan specific directory for permission issues"""
        issues = []
        dir_path = self._base_path / directory
        
        if not dir_path.exists():
            return issues
        
        files = list(dir_path.glob(pattern))
        for file_path in files:
            try:
                current_perm = file_path.stat().st_mode & 0o777
                if current_perm != expected_perm:
                    issues.append({
                        'file': str(file_path),
                        'current_perm': oct(current_perm),
                        'expected_perm': oct(expected_perm),
                        'severity': 'high' if current_perm & 0o077 else 'medium'
                    })
            except Exception as e:
                self._logger.log('warning', f"Could not check {file_path}: {e}")
        
        return issues

class FilePermissionHardener:
    """Single responsibility: File permission hardening"""
    
    def __init__(self, base_path: Path, logger: ILogger):
        self._base_path = base_path
        self._logger = logger
    
    def harden(self, issues: List[Dict[str, Any]]) -> List[str]:
        """Harden file permissions"""
        actions_taken = []
        
        for issue in issues:
            try:
                file_path = Path(issue['file'])
                expected_perm = int(issue['expected_perm'], 8)
                
                file_path.chmod(expected_perm)
                action = f"Fixed permissions for {file_path}: {issue['current_perm']} -> {issue['expected_perm']}"
                actions_taken.append(action)
                
            except Exception as e:
                self._logger.log('error', f"Failed to fix {issue['file']}: {e}")
        
        return actions_taken

class SensitiveDataScanner:
    """Single responsibility: Sensitive data scanning"""
    
    def __init__(self, base_path: Path, logger: ILogger):
        self._base_path = base_path
        self._logger = logger
        self._patterns = self._load_patterns()
    
    def _load_patterns(self) -> List[str]:
        """Load sensitive data patterns"""
        import re
        return [
            r'password\s*=\s*["\'][^"\']+["\']',
            r'api_key\s*=\s*["\'][^"\']+["\']',
            r'secret\s*=\s*["\'][^"\']+["\']',
            r'sk-[a-zA-Z0-9]{48,}'  # OpenAI API keys
        ]
    
    def scan(self) -> Dict[str, Any]:
        """Scan for sensitive data"""
        self._logger.log('info', "🔍 Scanning for sensitive data...")
        
        findings = []
        extensions = ['.py', '.js', '.json', '.yaml', '.env']
        
        for ext in extensions:
            files = list(self._base_path.rglob(f'*{ext}'))
            for file_path in files:
                file_findings = self._scan_file(file_path)
                findings.extend(file_findings)
        
        return {
            'scanner': 'SensitiveDataScanner',
            'findings': findings,
            'count': len(findings)
        }
    
    def _scan_file(self, file_path: Path) -> List[Dict[str, Any]]:
        """Scan individual file for sensitive data"""
        findings = []
        
        if file_path.stat().st_size > 1024 * 1024:  # Skip files > 1MB
            return findings
        
        try:
            import re
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            for pattern in self._patterns:
                matches = re.findall(pattern, content, re.IGNORECASE)
                for match in matches:
                    findings.append({
                        'file': str(file_path.relative_to(self._base_path)),
                        'pattern': pattern[:50],
                        'severity': 'critical',
                        'line': content[:content.find(match)].count('\n') + 1
                    })
        except Exception:
            pass  # Skip files that can't be read
        
        return findings

class SecurityKeysGenerator:
    """Single responsibility: Security keys generation"""
    
    def __init__(self, base_path: Path, logger: ILogger):
        self._base_path = base_path
        self._logger = logger
    
    def harden(self) -> List[str]:
        """Generate security keys"""
        import secrets
        
        self._logger.log('info', "🔐 Generating security keys...")
        
        keys = {
            'api_key': secrets.token_urlsafe(32),
            'webhook_secret': secrets.token_urlsafe(24),
            'session_key': secrets.token_urlsafe(32),
            'encryption_key': secrets.token_urlsafe(32)
        }
        
        # Save keys securely
        keys_file = self._base_path / "config" / "security_keys.json"
        keys_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(keys_file, 'w') as f:
            json.dump(keys, f, indent=2)
        
        keys_file.chmod(0o600)
        
        return [f"Generated security keys: {keys_file}"]

class SecurityReporter:
    """Single responsibility: Security report generation"""
    
    def __init__(self, base_path: Path, logger: ILogger):
        self._base_path = base_path
        self._logger = logger
    
    def generate_report(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive security report"""
        assessment_start = datetime.now(timezone.utc)
        
        # Calculate metrics
        total_issues = sum(result.get('count', 0) for result in results.values() if isinstance(result, dict))
        critical_issues = self._count_critical_issues(results)
        
        # Calculate security score
        security_score = self._calculate_security_score(total_issues, critical_issues)
        
        assessment_result = {
            'assessment_id': f"security_{int(assessment_start.timestamp())}",
            'timestamp': assessment_start.isoformat(),
            'security_score': security_score,
            'findings': {
                'total_issues': total_issues,
                'critical_issues': critical_issues
            },
            'scan_results': results,
            'recommendations': self._generate_recommendations(results)
        }
        
        # Save report
        report_file = self._base_path / "logs" / "security" / f"security_assessment_{assessment_result['assessment_id']}.json"
        report_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(report_file, 'w') as f:
            json.dump(assessment_result, f, indent=2)
        
        self._logger.log('info', f"📊 Security assessment completed - Score: {security_score}/100")
        
        return assessment_result
    
    def _count_critical_issues(self, results: Dict[str, Any]) -> int:
        """Count critical security issues"""
        count = 0
        for result in results.values():
            if isinstance(result, dict) and 'findings' in result:
                count += len([f for f in result['findings'] if f.get('severity') == 'critical'])
        return count
    
    def _calculate_security_score(self, total_issues: int, critical_issues: int) -> int:
        """Calculate security score"""
        if total_issues == 0:
            return 100
        elif critical_issues > 0:
            return max(20, 80 - (critical_issues * 20))
        else:
            return max(50, 90 - (total_issues * 5))
    
    def _generate_recommendations(self, results: Dict[str, Any]) -> List[str]:
        """Generate security recommendations"""
        recommendations = []
        
        for result in results.values():
            if isinstance(result, dict) and result.get('count', 0) > 0:
                scanner_type = result.get('scanner', '')
                
                if 'Permission' in scanner_type:
                    recommendations.append("Review and restrict file permissions for sensitive files")
                elif 'SensitiveData' in scanner_type:
                    recommendations.append("Remove or encrypt hardcoded sensitive data")
        
        recommendations.extend([
            "Enable regular automated security scans",
            "Implement security monitoring and alerting",
            "Establish incident response procedures"
        ])
        
        return recommendations

# Step 3: Factory for creation (SOLID: Dependency Inversion)
class SecuritySystemFactory:
    """Factory for creating security system components"""
    
    @staticmethod
    def create_security_system(base_path: Path) -> 'SecurityHardeningOrchestrator':
        """Create complete security system with all dependencies"""
        # Create logger
        logger = SecurityLogger(base_path)
        
        # Create scanners
        file_permission_scanner = FilePermissionScanner(base_path, logger)
        sensitive_data_scanner = SensitiveDataScanner(base_path, logger)
        
        # Create hardeners
        file_permission_hardener = FilePermissionHardener(base_path, logger)
        security_keys_generator = SecurityKeysGenerator(base_path, logger)
        
        # Create reporter
        reporter = SecurityReporter(base_path, logger)
        
        # Create orchestrator with injected dependencies
        return SecurityHardeningOrchestrator(
            scanners=[file_permission_scanner, sensitive_data_scanner],
            hardeners=[file_permission_hardener, security_keys_generator],
            reporter=reporter,
            logger=logger
        )

# Step 4: Orchestrator with dependency injection
class SecurityHardeningOrchestrator:
    """Orchestrates security hardening process"""
    
    def __init__(self, 
                 scanners: List[ISecurityScanner],
                 hardeners: List[ISecurityHardener], 
                 reporter: ISecurityReporter,
                 logger: ILogger):
        self._scanners = scanners
        self._hardeners = hardeners  
        self._reporter = reporter
        self._logger = logger
    
    def run_security_assessment(self) -> Dict[str, Any]:
        """Run comprehensive security assessment"""
        self._logger.log('info', "🔒 Running comprehensive security assessment...")
        
        # Run all scans
        scan_results = {}
        hardening_actions = []
        
        for scanner in self._scanners:
            result = scanner.scan()
            scanner_name = result.get('scanner', 'UnknownScanner')
            scan_results[scanner_name] = result
            
            # Apply hardening if issues found
            if result.get('count', 0) > 0:
                for hardener in self._hardeners:
                    if hasattr(hardener, 'harden'):
                        if 'Permission' in scanner_name and isinstance(hardener, FilePermissionHardener):
                            actions = hardener.harden(result.get('issues', []))
                            hardening_actions.extend(actions)
        
        # Generate security keys
        for hardener in self._hardeners:
            if isinstance(hardener, SecurityKeysGenerator):
                actions = hardener.harden()
                hardening_actions.extend(actions)
        
        # Add hardening results
        scan_results['hardening_actions'] = {
            'actions': hardening_actions,
            'count': len(hardening_actions)
        }
        
        # Generate report
        return self._reporter.generate_report(scan_results)
    
    def print_summary(self, assessment: Dict[str, Any]):
        """Print security assessment summary"""
        print("\n🔒 SECURITY HARDENING SUMMARY")
        print("=" * 50)
        
        score = assessment['security_score']
        score_emoji = "🟢" if score >= 80 else "🟡" if score >= 60 else "🔴"
        
        print(f"{score_emoji} Security Score: {score}/100")
        
        findings = assessment['findings']
        print(f"\n📊 Findings:")
        print(f"   Total Issues: {findings['total_issues']}")
        print(f"   Critical Issues: {findings['critical_issues']}")
        
        print(f"\n✅ Security Measures Applied:")
        hardening_actions = assessment['scan_results'].get('hardening_actions', {})
        print(f"   🔧 Actions Taken: {hardening_actions.get('count', 0)}")
        
        if assessment['recommendations']:
            print(f"\n💡 Top Recommendations:")
            for i, rec in enumerate(assessment['recommendations'][:3], 1):
                print(f"   {i}. {rec}")

def main():
    """Main entry point"""
    base_path = Path("/Users/nguythe/AiCan_2.0")
    
    try:
        # Create security system using factory
        security_system = SecuritySystemFactory.create_security_system(base_path)
        
        # Run assessment
        assessment = security_system.run_security_assessment()
        
        # Print summary
        security_system.print_summary(assessment)
        
        return 0 if assessment['security_score'] >= 70 else 1
        
    except Exception as e:
        print(f"💥 Security hardening failed: {e}")
        return 2

if __name__ == "__main__":
    import sys
    sys.exit(main())