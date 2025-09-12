#!/usr/bin/env python3
"""
S² Golden Paths Implementation
Production-ready workflow templates based on AWS/Atlassian/Pulumi best practices
"""

import json
import os
import subprocess
import time
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum

class WorkflowStatus(Enum):
    PENDING = "pending"
    RUNNING = "running" 
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLED = "cancelled"

@dataclass
class WorkflowStep:
    name: str
    command: str
    lane: str
    timeout: int = 300
    retry_count: int = 2
    required: bool = True

@dataclass
class GoldenPath:
    name: str
    description: str
    steps: List[WorkflowStep]
    estimated_duration: int
    success_criteria: List[str]

class TelemetryLogger:
    def __init__(self):
        self.telemetry_dir = Path.home() / ".aican/telemetry"
        self.telemetry_dir.mkdir(parents=True, exist_ok=True)
        self.workflow_log = self.telemetry_dir / "golden_paths.jsonl"
    
    def log_workflow_event(self, workflow_id: str, event_type: str, data: Dict[str, Any]):
        entry = {
            "timestamp": time.time(),
            "workflow_id": workflow_id,
            "event_type": event_type,
            **data
        }
        with open(self.workflow_log, "a") as f:
            f.write(json.dumps(entry) + "\n")

class S2GoldenPaths:
    def __init__(self):
        self.telemetry = TelemetryLogger()
        self.golden_paths = self._define_golden_paths()
        
    def _define_golden_paths(self) -> Dict[str, GoldenPath]:
        """Define production-ready golden path workflows"""
        
        # Golden Path 1: Idea to PR (80% AI Grind)
        idea_to_pr = GoldenPath(
            name="idea_to_pr",
            description="Complete workflow from idea to pull request",
            estimated_duration=3600,  # 1 hour
            success_criteria=[
                "Code generated and tested",
                "Pull request created",
                "CI/CD pipeline passes",
                "Code quality gates pass"
            ],
            steps=[
                WorkflowStep(
                    name="analyze_requirements",
                    command="./bin/devage analyze --idea='{idea}' --trace={trace_id}",
                    lane="devage",
                    timeout=300
                ),
                WorkflowStep(
                    name="generate_architecture",
                    command="./bin/devarch blueprint --requirements='{requirements}' --trace={trace_id}",
                    lane="devarch",
                    timeout=600
                ),
                WorkflowStep(
                    name="generate_code",
                    command="./bin/devage generate --blueprint='{blueprint}' --trace={trace_id}",
                    lane="devage",
                    timeout=900
                ),
                WorkflowStep(
                    name="run_tests",
                    command="./bin/devops test --trace={trace_id}",
                    lane="ops",
                    timeout=600
                ),
                WorkflowStep(
                    name="quality_check",
                    command="./bin/devarch quality --code-path='{code_path}' --trace={trace_id}",
                    lane="devarch",
                    timeout=300
                ),
                WorkflowStep(
                    name="create_pr",
                    command="./bin/devops create-pr --branch='{branch}' --trace={trace_id}",
                    lane="ops",
                    timeout=180
                )
            ]
        )
        
        # Golden Path 2: Hotfix Pipeline (10% Expertise)
        hotfix = GoldenPath(
            name="hotfix",
            description="Emergency production fix workflow",
            estimated_duration=1800,  # 30 minutes
            success_criteria=[
                "Issue identified and isolated",
                "Fix implemented and tested",
                "Deployed to production",
                "Monitoring confirms resolution"
            ],
            steps=[
                WorkflowStep(
                    name="incident_analysis",
                    command="./bin/devhub analyze-incident --issue='{issue}' --trace={trace_id}",
                    lane="devhub",
                    timeout=300
                ),
                WorkflowStep(
                    name="create_hotfix_branch",
                    command="./bin/devops hotfix-branch --issue='{issue}' --trace={trace_id}",
                    lane="ops",
                    timeout=60
                ),
                WorkflowStep(
                    name="implement_fix",
                    command="./bin/cursor fix --issue='{issue}' --trace={trace_id}",
                    lane="cursor",
                    timeout=900
                ),
                WorkflowStep(
                    name="emergency_test",
                    command="./bin/devops emergency-test --trace={trace_id}",
                    lane="ops",
                    timeout=300
                ),
                WorkflowStep(
                    name="deploy_hotfix",
                    command="./bin/devops deploy-hotfix --trace={trace_id}",
                    lane="ops",
                    timeout=180
                ),
                WorkflowStep(
                    name="verify_resolution",
                    command="./bin/devhub verify-fix --issue='{issue}' --trace={trace_id}",
                    lane="devhub",
                    timeout=300
                )
            ]
        )
        
        # Golden Path 3: Compliance Check (Governance)
        compliance = GoldenPath(
            name="compliance_check",
            description="Comprehensive compliance and security audit",
            estimated_duration=900,  # 15 minutes
            success_criteria=[
                "SOLID principles validated",
                "Security scan passes",
                "Policy compliance verified",
                "Documentation generated"
            ],
            steps=[
                WorkflowStep(
                    name="solid_validation",
                    command="./bin/devarch solid-check --path='{path}' --trace={trace_id}",
                    lane="devarch",
                    timeout=180
                ),
                WorkflowStep(
                    name="security_scan",
                    command="./bin/devops security-scan --trace={trace_id}",
                    lane="ops",
                    timeout=300
                ),
                WorkflowStep(
                    name="policy_check",
                    command="./bin/devarch policy-check --trace={trace_id}",
                    lane="devarch",
                    timeout=120
                ),
                WorkflowStep(
                    name="generate_report",
                    command="./bin/devhub compliance-report --trace={trace_id}",
                    lane="devhub",
                    timeout=180
                )
            ]
        )
        
        # Golden Path 4: Performance Optimization
        performance = GoldenPath(
            name="performance_optimization",
            description="AI-driven performance analysis and optimization",
            estimated_duration=2700,  # 45 minutes
            success_criteria=[
                "Performance bottlenecks identified",
                "Optimization strategies generated",
                "Improvements implemented",
                "Performance gains validated"
            ],
            steps=[
                WorkflowStep(
                    name="performance_baseline",
                    command="./bin/devhub benchmark --trace={trace_id}",
                    lane="devhub",
                    timeout=600
                ),
                WorkflowStep(
                    name="bottleneck_analysis",
                    command="./bin/devage analyze-performance --trace={trace_id}",
                    lane="devage",
                    timeout=300
                ),
                WorkflowStep(
                    name="generate_optimizations",
                    command="./bin/devage optimize --analysis='{analysis}' --trace={trace_id}",
                    lane="devage",
                    timeout=900
                ),
                WorkflowStep(
                    name="implement_optimizations",
                    command="./bin/cursor apply-optimizations --trace={trace_id}",
                    lane="cursor",
                    timeout=600
                ),
                WorkflowStep(
                    name="validate_improvements",
                    command="./bin/devhub benchmark --compare-baseline --trace={trace_id}",
                    lane="devhub",
                    timeout=300
                )
            ]
        )
        
        return {
            "idea_to_pr": idea_to_pr,
            "hotfix": hotfix,
            "compliance_check": compliance,
            "performance_optimization": performance
        }
    
    def execute_golden_path(self, path_name: str, **kwargs) -> Dict[str, Any]:
        """Execute a golden path workflow with telemetry and error handling"""
        
        if path_name not in self.golden_paths:
            raise ValueError(f"Unknown golden path: {path_name}")
        
        workflow_id = str(uuid.uuid4())[:8]
        golden_path = self.golden_paths[path_name]
        
        self.telemetry.log_workflow_event(workflow_id, "workflow_started", {
            "path_name": path_name,
            "description": golden_path.description,
            "estimated_duration": golden_path.estimated_duration,
            "parameters": kwargs
        })
        
        results = {
            "workflow_id": workflow_id,
            "path_name": path_name,
            "status": WorkflowStatus.RUNNING,
            "steps_completed": 0,
            "steps_total": len(golden_path.steps),
            "start_time": time.time(),
            "step_results": []
        }
        
        try:
            for i, step in enumerate(golden_path.steps):
                step_start = time.time()
                
                # Prepare command with parameters
                command = step.command.format(
                    trace_id=workflow_id,
                    **kwargs
                )
                
                self.telemetry.log_workflow_event(workflow_id, "step_started", {
                    "step_name": step.name,
                    "step_index": i,
                    "command": command,
                    "lane": step.lane
                })
                
                # Execute step with retry logic
                step_success = False
                last_error = None
                
                for attempt in range(step.retry_count + 1):
                    try:
                        # Use the relay system to dispatch to appropriate lane
                        dispatch_result = self._dispatch_to_lane(step.lane, command, workflow_id)
                        
                        step_duration = time.time() - step_start
                        
                        self.telemetry.log_workflow_event(workflow_id, "step_completed", {
                            "step_name": step.name,
                            "step_index": i,
                            "duration": step_duration,
                            "attempt": attempt + 1,
                            "success": True
                        })
                        
                        results["step_results"].append({
                            "step_name": step.name,
                            "status": "success",
                            "duration": step_duration,
                            "attempts": attempt + 1
                        })
                        
                        step_success = True
                        break
                        
                    except Exception as e:
                        last_error = str(e)
                        if attempt < step.retry_count:
                            time.sleep(2 ** attempt)  # Exponential backoff
                
                if not step_success:
                    if step.required:
                        results["status"] = WorkflowStatus.FAILED
                        results["error"] = f"Required step '{step.name}' failed: {last_error}"
                        
                        self.telemetry.log_workflow_event(workflow_id, "workflow_failed", {
                            "failed_step": step.name,
                            "error": last_error,
                            "steps_completed": i
                        })
                        
                        return results
                    else:
                        # Optional step failed, continue
                        results["step_results"].append({
                            "step_name": step.name,
                            "status": "skipped",
                            "error": last_error
                        })
                
                results["steps_completed"] = i + 1
            
            # All steps completed
            results["status"] = WorkflowStatus.SUCCESS
            results["end_time"] = time.time()
            results["total_duration"] = results["end_time"] - results["start_time"]
            
            self.telemetry.log_workflow_event(workflow_id, "workflow_completed", {
                "total_duration": results["total_duration"],
                "steps_completed": results["steps_completed"],
                "success_rate": len([r for r in results["step_results"] if r["status"] == "success"]) / len(results["step_results"]) * 100
            })
            
        except Exception as e:
            results["status"] = WorkflowStatus.FAILED
            results["error"] = str(e)
            
            self.telemetry.log_workflow_event(workflow_id, "workflow_error", {
                "error": str(e),
                "steps_completed": results["steps_completed"]
            })
        
        return results
    
    def _dispatch_to_lane(self, lane: str, command: str, trace_id: str) -> Dict[str, Any]:
        """Dispatch command to appropriate lane via relay system"""
        
        import requests
        
        # Get relay token from environment or config
        relay_token = os.getenv("AICAN_RELAY_TOKEN", "change-me-secure-token")
        
        payload = {
            "action": "custom",  # For direct command execution
            "arg": command,
            "lane": lane,
            "trace_id": trace_id
        }
        
        headers = {
            "x-relay-token": relay_token,
            "Content-Type": "application/json"
        }
        
        try:
            response = requests.post(
                "http://127.0.0.1:5100/dispatch",
                json=payload,
                headers=headers,
                timeout=300
            )
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            # Fallback to direct execution if relay is unavailable
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=300
            )
            
            if result.returncode != 0:
                raise Exception(f"Command failed: {result.stderr}")
            
            return {"output": result.stdout, "method": "direct"}
    
    def get_workflow_status(self, workflow_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a running or completed workflow"""
        
        # Read from telemetry log
        if not self.telemetry.workflow_log.exists():
            return None
        
        workflow_events = []
        with open(self.telemetry.workflow_log) as f:
            for line in f:
                entry = json.loads(line)
                if entry["workflow_id"] == workflow_id:
                    workflow_events.append(entry)
        
        if not workflow_events:
            return None
        
        # Build status from events
        latest_event = workflow_events[-1]
        return {
            "workflow_id": workflow_id,
            "current_status": latest_event["event_type"],
            "events": workflow_events
        }
    
    def list_available_paths(self) -> Dict[str, Dict[str, Any]]:
        """List all available golden paths with metadata"""
        
        return {
            name: {
                "description": path.description,
                "estimated_duration": path.estimated_duration,
                "steps_count": len(path.steps),
                "success_criteria": path.success_criteria
            }
            for name, path in self.golden_paths.items()
        }

def main():
    """CLI interface for golden paths"""
    import argparse
    
    parser = argparse.ArgumentParser(description="S² Golden Paths Executor")
    parser.add_argument("action", choices=["list", "execute", "status"])
    parser.add_argument("--path", help="Golden path name")
    parser.add_argument("--workflow-id", help="Workflow ID for status check")
    parser.add_argument("--idea", help="Idea description for idea_to_pr path")
    parser.add_argument("--issue", help="Issue description for hotfix path")
    parser.add_argument("--path-arg", help="Path argument for compliance_check")
    
    args = parser.parse_args()
    
    s2_paths = S2GoldenPaths()
    
    if args.action == "list":
        paths = s2_paths.list_available_paths()
        print(json.dumps(paths, indent=2))
    
    elif args.action == "execute":
        if not args.path:
            print("Error: --path required for execute action")
            return 1
        
        kwargs = {}
        if args.idea:
            kwargs["idea"] = args.idea
        if args.issue:
            kwargs["issue"] = args.issue
        if args.path_arg:
            kwargs["path"] = args.path_arg
        
        result = s2_paths.execute_golden_path(args.path, **kwargs)
        print(json.dumps(result, indent=2, default=str))
    
    elif args.action == "status":
        if not args.workflow_id:
            print("Error: --workflow-id required for status action")
            return 1
        
        status = s2_paths.get_workflow_status(args.workflow_id)
        if status:
            print(json.dumps(status, indent=2, default=str))
        else:
            print(f"No workflow found with ID: {args.workflow_id}")
            return 1
    
    return 0

if __name__ == "__main__":
    exit(main())