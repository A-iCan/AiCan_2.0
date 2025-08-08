#!/usr/bin/env python3
"""
Production Maintenance Scheduler
Automated scheduling and execution of maintenance tasks
"""

import asyncio
import json
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List


class MaintenanceScheduler:
    """Automated production maintenance scheduling system"""
    
    def __init__(self):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.maintenance_db = self.base_path / "data/production/maintenance.json"
        self.maintenance_log = []
        
        # Maintenance task definitions
        self.maintenance_tasks = {
            "daily": [
                {
                    "name": "system_health_check",
                    "command": "python3 production_monitoring_dashboard.py --once",
                    "timeout": 30,
                    "critical": True,
                    "description": "Daily system health verification"
                },
                {
                    "name": "security_scan",
                    "command": "python3 scripts/fast_security_scan.py",
                    "timeout": 60,
                    "critical": True,
                    "description": "Daily security vulnerability scan"
                },
                {
                    "name": "alert_system_check",
                    "command": "python3 automated_alert_system.py --check",
                    "timeout": 30,
                    "critical": False,
                    "description": "Verify alert system functionality"
                },
                {
                    "name": "fast_backup",
                    "command": "./scripts/fast_backup.sh",
                    "timeout": 300,
                    "critical": True,
                    "description": "Daily incremental backup"
                }
            ],
            "weekly": [
                {
                    "name": "comprehensive_testing",
                    "command": "python3 comprehensive_integration_tests.py",
                    "timeout": 600,
                    "critical": True,
                    "description": "Weekly comprehensive system testing"
                },
                {
                    "name": "security_remediation",
                    "command": "python3 security_remediation_system.py --scan",
                    "timeout": 120,
                    "critical": True,
                    "description": "Weekly security remediation check"
                },
                {
                    "name": "performance_analysis",
                    "command": "python3 advanced_monitoring_system.py --trends",
                    "timeout": 60,
                    "critical": False,
                    "description": "Weekly performance trend analysis"
                },
                {
                    "name": "full_backup",
                    "command": "./scripts/automated_backup.sh",
                    "timeout": 1800,
                    "critical": True,
                    "description": "Weekly full system backup"
                }
            ],
            "monthly": [
                {
                    "name": "production_certificate_renewal",
                    "command": "python3 production_readiness_certificate.py",
                    "timeout": 180,
                    "critical": True,
                    "description": "Monthly production certificate renewal"
                },
                {
                    "name": "disaster_recovery_test",
                    "command": "python3 disaster_recovery_procedures.py --verify",
                    "timeout": 300,
                    "critical": True,
                    "description": "Monthly disaster recovery verification"
                },
                {
                    "name": "system_optimization",
                    "command": "python3 advanced_monitoring_system.py --alerts",
                    "timeout": 120,
                    "critical": False,
                    "description": "Monthly system optimization analysis"
                },
                {
                    "name": "ci_cd_pipeline_validation",
                    "command": "python3 ci_cd_automation_system.py --validate",
                    "timeout": 900,
                    "critical": True,
                    "description": "Monthly CI/CD pipeline validation"
                }
            ]
        }
    
    def load_maintenance_history(self) -> Dict[str, Any]:
        """Load maintenance execution history"""
        if self.maintenance_db.exists():
            try:
                with open(self.maintenance_db) as f:
                    return json.load(f)
            except Exception:
                pass
        
        return {
            "last_daily": None,
            "last_weekly": None,
            "last_monthly": None,
            "execution_history": [],
            "maintenance_stats": {
                "total_executions": 0,
                "successful_executions": 0,
                "failed_executions": 0
            }
        }
    
    def save_maintenance_history(self, history: Dict[str, Any]):
        """Save maintenance execution history"""
        self.maintenance_db.parent.mkdir(parents=True, exist_ok=True)
        with open(self.maintenance_db, 'w') as f:
            json.dump(history, f, indent=2)
    
    def log_maintenance_task(self, task: str, status: str, duration: float = 0, details: str = ""):
        """Log maintenance task execution"""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "task": task,
            "status": status,
            "duration": duration,
            "details": details
        }
        
        self.maintenance_log.append(log_entry)
        
        status_icon = {"SUCCESS": "✅", "FAILED": "❌", "STARTED": "🔄", "SKIPPED": "⏭️"}.get(status, "📋")
        duration_str = f" ({duration:.1f}s)" if duration > 0 else ""
        
        print(f"{status_icon} {task}: {status}{duration_str}")
        if details and status == "FAILED":
            print(f"    Details: {details}")
    
    def execute_maintenance_task(self, task_config: Dict[str, Any]) -> bool:
        """Execute a single maintenance task"""
        task_name = task_config["name"]
        command = task_config["command"]
        timeout = task_config.get("timeout", 120)
        
        start_time = time.time()
        self.log_maintenance_task(task_name, "STARTED")
        
        try:
            result = subprocess.run(
                command.split() if isinstance(command, str) else command,
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=self.base_path
            )
            
            duration = time.time() - start_time
            success = result.returncode == 0
            
            if success:
                self.log_maintenance_task(task_name, "SUCCESS", duration)
            else:
                error_msg = result.stderr[:200] if result.stderr else f"Exit code: {result.returncode}"
                self.log_maintenance_task(task_name, "FAILED", duration, error_msg)
            
            return success
            
        except subprocess.TimeoutExpired:
            duration = time.time() - start_time
            self.log_maintenance_task(task_name, "FAILED", duration, f"Timeout after {timeout}s")
            return False
        
        except Exception as e:
            duration = time.time() - start_time
            self.log_maintenance_task(task_name, "FAILED", duration, str(e))
            return False
    
    def check_maintenance_due(self, history: Dict[str, Any]) -> Dict[str, bool]:
        """Check which maintenance cycles are due"""
        now = datetime.utcnow()
        
        due_checks = {
            "daily": True,  # Daily always runs if not done today
            "weekly": True,
            "monthly": True
        }
        
        # Check daily maintenance
        last_daily = history.get("last_daily")
        if last_daily:
            last_daily_date = datetime.fromisoformat(last_daily).date()
            if last_daily_date == now.date():
                due_checks["daily"] = False
        
        # Check weekly maintenance (run on Sundays or if >7 days)
        last_weekly = history.get("last_weekly")
        if last_weekly:
            days_since_weekly = (now - datetime.fromisoformat(last_weekly)).days
            if days_since_weekly < 7 and now.weekday() != 6:  # Sunday = 6
                due_checks["weekly"] = False
        
        # Check monthly maintenance (run on 1st of month or if >30 days)
        last_monthly = history.get("last_monthly")
        if last_monthly:
            days_since_monthly = (now - datetime.fromisoformat(last_monthly)).days
            if days_since_monthly < 30 and now.day != 1:
                due_checks["monthly"] = False
        
        return due_checks
    
    async def run_maintenance_cycle(self, cycle_type: str, force: bool = False) -> Dict[str, Any]:
        """Run a specific maintenance cycle"""
        if cycle_type not in self.maintenance_tasks:
            raise ValueError(f"Invalid maintenance cycle: {cycle_type}")
        
        cycle_start = datetime.utcnow()
        tasks = self.maintenance_tasks[cycle_type]
        
        print(f"🔧 STARTING {cycle_type.upper()} MAINTENANCE CYCLE")
        print("=" * 60)
        print(f"Tasks: {len(tasks)}")
        print(f"Forced execution: {force}")
        
        successful_tasks = 0
        failed_critical_tasks = 0
        
        for i, task_config in enumerate(tasks, 1):
            print(f"\n📋 Task {i}/{len(tasks)}: {task_config['name']}")
            print(f"Description: {task_config['description']}")
            print("-" * 40)
            
            success = self.execute_maintenance_task(task_config)
            
            if success:
                successful_tasks += 1
            elif task_config.get("critical", False):
                failed_critical_tasks += 1
        
        # Update maintenance history
        history = self.load_maintenance_history()
        history[f"last_{cycle_type}"] = cycle_start.isoformat()
        history["execution_history"].append({
            "cycle_type": cycle_type,
            "timestamp": cycle_start.isoformat(),
            "successful_tasks": successful_tasks,
            "total_tasks": len(tasks),
            "failed_critical_tasks": failed_critical_tasks,
            "maintenance_log": self.maintenance_log.copy()
        })
        
        # Update stats
        history["maintenance_stats"]["total_executions"] += 1
        if failed_critical_tasks == 0:
            history["maintenance_stats"]["successful_executions"] += 1
        else:
            history["maintenance_stats"]["failed_executions"] += 1
        
        # Keep only last 100 history entries
        history["execution_history"] = history["execution_history"][-100:]
        
        self.save_maintenance_history(history)
        
        # Generate cycle report
        cycle_duration = (datetime.utcnow() - cycle_start).total_seconds()
        
        cycle_report = {
            "cycle_type": cycle_type,
            "timestamp": cycle_start.isoformat(),
            "duration_seconds": cycle_duration,
            "successful_tasks": successful_tasks,
            "total_tasks": len(tasks),
            "failed_critical_tasks": failed_critical_tasks,
            "overall_success": failed_critical_tasks == 0,
            "maintenance_log": self.maintenance_log
        }
        
        # Display results
        print("\n" + "=" * 60)
        print(f"📊 {cycle_type.upper()} MAINTENANCE SUMMARY")
        print("=" * 60)
        
        if cycle_report["overall_success"]:
            print("✅ MAINTENANCE SUCCESSFUL")
        else:
            print("⚠️ MAINTENANCE COMPLETED WITH ISSUES")
        
        print(f"⏱️  Duration: {cycle_duration:.1f} seconds")
        print(f"📈 Successful tasks: {successful_tasks}/{len(tasks)}")
        
        if failed_critical_tasks > 0:
            print(f"🚨 Failed critical tasks: {failed_critical_tasks}")
        
        # Save cycle report
        report_path = self.base_path / f"reports/maintenance_{cycle_type}_report_{int(cycle_start.timestamp())}.json"
        report_path.parent.mkdir(exist_ok=True)
        
        with open(report_path, 'w') as f:
            json.dump(cycle_report, f, indent=2)
        
        print(f"📄 Report saved to: {report_path}")
        
        return cycle_report
    
    async def run_automated_maintenance(self) -> Dict[str, Any]:
        """Run automated maintenance based on schedules"""
        print("🤖 AUTOMATED MAINTENANCE SCHEDULER")
        print("=" * 60)
        
        # Load maintenance history
        history = self.load_maintenance_history()
        
        # Check what maintenance is due
        due_checks = self.check_maintenance_due(history)
        
        print("📅 Maintenance Schedule Check:")
        for cycle_type, is_due in due_checks.items():
            status = "⏰ DUE" if is_due else "✅ CURRENT"
            last_run = history.get(f"last_{cycle_type}", "Never")
            print(f"  {cycle_type.upper()}: {status} (Last: {last_run[:19] if last_run != 'Never' else 'Never'})")
        
        maintenance_results = {}
        
        # Execute due maintenance cycles
        for cycle_type, is_due in due_checks.items():
            if is_due:
                print(f"\n🔧 Executing {cycle_type} maintenance...")
                try:
                    result = await self.run_maintenance_cycle(cycle_type)
                    maintenance_results[cycle_type] = result
                except Exception as e:
                    print(f"❌ {cycle_type} maintenance failed: {e}")
                    maintenance_results[cycle_type] = {"error": str(e)}
        
        if not any(due_checks.values()):
            print("\n✅ All maintenance cycles are current - no action needed")
        
        # Generate summary report
        summary_report = {
            "timestamp": datetime.utcnow().isoformat(),
            "maintenance_due_checks": due_checks,
            "cycles_executed": len(maintenance_results),
            "maintenance_results": maintenance_results,
            "maintenance_history": history
        }
        
        summary_path = self.base_path / f"reports/maintenance_summary_{int(time.time())}.json"
        with open(summary_path, 'w') as f:
            json.dump(summary_report, f, indent=2)
        
        print(f"\n📄 Maintenance summary saved to: {summary_path}")
        
        return summary_report
    
    def generate_maintenance_schedule(self) -> str:
        """Generate maintenance schedule documentation"""
        schedule_doc = f"""# AiCan 2.0 Production Maintenance Schedule

Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Daily Maintenance Tasks
Executed every day to ensure system health and security.

"""
        
        for task in self.maintenance_tasks["daily"]:
            schedule_doc += f"### {task['name'].replace('_', ' ').title()}\n"
            schedule_doc += f"- **Command**: `{task['command']}`\n"
            schedule_doc += f"- **Timeout**: {task['timeout']} seconds\n"
            schedule_doc += f"- **Critical**: {'Yes' if task['critical'] else 'No'}\n"
            schedule_doc += f"- **Description**: {task['description']}\n\n"
        
        schedule_doc += "## Weekly Maintenance Tasks\nExecuted every Sunday or when 7+ days have passed.\n\n"
        
        for task in self.maintenance_tasks["weekly"]:
            schedule_doc += f"### {task['name'].replace('_', ' ').title()}\n"
            schedule_doc += f"- **Command**: `{task['command']}`\n"
            schedule_doc += f"- **Timeout**: {task['timeout']} seconds\n"
            schedule_doc += f"- **Critical**: {'Yes' if task['critical'] else 'No'}\n"
            schedule_doc += f"- **Description**: {task['description']}\n\n"
        
        schedule_doc += "## Monthly Maintenance Tasks\nExecuted on the 1st of each month or when 30+ days have passed.\n\n"
        
        for task in self.maintenance_tasks["monthly"]:
            schedule_doc += f"### {task['name'].replace('_', ' ').title()}\n"
            schedule_doc += f"- **Command**: `{task['command']}`\n"
            schedule_doc += f"- **Timeout**: {task['timeout']} seconds\n"
            schedule_doc += f"- **Critical**: {'Yes' if task['critical'] else 'No'}\n"
            schedule_doc += f"- **Description**: {task['description']}\n\n"
        
        schedule_doc += """## Usage

### Automated Maintenance
```bash
python3 production_maintenance_scheduler.py
```

### Manual Maintenance Cycles
```bash
# Daily maintenance
python3 production_maintenance_scheduler.py daily

# Weekly maintenance
python3 production_maintenance_scheduler.py weekly

# Monthly maintenance  
python3 production_maintenance_scheduler.py monthly
```

### Force Execution
```bash
python3 production_maintenance_scheduler.py daily --force
```

## Monitoring
- Maintenance logs: `data/production/maintenance.json`
- Execution reports: `reports/maintenance_*_report_*.json`
- Summary reports: `reports/maintenance_summary_*.json`
"""
        
        return schedule_doc


async def main():
    """Main maintenance scheduler execution"""
    scheduler = MaintenanceScheduler()
    
    if len(sys.argv) > 1:
        cycle_type = sys.argv[1].lower()
        
        if cycle_type == "schedule":
            # Generate schedule documentation
            schedule_doc = scheduler.generate_maintenance_schedule()
            schedule_path = scheduler.base_path / "MAINTENANCE_SCHEDULE.md"
            
            with open(schedule_path, 'w') as f:
                f.write(schedule_doc)
            
            print(f"📄 Maintenance schedule generated: {schedule_path}")
            
        elif cycle_type in ["daily", "weekly", "monthly"]:
            # Run specific maintenance cycle
            force = "--force" in sys.argv
            await scheduler.run_maintenance_cycle(cycle_type, force)
            
        else:
            print("Usage: python3 production_maintenance_scheduler.py [daily|weekly|monthly|schedule] [--force]")
    else:
        # Run automated maintenance
        await scheduler.run_automated_maintenance()


if __name__ == "__main__":
    asyncio.run(main())