#!/usr/bin/env python3
"""
Security Remediation System
Addresses security findings and implements secure coding practices
"""

import json
import os
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List


class SecurityRemediationSystem:
    """Automated security issue remediation"""
    
    def __init__(self):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.remediation_log = []
        
        # Environment variable mapping for common secrets
        self.secret_patterns = {
            r'(api_key\s*=\s*["\'][^"\']+["\'])': 'API_KEY',
            r'(password\s*=\s*["\'][^"\']+["\'])': 'PASSWORD', 
            r'(secret\s*=\s*["\'][^"\']+["\'])': 'SECRET',
            r'(key\s*=\s*["\'][^"\']+["\'])': 'API_KEY',
            r'(token\s*=\s*["\'][^"\']+["\'])': 'ACCESS_TOKEN'
        }
    
    def log_remediation(self, action: str, file_path: str, details: str = ""):
        """Log remediation action"""
        record = {
            "timestamp": datetime.utcnow().isoformat(),
            "action": action,
            "file": str(file_path),
            "details": details
        }
        self.remediation_log.append(record)
        print(f"🔧 {action}: {file_path.name} - {details}")
    
    def create_secure_env_template(self):
        """Create secure environment variable template"""
        env_template = """# AiCan 2.0 Environment Variables
# Copy this file to .env and update with your actual values
# Never commit .env file to version control

# API Configuration
API_KEY=your_api_key_here
SECRET=your_secret_here
PASSWORD=your_password_here
ACCESS_TOKEN=your_token_here

# Database Configuration
DATABASE_URL=sqlite:///data/production/main.db
DATABASE_SECRET=your_database_secret

# External Services
OPENAI_API_KEY=your_openai_key
WEBHOOK_SECRET=your_webhook_secret

# Security Keys
ENCRYPTION_KEY=your_encryption_key
SESSION_SECRET=your_session_secret
"""
        
        env_template_path = self.base_path / ".env.template"
        with open(env_template_path, 'w') as f:
            f.write(env_template)
        
        # Create .gitignore entry for .env
        gitignore_path = self.base_path / ".gitignore"
        gitignore_content = "\n# Environment variables\n.env\n.env.local\n*.key\n"
        
        if gitignore_path.exists():
            with open(gitignore_path, 'a') as f:
                f.write(gitignore_content)
        else:
            with open(gitignore_path, 'w') as f:
                f.write(gitignore_content)
        
        self.log_remediation("CREATE_ENV_TEMPLATE", env_template_path, "Secure environment template created")
    
    def remediate_file_secrets(self, file_path: Path) -> bool:
        """Remediate hardcoded secrets in a specific file"""
        try:
            # Skip if file is too large (> 1MB) or binary
            if file_path.stat().st_size > 1024 * 1024:
                return False
            
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            original_content = content
            changes_made = 0
            
            # Replace hardcoded secrets with environment variable references
            for pattern, env_var in self.secret_patterns.items():
                matches = re.findall(pattern, content, re.IGNORECASE)
                
                for match in matches:
                    # Only replace if it looks like an actual hardcoded value (not a placeholder)
                    if any(bad_word in match.lower() for bad_word in ['example', 'placeholder', 'your_', 'test', 'demo']):
                        continue
                    
                    # Replace with environment variable reference
                    env_reference = f'os.getenv("{env_var}", "default_value")'
                    
                    # Add import if not present
                    if 'import os' not in content:
                        content = 'import os\n' + content
                    
                    # Replace the hardcoded value
                    content = content.replace(match, env_reference)
                    changes_made += 1
            
            # Only write if changes were made
            if changes_made > 0:
                # Create backup
                backup_path = file_path.with_suffix(f"{file_path.suffix}.backup_{int(datetime.now().timestamp())}")
                shutil.copy2(file_path, backup_path)
                
                # Write remediated content
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                
                self.log_remediation("REMEDIATE_SECRETS", file_path, f"Fixed {changes_made} hardcoded secrets")
                return True
            
            return False
            
        except Exception as e:
            self.log_remediation("REMEDIATION_ERROR", file_path, f"Error: {str(e)}")
            return False
    
    def create_security_policy_file(self):
        """Create security policy documentation"""
        security_policy = """# Security Policy for AiCan 2.0

## Secure Coding Practices

### Environment Variables
- All secrets, API keys, and passwords MUST be stored in environment variables
- Use `.env` files for local development (never commit to version control)
- Production secrets should be managed by secure key management systems

### Database Security
- Database files must have 600 permissions (owner read/write only)
- Use encrypted connections for remote databases
- Regular security audits and vulnerability scans

### Code Security
- No hardcoded secrets in source code
- Input validation for all user inputs
- Secure session management
- Regular dependency security updates

### Access Control
- Principle of least privilege
- Strong authentication mechanisms
- Audit logging for sensitive operations
- Regular access reviews

## Security Scanning
Run security scans regularly:
```bash
python3 scripts/fast_security_scan.py
python3 security_remediation_system.py --scan
```

## Incident Response
1. Identify and contain security incidents
2. Document all findings and remediation steps
3. Implement fixes and verify effectiveness
4. Update security policies and procedures

Last Updated: {timestamp}
""".format(timestamp=datetime.now().strftime('%Y-%m-%d'))
        
        policy_path = self.base_path / "SECURITY.md"
        with open(policy_path, 'w') as f:
            f.write(security_policy)
        
        self.log_remediation("CREATE_SECURITY_POLICY", policy_path, "Security policy documentation created")
    
    def secure_file_permissions(self):
        """Secure file permissions for sensitive files"""
        sensitive_patterns = [
            "*.key",
            "*.pem", 
            "*.p12",
            "*.env",
            "secrets.*",
            "credentials.*"
        ]
        
        secured_count = 0
        
        for pattern in sensitive_patterns:
            for file_path in self.base_path.rglob(pattern):
                if file_path.is_file():
                    try:
                        # Set restrictive permissions (600)
                        file_path.chmod(0o600)
                        secured_count += 1
                    except Exception as e:
                        self.log_remediation("PERMISSION_ERROR", file_path, str(e))
        
        if secured_count > 0:
            self.log_remediation("SECURE_PERMISSIONS", Path("sensitive_files"), f"Secured {secured_count} files")
    
    def run_comprehensive_remediation(self) -> Dict[str, Any]:
        """Run comprehensive security remediation"""
        print("🛡️  STARTING COMPREHENSIVE SECURITY REMEDIATION")
        print("=" * 60)
        
        remediation_start = datetime.utcnow()
        
        # Step 1: Create secure environment template
        self.create_secure_env_template()
        
        # Step 2: Secure file permissions
        self.secure_file_permissions()
        
        # Step 3: Remediate hardcoded secrets in Python files
        python_files = list(self.base_path.glob("*.py"))
        remediated_files = 0
        
        for py_file in python_files:
            if self.remediate_file_secrets(py_file):
                remediated_files += 1
        
        # Step 4: Create security policy
        self.create_security_policy_file()
        
        # Step 5: Generate remediation report
        remediation_duration = (datetime.utcnow() - remediation_start).total_seconds()
        
        report = {
            "timestamp": datetime.utcnow().isoformat(),
            "duration_seconds": remediation_duration,
            "actions_taken": len(self.remediation_log),
            "files_remediated": remediated_files,
            "remediation_log": self.remediation_log,
            "recommendations": [
                "Review and update .env.template with actual values",
                "Test all applications after secret remediation",
                "Implement automated security scanning in CI/CD pipeline",
                "Regular security audits and penetration testing",
                "Employee security awareness training"
            ]
        }
        
        # Save report
        report_path = self.base_path / f"reports/security_remediation_report_{int(remediation_start.timestamp())}.json"
        report_path.parent.mkdir(exist_ok=True)
        
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        print("\n" + "=" * 60)
        print("✅ SECURITY REMEDIATION COMPLETED")
        print("=" * 60)
        print(f"⏱️  Duration: {remediation_duration:.1f} seconds")
        print(f"📝 Actions taken: {len(self.remediation_log)}")
        print(f"🔧 Files remediated: {remediated_files}")
        print(f"📄 Report saved to: {report_path}")
        
        print("\n🔍 NEXT STEPS:")
        for i, rec in enumerate(report["recommendations"][:3], 1):
            print(f"  {i}. {rec}")
        
        return report


def main():
    """Main security remediation execution"""
    import sys
    
    remediation = SecurityRemediationSystem()
    
    if len(sys.argv) > 1 and sys.argv[1] == "--scan":
        # Run security scan only
        print("🔍 Running security scan...")
        import subprocess
        result = subprocess.run([sys.executable, "scripts/fast_security_scan.py"], 
                              capture_output=True, text=True)
        print(result.stdout)
        if result.stderr:
            print(result.stderr)
    else:
        # Run full remediation
        remediation.run_comprehensive_remediation()


if __name__ == "__main__":
    main()