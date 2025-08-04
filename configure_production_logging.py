#!/usr/bin/env python3
"""
Configure Production Logging and Alerts for AiCan 2.0
Sets up centralized logging, log rotation, and alert rules
"""

import os
import json
import logging
import logging.handlers
from pathlib import Path
from datetime import datetime

class ProductionLoggingConfig:
    def __init__(self):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.log_dir = self.base_path / "logs"
        self.config_dir = self.base_path / "config"
        
    def setup_logging_directories(self):
        """Create logging directory structure"""
        directories = [
            "agents",
            "monitoring",
            "security",
            "performance",
            "errors",
            "audit"
        ]
        
        for dir_name in directories:
            dir_path = self.log_dir / dir_name
            dir_path.mkdir(parents=True, exist_ok=True)
            print(f"✅ Created log directory: {dir_path}")
    
    def create_logging_config(self):
        """Create centralized logging configuration"""
        config = {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "standard": {
                    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
                },
                "detailed": {
                    "format": "%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(funcName)s() - %(message)s"
                },
                "json": {
                    "format": '{"time": "%(asctime)s", "name": "%(name)s", "level": "%(levelname)s", "message": "%(message)s"}'
                }
            },
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "level": "INFO",
                    "formatter": "standard",
                    "stream": "ext://sys.stdout"
                },
                "file_agent": {
                    "class": "logging.handlers.RotatingFileHandler",
                    "level": "DEBUG",
                    "formatter": "detailed",
                    "filename": str(self.log_dir / "agents" / "all_agents.log"),
                    "maxBytes": 10485760,  # 10MB
                    "backupCount": 5
                },
                "file_error": {
                    "class": "logging.handlers.RotatingFileHandler",
                    "level": "ERROR",
                    "formatter": "detailed",
                    "filename": str(self.log_dir / "errors" / "errors.log"),
                    "maxBytes": 10485760,
                    "backupCount": 10
                },
                "file_security": {
                    "class": "logging.handlers.RotatingFileHandler",
                    "level": "INFO",
                    "formatter": "json",
                    "filename": str(self.log_dir / "security" / "security.log"),
                    "maxBytes": 10485760,
                    "backupCount": 10
                },
                "file_audit": {
                    "class": "logging.handlers.RotatingFileHandler",
                    "level": "INFO",
                    "formatter": "json",
                    "filename": str(self.log_dir / "audit" / "audit.log"),
                    "maxBytes": 10485760,
                    "backupCount": 30
                }
            },
            "loggers": {
                "aican.agents": {
                    "handlers": ["console", "file_agent"],
                    "level": "DEBUG",
                    "propagate": False
                },
                "aican.security": {
                    "handlers": ["file_security", "file_error"],
                    "level": "INFO",
                    "propagate": False
                },
                "aican.audit": {
                    "handlers": ["file_audit"],
                    "level": "INFO",
                    "propagate": False
                }
            },
            "root": {
                "level": "INFO",
                "handlers": ["console", "file_error"]
            }
        }
        
        # Save configuration
        config_file = self.config_dir / "logging_config.json"
        with open(config_file, 'w') as f:
            json.dump(config, f, indent=2)
        
        print(f"✅ Created logging configuration: {config_file}")
        return config
    
    def create_alert_rules(self):
        """Create alert rules for critical events"""
        alert_rules = {
            "rules": [
                {
                    "name": "critical_error",
                    "pattern": "CRITICAL|ERROR.*Exception",
                    "action": "log_and_notify",
                    "severity": "high",
                    "cooldown_minutes": 5
                },
                {
                    "name": "security_violation",
                    "pattern": "SECURITY.*VIOLATION|UNAUTHORIZED|BREACH",
                    "action": "immediate_notify",
                    "severity": "critical",
                    "cooldown_minutes": 0
                },
                {
                    "name": "process_failure",
                    "pattern": "Process.*failed|Agent.*stopped|FATAL",
                    "action": "restart_and_notify",
                    "severity": "high",
                    "cooldown_minutes": 10
                },
                {
                    "name": "performance_degradation",
                    "pattern": "PERFORMANCE.*WARNING|SLOW.*RESPONSE|TIMEOUT",
                    "action": "log",
                    "severity": "medium",
                    "cooldown_minutes": 15
                },
                {
                    "name": "approval_rejection",
                    "pattern": "APPROVAL.*REJECTED|DENIED.*REQUEST",
                    "action": "audit_log",
                    "severity": "medium",
                    "cooldown_minutes": 0
                }
            ],
            "actions": {
                "log": {
                    "type": "log_to_file",
                    "file": "logs/monitoring/alerts.log"
                },
                "log_and_notify": {
                    "type": "multi",
                    "actions": ["log", "console_alert"]
                },
                "immediate_notify": {
                    "type": "multi",
                    "actions": ["log", "console_alert", "create_incident"]
                },
                "restart_and_notify": {
                    "type": "multi",
                    "actions": ["log", "console_alert", "attempt_restart"]
                },
                "audit_log": {
                    "type": "log_to_file",
                    "file": "logs/audit/security_events.log"
                }
            }
        }
        
        # Save alert rules
        alert_file = self.config_dir / "alert_rules.json"
        with open(alert_file, 'w') as f:
            json.dump(alert_rules, f, indent=2)
        
        print(f"✅ Created alert rules: {alert_file}")
        return alert_rules
    
    def create_log_rotation_script(self):
        """Create log rotation script"""
        script_content = '''#!/bin/bash
# Log rotation script for AiCan 2.0

LOG_DIR="/Users/nguythe/AiCan_2.0/logs"
ARCHIVE_DIR="$LOG_DIR/archive"
RETENTION_DAYS=30

# Create archive directory
mkdir -p "$ARCHIVE_DIR"

# Function to rotate logs
rotate_logs() {
    local log_type=$1
    local dir="$LOG_DIR/$log_type"
    
    if [ -d "$dir" ]; then
        echo "Rotating $log_type logs..."
        
        # Find logs older than 1 day and compress
        find "$dir" -name "*.log" -type f -mtime +0 -exec gzip {} \\;
        
        # Move compressed logs to archive
        find "$dir" -name "*.log.gz" -exec mv {} "$ARCHIVE_DIR/" \\;
        
        # Delete archives older than retention period
        find "$ARCHIVE_DIR" -name "*.log.gz" -mtime +$RETENTION_DAYS -delete
    fi
}

# Rotate different log types
rotate_logs "agents"
rotate_logs "monitoring"
rotate_logs "security"
rotate_logs "errors"
rotate_logs "audit"

echo "Log rotation completed at $(date)"
'''
        
        script_file = self.base_path / "scripts" / "rotate_logs.sh"
        script_file.parent.mkdir(exist_ok=True)
        
        with open(script_file, 'w') as f:
            f.write(script_content)
        
        # Make executable
        os.chmod(script_file, 0o755)
        
        print(f"✅ Created log rotation script: {script_file}")
        return script_file
    
    def create_log_analyzer(self):
        """Create log analysis script"""
        analyzer_content = '''#!/usr/bin/env python3
"""Log analyzer for production monitoring"""

import re
import json
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

class LogAnalyzer:
    def __init__(self):
        self.log_dir = Path("/Users/nguythe/AiCan_2.0/logs")
        
    def analyze_errors(self, hours=24):
        """Analyze error patterns in recent logs"""
        error_pattern = re.compile(r'ERROR|CRITICAL|Exception|Failed')
        errors = Counter()
        
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        for log_file in self.log_dir.rglob("*.log"):
            try:
                with open(log_file, 'r') as f:
                    for line in f:
                        if error_pattern.search(line):
                            # Extract error type
                            if 'ERROR' in line:
                                errors['ERROR'] += 1
                            elif 'CRITICAL' in line:
                                errors['CRITICAL'] += 1
                            elif 'Exception' in line:
                                errors['Exception'] += 1
                            elif 'Failed' in line:
                                errors['Failed'] += 1
            except:
                pass
        
        return dict(errors)
    
    def analyze_performance(self):
        """Analyze performance metrics from logs"""
        response_times = []
        
        for log_file in self.log_dir.glob("performance/*.log"):
            try:
                with open(log_file, 'r') as f:
                    for line in f:
                        # Look for response time patterns
                        match = re.search(r'response_time[:\s]+(\d+\.?\d*)', line)
                        if match:
                            response_times.append(float(match.group(1)))
            except:
                pass
        
        if response_times:
            return {
                "avg_response_time": sum(response_times) / len(response_times),
                "max_response_time": max(response_times),
                "min_response_time": min(response_times),
                "total_requests": len(response_times)
            }
        return {}
    
    def generate_report(self):
        """Generate analysis report"""
        report = {
            "timestamp": datetime.now().isoformat(),
            "error_analysis": self.analyze_errors(),
            "performance_metrics": self.analyze_performance()
        }
        
        # Save report
        report_file = self.log_dir.parent / "reports" / f"log_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        report_file.parent.mkdir(exist_ok=True)
        
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"Analysis report saved: {report_file}")
        return report

if __name__ == "__main__":
    analyzer = LogAnalyzer()
    report = analyzer.generate_report()
    print(json.dumps(report, indent=2))
'''
        
        analyzer_file = self.base_path / "scripts" / "analyze_logs.py"
        with open(analyzer_file, 'w') as f:
            f.write(analyzer_content)
        
        os.chmod(analyzer_file, 0o755)
        print(f"✅ Created log analyzer: {analyzer_file}")
        return analyzer_file
    
    def configure_all(self):
        """Configure all logging components"""
        print("🔧 Configuring Production Logging System...")
        print("=" * 50)
        
        # Setup directories
        self.setup_logging_directories()
        
        # Create configurations
        self.create_logging_config()
        self.create_alert_rules()
        
        # Create scripts
        self.create_log_rotation_script()
        self.create_log_analyzer()
        
        print("\n✅ Production logging configuration complete!")
        print("\nNext steps:")
        print("1. Add to crontab: 0 0 * * * /Users/nguythe/AiCan_2.0/scripts/rotate_logs.sh")
        print("2. Run analyzer: python3 scripts/analyze_logs.py")
        print("3. Monitor alerts: tail -f logs/monitoring/alerts.log")

if __name__ == "__main__":
    config = ProductionLoggingConfig()
    config.configure_all()