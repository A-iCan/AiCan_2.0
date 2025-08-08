#!/usr/bin/env python3
"""
SOLID-Compliant Security System
Strictly follows CLAUDE.md SOLID template
"""

from typing import Protocol, Any, Dict, List
from pathlib import Path
import json
import logging

# Step 1: Define interfaces first (MANDATORY SOLID template)
class ISecurityScanner(Protocol):
    """Interface for security scanning"""
    def scan(self, data: Any) -> Any: ...

class ISecurityHardener(Protocol):
    """Interface for security hardening"""
    def harden(self, data: Any) -> Any: ...

class ISecurityReporter(Protocol):
    """Interface for security reporting"""
    def generate_report(self, data: Any) -> Any: ...

class ILogger(Protocol):
    """Interface for logging"""
    def log(self, message: str) -> None: ...

# Step 2: Single-responsibility implementation
class SecurityLogger:
    """Single responsibility: Logging security events"""
    
    def __init__(self, log_path: Path):
        self._log_path = log_path
        self._setup_logging()
    
    def _setup_logging(self):
        """Setup logging configuration"""
        self._log_path.parent.mkdir(parents=True, exist_ok=True)
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - SECURITY - %(message)s',
            handlers=[
                logging.FileHandler(self._log_path),
                logging.StreamHandler()
            ]
        )
        self._logger = logging.getLogger('Security')
    
    def log(self, message: str) -> None:
        """Log security message"""
        self._logger.info(message)

class FilePermissionScanner:
    """Single responsibility: Scanning file permissions"""
    
    def __init__(self, ilogger: ILogger):
        self._logger = ilogger
    
    def scan(self, base_path: Path) -> Dict[str, Any]:
        """Scan file permissions"""
        self._logger.log("🔒 Scanning file permissions")
        
        issues = []
        config_files = list(base_path.glob("config/*.json"))
        
        for file_path in config_files:
            try:
                current_perm = file_path.stat().st_mode & 0o777
                if current_perm != 0o600:
                    issues.append({
                        'file': str(file_path),
                        'current': oct(current_perm),
                        'expected': oct(0o600)
                    })
            except Exception:
                pass
        
        return {
            'scanner': 'FilePermissionScanner',
            'issues': issues,
            'count': len(issues)
        }

class SecurityHardener:
    """Single responsibility: Hardening security"""
    
    def __init__(self, ilogger: ILogger):
        self._logger = ilogger
    
    def harden(self, scan_results: Dict[str, Any]) -> List[str]:
        """Apply security hardening"""
        self._logger.log("🛡️ Applying security hardening")
        
        actions = []
        
        if scan_results.get('issues'):
            for issue in scan_results['issues']:
                try:
                    file_path = Path(issue['file'])
                    file_path.chmod(0o600)
                    actions.append(f"Fixed permissions: {file_path}")
                except Exception:
                    pass
        
        return actions

class SecurityReporter:
    """Single responsibility: Generating security reports"""
    
    def __init__(self, ilogger: ILogger):
        self._logger = ilogger
    
    def generate_report(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate security assessment report"""
        self._logger.log("📊 Generating security report")
        
        total_issues = results.get('count', 0)
        security_score = 100 if total_issues == 0 else max(50, 100 - (total_issues * 10))
        
        return {
            'security_score': security_score,
            'total_issues': total_issues,
            'timestamp': str(Path(__file__).stat().st_mtime),
            'compliant': security_score >= 80
        }

# Step 3: Factory for creation (MANDATORY SOLID template)
class SecuritySystemFactory:
    """Factory for creating security components"""
    
    @staticmethod
    def create_scanner(ilogger: ILogger) -> ISecurityScanner:
        """Create security scanner with dependency injection"""
        return FilePermissionScanner(ilogger)
    
    @staticmethod
    def create_hardener(ilogger: ILogger) -> ISecurityHardener:
        """Create security hardener with dependency injection"""
        return SecurityHardener(ilogger)
    
    @staticmethod
    def create_reporter(ilogger: ILogger) -> ISecurityReporter:
        """Create security reporter with dependency injection"""
        return SecurityReporter(ilogger)
    
    @staticmethod
    def create_logger(log_path: Path) -> ILogger:
        """Create logger"""
        return SecurityLogger(log_path)

# Step 4: Main orchestrator with dependency injection
class SecurityOrchestrator:
    """Orchestrates security operations using injected dependencies"""
    
    def __init__(self, 
                 iscanner: ISecurityScanner, 
                 ihardener: ISecurityHardener, 
                 ireporter: ISecurityReporter,
                 ilogger: ILogger):
        self._scanner = iscanner
        self._hardener = ihardener
        self._reporter = ireporter
        self._logger = ilogger
    
    def run_assessment(self, base_path: Path) -> Dict[str, Any]:
        """Run complete security assessment"""
        self._logger.log("🔒 Starting security assessment")
        
        # Scan for issues
        scan_results = self._scanner.scan(base_path)
        
        # Apply hardening
        hardening_actions = self._hardener.harden(scan_results)
        
        # Generate report
        report = self._reporter.generate_report(scan_results)
        report['hardening_actions'] = hardening_actions
        
        return report

def main():
    """Main function following SOLID principles"""
    base_path = Path("/Users/nguythe/AiCan_2.0")
    log_path = base_path / "logs" / "security" / "security.log"
    
    try:
        # Create dependencies using factory
        logger = SecuritySystemFactory.create_logger(log_path)
        scanner = SecuritySystemFactory.create_scanner(logger)
        hardener = SecuritySystemFactory.create_hardener(logger)
        reporter = SecuritySystemFactory.create_reporter(logger)
        
        # Create orchestrator with dependency injection
        orchestrator = SecurityOrchestrator(scanner, hardener, reporter, logger)
        
        # Run assessment
        result = orchestrator.run_assessment(base_path)
        
        # Print results
        print(f"\n🔒 Security Score: {result['security_score']}/100")
        print(f"📊 Issues Found: {result['total_issues']}")
        print(f"🛡️ Actions Taken: {len(result.get('hardening_actions', []))}")
        
        return 0 if result['compliant'] else 1
        
    except Exception as e:
        print(f"💥 Security assessment failed: {e}")
        return 2

if __name__ == "__main__":
    import sys
    sys.exit(main())