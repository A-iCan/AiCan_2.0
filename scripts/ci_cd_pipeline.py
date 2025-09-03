#!/usr/bin/env python3
"""
AiCan 2.0 CI/CD Pipeline
Automated deployment, testing, and continuous integration
"""

import asyncio
import json
import subprocess
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Any, Optional
import logging


class CICDPipeline:
    def __init__(self):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.pipeline_config = self.load_pipeline_config()
        self.setup_logging()

    def setup_logging(self):
        """Setup logging for CI/CD pipeline"""
        log_dir = self.base_path / "logs" / "cicd"
        log_dir.mkdir(parents=True, exist_ok=True)

        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s - CICD - %(levelname)s - %(message)s",
            handlers=[
                logging.FileHandler(log_dir / "pipeline.log"),
                logging.StreamHandler(),
            ],
        )
        self.logger = logging.getLogger("CICDPipeline")

    def load_pipeline_config(self) -> Dict[str, Any]:
        """Load CI/CD pipeline configuration"""
        return {
            "stages": [
                {
                    "name": "validate",
                    "description": "Run 88-test validation suite",
                    "command": "python3 test_deployment_agent_88.py",
                    "timeout": 300,
                    "required": True,
                },
                {
                    "name": "integration_test",
                    "description": "Run integration tests",
                    "command": "python3 test_agent_integration.py",
                    "timeout": 180,
                    "required": True,
                },
                {
                    "name": "backup",
                    "description": "Create system backup",
                    "command": "./scripts/automated_backup.sh",
                    "timeout": 600,
                    "required": False,
                },
                {
                    "name": "health_check",
                    "description": "Verify all services healthy",
                    "command": "./persistent_health_check.sh",
                    "timeout": 60,
                    "required": True,
                },
                {
                    "name": "performance_check",
                    "description": "Check system performance",
                    "command": "python3 -c \"import psutil; print(f'CPU: {psutil.cpu_percent()}%, Memory: {psutil.virtual_memory().percent}%')\"",
                    "timeout": 30,
                    "required": False,
                },
                {
                    "name": "deploy",
                    "description": "Deploy updated services",
                    "command": "./persistent_production_start.sh",
                    "timeout": 300,
                    "required": True,
                },
            ],
            "triggers": {
                "schedule": "0 2 * * *",  # Daily at 2 AM
                "on_change": True,
                "manual": True,
            },
            "notifications": {
                "on_success": True,
                "on_failure": True,
                "channels": ["log", "json_report"],
            },
            "rollback": {
                "enabled": True,
                "max_attempts": 3,
                "strategy": "previous_backup",
            },
        }

    async def run_command(
        self, command: str, timeout: int = 300, cwd: Optional[Path] = None
    ) -> Dict[str, Any]:
        """Run a command with timeout and capture output"""
        if cwd is None:
            cwd = self.base_path

        self.logger.info(f"Executing: {command}")

        try:
            # Create subprocess
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=cwd,
            )

            # Wait for completion with timeout
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(), timeout=timeout
                )

                return {
                    "success": process.returncode == 0,
                    "return_code": process.returncode,
                    "stdout": stdout.decode("utf-8", errors="ignore"),
                    "stderr": stderr.decode("utf-8", errors="ignore"),
                    "duration": time.time(),  # Will be calculated by caller
                }

            except asyncio.TimeoutError:
                process.kill()
                await process.wait()
                return {
                    "success": False,
                    "return_code": -1,
                    "stdout": "",
                    "stderr": f"Command timed out after {timeout} seconds",
                    "duration": timeout,
                }

        except Exception as e:
            return {
                "success": False,
                "return_code": -1,
                "stdout": "",
                "stderr": str(e),
                "duration": 0,
            }

    async def run_stage(self, stage: Dict[str, Any]) -> Dict[str, Any]:
        """Run a single pipeline stage"""
        stage_name = stage["name"]
        self.logger.info(f"🏗️  Running stage: {stage_name}")

        start_time = time.time()

        result = await self.run_command(
            stage["command"], timeout=stage.get("timeout", 300)
        )

        end_time = time.time()
        duration = end_time - start_time

        stage_result = {
            "stage": stage_name,
            "description": stage["description"],
            "success": result["success"],
            "required": stage["required"],
            "duration": duration,
            "start_time": datetime.fromtimestamp(start_time).isoformat(),
            "end_time": datetime.fromtimestamp(end_time).isoformat(),
            "command": stage["command"],
            "return_code": result["return_code"],
            "stdout": result["stdout"],
            "stderr": result["stderr"],
        }

        if result["success"]:
            self.logger.info(
                f"✅ Stage {stage_name} completed successfully in {duration:.1f}s"
            )
        else:
            self.logger.error(f"❌ Stage {stage_name} failed after {duration:.1f}s")
            if result["stderr"]:
                self.logger.error(f"Error output: {result['stderr'][:500]}")

        return stage_result

    async def run_pipeline(self, skip_optional: bool = False) -> Dict[str, Any]:
        """Run the complete CI/CD pipeline"""
        pipeline_id = f"pipeline_{int(time.time())}"
        start_time = time.time()

        self.logger.info(f"🚀 Starting CI/CD Pipeline: {pipeline_id}")

        pipeline_result = {
            "pipeline_id": pipeline_id,
            "start_time": datetime.fromtimestamp(start_time).isoformat(),
            "stages": [],
            "success": True,
            "failed_stage": None,
            "total_duration": 0,
            "required_stages_passed": 0,
            "optional_stages_passed": 0,
            "total_stages": len(self.pipeline_config["stages"]),
        }

        # Run each stage
        for stage in self.pipeline_config["stages"]:
            # Skip optional stages if requested
            if skip_optional and not stage["required"]:
                self.logger.info(f"⏭️  Skipping optional stage: {stage['name']}")
                continue

            stage_result = await self.run_stage(stage)
            pipeline_result["stages"].append(stage_result)

            # Track success/failure
            if stage_result["success"]:
                if stage["required"]:
                    pipeline_result["required_stages_passed"] += 1
                else:
                    pipeline_result["optional_stages_passed"] += 1
            else:
                # Handle stage failure
                if stage["required"]:
                    self.logger.error(
                        f"💥 Required stage {stage['name']} failed - stopping pipeline"
                    )
                    pipeline_result["success"] = False
                    pipeline_result["failed_stage"] = stage["name"]
                    break
                else:
                    self.logger.warning(
                        f"⚠️  Optional stage {stage['name']} failed - continuing"
                    )

        # Calculate final results
        end_time = time.time()
        pipeline_result["end_time"] = datetime.fromtimestamp(end_time).isoformat()
        pipeline_result["total_duration"] = end_time - start_time

        # Log final result
        if pipeline_result["success"]:
            self.logger.info(
                f"🎉 Pipeline {pipeline_id} completed successfully in {pipeline_result['total_duration']:.1f}s"
            )
        else:
            self.logger.error(
                f"💥 Pipeline {pipeline_id} failed at stage '{pipeline_result['failed_stage']}' after {pipeline_result['total_duration']:.1f}s"
            )

        # Save pipeline report
        await self.save_pipeline_report(pipeline_result)

        # Send notifications
        await self.send_notifications(pipeline_result)

        return pipeline_result

    async def save_pipeline_report(self, result: Dict[str, Any]):
        """Save pipeline execution report"""
        reports_dir = self.base_path / "logs" / "cicd" / "reports"
        reports_dir.mkdir(parents=True, exist_ok=True)

        report_file = reports_dir / f"pipeline_report_{result['pipeline_id']}.json"

        with open(report_file, "w") as f:
            json.dump(result, f, indent=2)

        self.logger.info(f"📄 Pipeline report saved: {report_file}")

    async def send_notifications(self, result: Dict[str, Any]):
        """Send pipeline notifications"""
        try:
            # Create notification summary
            summary = {
                "pipeline_id": result["pipeline_id"],
                "success": result["success"],
                "duration": f"{result['total_duration']:.1f}s",
                "stages_completed": len(result["stages"]),
                "required_passed": result["required_stages_passed"],
                "optional_passed": result["optional_stages_passed"],
                "failed_stage": result.get("failed_stage"),
                "timestamp": result["end_time"],
            }

            # Save notification
            notification_file = (
                self.base_path
                / "logs"
                / "cicd"
                / f"notification_{result['pipeline_id']}.json"
            )
            with open(notification_file, "w") as f:
                json.dump(summary, f, indent=2)

            self.logger.info(f"📬 Notification saved: {notification_file}")

        except Exception as e:
            self.logger.error(f"Failed to send notifications: {e}")

    async def rollback_deployment(self, pipeline_id: str) -> Dict[str, Any]:
        """Rollback a failed deployment"""
        self.logger.info(f"🔄 Initiating rollback for pipeline {pipeline_id}")

        rollback_result = {
            "pipeline_id": pipeline_id,
            "rollback_initiated": datetime.now(timezone.utc).isoformat(),
            "success": False,
            "actions_taken": [],
        }

        try:
            # Stop current services
            stop_result = await self.run_command(
                "./persistent_production_stop.sh", timeout=120
            )
            rollback_result["actions_taken"].append(
                {
                    "action": "stop_services",
                    "success": stop_result["success"],
                    "details": (
                        stop_result["stderr"]
                        if not stop_result["success"]
                        else "Services stopped"
                    ),
                }
            )

            # Restore from backup (if available)
            backup_files = list(
                (self.base_path / "backups").glob("aican_backup_*.tar.gz")
            )
            if backup_files:
                latest_backup = sorted(backup_files, key=os.path.getmtime)[-1]

                restore_result = await self.run_command(
                    f"cd backups && tar -xzf {latest_backup.name}", timeout=300
                )
                rollback_result["actions_taken"].append(
                    {
                        "action": "restore_backup",
                        "success": restore_result["success"],
                        "backup_file": str(latest_backup),
                        "details": (
                            restore_result["stderr"]
                            if not restore_result["success"]
                            else "Backup restored"
                        ),
                    }
                )

            # Restart services
            start_result = await self.run_command(
                "./persistent_production_start.sh", timeout=180
            )
            rollback_result["actions_taken"].append(
                {
                    "action": "restart_services",
                    "success": start_result["success"],
                    "details": (
                        start_result["stderr"]
                        if not start_result["success"]
                        else "Services restarted"
                    ),
                }
            )

            # Check if rollback was successful
            rollback_result["success"] = all(
                action["success"] for action in rollback_result["actions_taken"]
            )

            if rollback_result["success"]:
                self.logger.info(
                    f"✅ Rollback completed successfully for pipeline {pipeline_id}"
                )
            else:
                self.logger.error(f"❌ Rollback failed for pipeline {pipeline_id}")

        except Exception as e:
            self.logger.error(f"Rollback error: {e}")
            rollback_result["error"] = str(e)

        return rollback_result

    def get_pipeline_status(self) -> Dict[str, Any]:
        """Get current pipeline status and recent history"""
        reports_dir = self.base_path / "logs" / "cicd" / "reports"

        if not reports_dir.exists():
            return {"status": "no_history", "recent_runs": []}

        # Get recent pipeline reports
        report_files = sorted(
            reports_dir.glob("pipeline_report_*.json"),
            key=os.path.getmtime,
            reverse=True,
        )
        recent_runs = []

        for report_file in report_files[:5]:  # Last 5 runs
            try:
                with open(report_file) as f:
                    report = json.load(f)
                    recent_runs.append(
                        {
                            "pipeline_id": report["pipeline_id"],
                            "success": report["success"],
                            "duration": report["total_duration"],
                            "end_time": report["end_time"],
                            "failed_stage": report.get("failed_stage"),
                        }
                    )
            except Exception as e:
                self.logger.warning(f"Could not read report {report_file}: {e}")

        # Calculate success rate
        if recent_runs:
            success_rate = (
                sum(1 for run in recent_runs if run["success"]) / len(recent_runs) * 100
            )
            avg_duration = sum(run["duration"] for run in recent_runs) / len(
                recent_runs
            )
        else:
            success_rate = 0
            avg_duration = 0

        return {
            "status": "active",
            "recent_runs": recent_runs,
            "stats": {
                "total_runs": len(recent_runs),
                "success_rate": round(success_rate, 1),
                "average_duration": round(avg_duration, 1),
            },
            "config": self.pipeline_config,
        }


