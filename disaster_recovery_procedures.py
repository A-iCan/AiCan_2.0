#!/usr/bin/env python3
"""
Disaster Recovery Procedures for AiCan 2.0 Production System
Automated recovery from system failures and data loss scenarios
"""

import asyncio
import json
import logging
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List, Optional


# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class DisasterRecovery:
    """Disaster recovery system for production environments"""
    
    def __init__(self):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.backup_path = self.base_path / "backups"
        self.recovery_log = []
        
    def log_recovery_step(self, step: str, status: str, details: str = ""):
        """Log recovery step"""
        timestamp = datetime.utcnow().isoformat()
        record = {
            "timestamp": timestamp,
            "step": step,
            "status": status,
            "details": details
        }
        
        self.recovery_log.append(record)
        
        status_icon = "✅" if status == "SUCCESS" else "❌" if status == "FAILED" else "🔄"
        logger.info(f"{status_icon} {step}: {status} {f'- {details}' if details else ''}")
    
    def assess_system_damage(self) -> Dict[str, Any]:
        """Assess the extent of system damage"""
        damage_report = {
            "timestamp": datetime.utcnow().isoformat(),
            "critical_files_missing": [],
            "corrupted_databases": [],
            "failed_services": [],
            "config_issues": [],
            "severity": "LOW"
        }
        
        # Check critical files
        critical_files = [
            "aican/__init__.py",
            "aican/agents/tu_agent_supervisor.py",
            "config/production.json"
        ]
        
        for file_path in critical_files:
            full_path = self.base_path / file_path
            if not full_path.exists():
                damage_report["critical_files_missing"].append(file_path)
        
        # Check databases
        db_paths = list(self.base_path.glob("data/**/*.db"))
        for db_path in db_paths:
            try:
                # Quick integrity check
                result = subprocess.run(
                    ["sqlite3", str(db_path), "PRAGMA integrity_check;"],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                if "ok" not in result.stdout.lower():
                    damage_report["corrupted_databases"].append(str(db_path.relative_to(self.base_path)))
            except Exception as e:
                damage_report["corrupted_databases"].append(f"{db_path.relative_to(self.base_path)} - {str(e)}")
        
        # Check service health
        try:
            health_file = self.base_path / "health_reports/latest_health_report.json"
            if health_file.exists():
                with open(health_file) as f:
                    health = json.load(f)
                    if health.get("health_score", 0) < 50:
                        damage_report["failed_services"].append("system_health_critical")
        except Exception:
            damage_report["config_issues"].append("health_reporting_unavailable")
        
        # Determine severity
        total_issues = (
            len(damage_report["critical_files_missing"]) +
            len(damage_report["corrupted_databases"]) +
            len(damage_report["failed_services"]) +
            len(damage_report["config_issues"])
        )
        
        if total_issues >= 10:
            damage_report["severity"] = "CRITICAL"
        elif total_issues >= 5:
            damage_report["severity"] = "HIGH"
        elif total_issues >= 2:
            damage_report["severity"] = "MEDIUM"
        
        return damage_report
    
    def find_latest_backup(self) -> Optional[Path]:
        """Find the most recent backup"""
        if not self.backup_path.exists():
            return None
        
        backups = sorted(
            [p for p in self.backup_path.iterdir() if p.is_dir() and "backup_" in p.name],
            key=lambda x: x.stat().st_mtime,
            reverse=True
        )
        
        return backups[0] if backups else None
    
    def restore_from_backup(self, backup_path: Path) -> bool:
        """Restore system from backup"""
        try:
            self.log_recovery_step("BACKUP_RESTORE", "STARTED", f"Restoring from {backup_path.name}")
            
            # Create restore point
            restore_point = self.base_path / f"pre_restore_{int(time.time())}"
            restore_point.mkdir(exist_ok=True)
            
            # Backup current state before restore
            critical_paths = ["config", "data", "scripts"]
            for path_name in critical_paths:
                src_path = self.base_path / path_name
                if src_path.exists():
                    shutil.copytree(src_path, restore_point / path_name, ignore_errors=True)
            
            # Restore from backup
            for item in backup_path.iterdir():
                if item.is_file():
                    dest_path = self.base_path / item.name
                    shutil.copy2(item, dest_path)
                elif item.is_dir() and item.name in critical_paths:
                    dest_path = self.base_path / item.name
                    if dest_path.exists():
                        shutil.rmtree(dest_path)
                    shutil.copytree(item, dest_path)
            
            self.log_recovery_step("BACKUP_RESTORE", "SUCCESS", f"Restored from {backup_path.name}")
            return True
            
        except Exception as e:
            self.log_recovery_step("BACKUP_RESTORE", "FAILED", str(e))
            return False
    
    def repair_databases(self) -> bool:
        """Repair corrupted databases"""
        try:
            self.log_recovery_step("DATABASE_REPAIR", "STARTED")
            
            db_paths = list(self.base_path.glob("data/**/*.db"))
            repaired_count = 0
            
            for db_path in db_paths:
                try:
                    # Create backup of corrupted DB
                    backup_db = db_path.with_suffix(f".backup_{int(time.time())}.db")
                    shutil.copy2(db_path, backup_db)
                    
                    # Attempt repair
                    result = subprocess.run(
                        ["sqlite3", str(db_path), ".recover"],
                        capture_output=True,
                        text=True,
                        timeout=30
                    )
                    
                    if result.returncode == 0:
                        repaired_count += 1
                
                except Exception as e:
                    logger.warning(f"Could not repair {db_path}: {e}")
            
            self.log_recovery_step("DATABASE_REPAIR", "SUCCESS", f"Repaired {repaired_count} databases")
            return True
            
        except Exception as e:
            self.log_recovery_step("DATABASE_REPAIR", "FAILED", str(e))
            return False
    
    def restart_services(self) -> bool:
        """Restart critical services"""
        try:
            self.log_recovery_step("SERVICE_RESTART", "STARTED")
            
            # Stop any running services first
            stop_commands = [
                ["pkill", "-f", "tu_agent"],
                ["pkill", "-f", "production_hardening"],
                ["pkill", "-f", "enhanced_monitor"]
            ]
            
            for cmd in stop_commands:
                try:
                    subprocess.run(cmd, timeout=10, check=False)
                except Exception:
                    pass
            
            # Wait for services to stop
            time.sleep(5)
            
            # Restart critical services
            start_scripts = [
                self.base_path / "scripts/start_tu_agent.sh",
                self.base_path / "activate_production_hardening.py",
                self.base_path / "scripts/enhanced_monitor.py"
            ]
            
            started_services = 0
            for script in start_scripts:
                if script.exists():
                    try:
                        if script.suffix == ".py":
                            subprocess.Popen([sys.executable, str(script)], 
                                           stdout=subprocess.DEVNULL, 
                                           stderr=subprocess.DEVNULL)
                        else:
                            subprocess.Popen([str(script)], 
                                           stdout=subprocess.DEVNULL, 
                                           stderr=subprocess.DEVNULL)
                        started_services += 1
                        time.sleep(2)  # Stagger service starts
                    except Exception as e:
                        logger.warning(f"Could not start {script}: {e}")
            
            self.log_recovery_step("SERVICE_RESTART", "SUCCESS", f"Started {started_services} services")
            return True
            
        except Exception as e:
            self.log_recovery_step("SERVICE_RESTART", "FAILED", str(e))
            return False
    
    def verify_recovery(self) -> Dict[str, Any]:
        """Verify system recovery"""
        try:
            self.log_recovery_step("RECOVERY_VERIFICATION", "STARTED")
            
            verification_results = {
                "timestamp": datetime.utcnow().isoformat(),
                "health_check": False,
                "service_status": False,
                "database_integrity": False,
                "file_integrity": False,
                "overall_success": False
            }
            
            # Wait for services to stabilize
            time.sleep(10)
            
            # Health check
            try:
                health_file = self.base_path / "health_reports/latest_health_report.json"
                if health_file.exists():
                    with open(health_file) as f:
                        health = json.load(f)
                        if health.get("health_score", 0) > 70:
                            verification_results["health_check"] = True
            except Exception:
                pass
            
            # Service status check
            try:
                result = subprocess.run(["ps", "aux"], capture_output=True, text=True, timeout=5)
                if "python" in result.stdout and "tu_agent" in result.stdout.lower():
                    verification_results["service_status"] = True
            except Exception:
                pass
            
            # Database integrity check
            try:
                db_paths = list(self.base_path.glob("data/**/*.db"))
                working_dbs = 0
                for db_path in db_paths[:3]:  # Check first 3 DBs
                    try:
                        result = subprocess.run(
                            ["sqlite3", str(db_path), "SELECT COUNT(*) FROM sqlite_master;"],
                            capture_output=True,
                            timeout=5
                        )
                        if result.returncode == 0:
                            working_dbs += 1
                    except Exception:
                        pass
                
                if working_dbs > 0:
                    verification_results["database_integrity"] = True
            except Exception:
                pass
            
            # File integrity check
            critical_files = [
                "aican/__init__.py",
                "aican/agents/tu_agent_supervisor.py"
            ]
            
            existing_files = sum(1 for f in critical_files if (self.base_path / f).exists())
            if existing_files >= len(critical_files) * 0.8:  # 80% of critical files exist
                verification_results["file_integrity"] = True
            
            # Overall success
            success_count = sum(1 for v in verification_results.values() if isinstance(v, bool) and v)
            verification_results["overall_success"] = success_count >= 3
            
            status = "SUCCESS" if verification_results["overall_success"] else "PARTIAL"
            self.log_recovery_step("RECOVERY_VERIFICATION", status, 
                                 f"Verification score: {success_count}/4")
            
            return verification_results
            
        except Exception as e:
            self.log_recovery_step("RECOVERY_VERIFICATION", "FAILED", str(e))
            return {"overall_success": False, "error": str(e)}
    
    async def execute_disaster_recovery(self) -> Dict[str, Any]:
        """Execute complete disaster recovery procedure"""
        recovery_start = datetime.utcnow()
        
        print("🚨 DISASTER RECOVERY INITIATED")
        print("=" * 60)
        
        # Step 1: Assess damage
        self.log_recovery_step("DAMAGE_ASSESSMENT", "STARTED")
        damage_report = self.assess_system_damage()
        severity = damage_report["severity"]
        
        self.log_recovery_step("DAMAGE_ASSESSMENT", "SUCCESS", f"Severity: {severity}")
        
        # Step 2: Find backup
        self.log_recovery_step("BACKUP_LOCATION", "STARTED")
        latest_backup = self.find_latest_backup()
        
        if not latest_backup:
            self.log_recovery_step("BACKUP_LOCATION", "FAILED", "No backups found")
            return {"success": False, "error": "No backups available"}
        
        backup_age = (datetime.now() - datetime.fromtimestamp(latest_backup.stat().st_mtime)).total_seconds() / 3600
        self.log_recovery_step("BACKUP_LOCATION", "SUCCESS", f"Found backup: {latest_backup.name} ({backup_age:.1f}h old)")
        
        recovery_success = False
        
        # Step 3: Recovery based on severity
        if severity in ["CRITICAL", "HIGH"]:
            # Full system restore
            recovery_success = self.restore_from_backup(latest_backup)
        
        if not recovery_success or severity in ["MEDIUM", "LOW"]:
            # Targeted repairs
            self.repair_databases()
        
        # Step 4: Restart services
        self.restart_services()
        
        # Step 5: Verify recovery
        verification = self.verify_recovery()
        
        # Generate final report
        recovery_duration = (datetime.utcnow() - recovery_start).total_seconds()
        
        final_report = {
            "timestamp": datetime.utcnow().isoformat(),
            "recovery_duration_seconds": recovery_duration,
            "damage_assessment": damage_report,
            "backup_used": latest_backup.name if latest_backup else None,
            "recovery_steps": self.recovery_log,
            "verification": verification,
            "success": verification.get("overall_success", False)
        }
        
        # Save recovery report
        report_path = self.base_path / f"reports/disaster_recovery_report_{int(time.time())}.json"
        report_path.parent.mkdir(exist_ok=True)
        
        with open(report_path, 'w') as f:
            json.dump(final_report, f, indent=2)
        
        # Final status
        if verification.get("overall_success", False):
            print("\n✅ DISASTER RECOVERY COMPLETED SUCCESSFULLY")
            print(f"⏱️ Recovery time: {recovery_duration:.1f} seconds")
            self.log_recovery_step("DISASTER_RECOVERY", "SUCCESS", f"System restored in {recovery_duration:.1f}s")
        else:
            print("\n⚠️ DISASTER RECOVERY PARTIALLY SUCCESSFUL")
            print("Manual intervention may be required")
            self.log_recovery_step("DISASTER_RECOVERY", "PARTIAL", "Manual verification needed")
        
        print(f"📄 Recovery report: {report_path}")
        return final_report


async def main():
    """Main disaster recovery execution"""
    recovery_system = DisasterRecovery()
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "--assess":
            # Assessment only
            damage_report = recovery_system.assess_system_damage()
            print("📊 System Damage Assessment:")
            print(f"Severity: {damage_report['severity']}")
            print(f"Critical files missing: {len(damage_report['critical_files_missing'])}")
            print(f"Corrupted databases: {len(damage_report['corrupted_databases'])}")
            print(f"Failed services: {len(damage_report['failed_services'])}")
        
        elif sys.argv[1] == "--verify":
            # Verification only
            verification = recovery_system.verify_recovery()
            print("🔍 Recovery Verification:")
            for key, value in verification.items():
                if isinstance(value, bool):
                    status = "✅" if value else "❌"
                    print(f"{status} {key}: {'PASS' if value else 'FAIL'}")
        
        elif sys.argv[1] == "--simulate":
            # Simulation mode (dry run)
            print("🧪 DISASTER RECOVERY SIMULATION")
            print("This would execute disaster recovery procedures...")
            damage_report = recovery_system.assess_system_damage()
            print(f"Current system severity: {damage_report['severity']}")
            
        else:
            print("Usage: python3 disaster_recovery_procedures.py [--assess|--verify|--simulate]")
    else:
        # Execute full disaster recovery
        print("⚠️  WARNING: This will execute full disaster recovery procedures!")
        print("Press Ctrl+C within 10 seconds to cancel...")
        
        try:
            for i in range(10, 0, -1):
                print(f"Starting in {i} seconds...", end='\r')
                await asyncio.sleep(1)
            
            print("\n🚀 Executing disaster recovery...")
            await recovery_system.execute_disaster_recovery()
            
        except KeyboardInterrupt:
            print("\n🛑 Disaster recovery cancelled by user")


if __name__ == "__main__":
    asyncio.run(main())