async def main():
    """Main entry point for manual pipeline execution"""
    pipeline = CICDPipeline()

    print("🏗️  AiCan 2.0 CI/CD Pipeline")
    print("=" * 40)

    try:
        # Run the pipeline
        result = await pipeline.run_pipeline()

        # Print summary
        print("\n📊 Pipeline Summary:")
        print(f"   Pipeline ID: {result['pipeline_id']}")
        print(f"   Success: {'✅' if result['success'] else '❌'}")
        print(f"   Duration: {result['total_duration']:.1f}s")
        print(f"   Stages: {len(result['stages'])}")
        print(f"   Required Passed: {result['required_stages_passed']}")
        print(f"   Optional Passed: {result['optional_stages_passed']}")

        if not result["success"]:
            print(f"   Failed Stage: {result['failed_stage']}")

            # Ask about rollback
            response = input("\n🔄 Would you like to initiate rollback? (y/N): ")
            if response.lower() in ["y", "yes"]:
                rollback_result = await pipeline.rollback_deployment(
                    result["pipeline_id"]
                )
                if rollback_result["success"]:
                    print("✅ Rollback completed successfully")
                else:
                    print("❌ Rollback failed")

        return 0 if result["success"] else 1

    except KeyboardInterrupt:
        print("\n🛑 Pipeline interrupted by user")
        return 2
    except Exception as e:
        print(f"\n💥 Pipeline error: {e}")
        return 3


if __name__ == "__main__":
    import sys

    sys.exit(asyncio.run(main()))
