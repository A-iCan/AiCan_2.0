"""
Development Workflows for AiCan System

This module contains workflows for complete software development lifecycle including
code generation, testing, deployment, and maintenance.
"""

from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import asyncio
import json
from pathlib import Path
from enum import Enum

from aican.orchestrator.core import BaseOrchestrator
from aican.state.models import AiCanAgentState, Task, TaskStatus, TaskPriority
from aican.agents.registry import create_agent


class DevelopmentPhase(Enum):
    """Development workflow phases"""
    PLANNING = "planning"
    DESIGN = "design"
    IMPLEMENTATION = "implementation"
    TESTING = "testing"
    DEPLOYMENT = "deployment"
    MONITORING = "monitoring"


class DevelopmentWorkflow:
    """Orchestrates complete software development workflows"""
    
    def __init__(self, orchestrator: BaseOrchestrator):
        self.orchestrator = orchestrator
        self.workflow_id = f"dev_workflow_{datetime.now().timestamp()}"
        self.state = None
        self.phases_completed = []
    
    async def execute_full_development(self, 
                                     project_spec: Dict[str, Any]) -> Dict[str, Any]:
        """Execute complete development workflow from spec to deployment"""
        
        print(f"\n🚀 Starting Development Workflow: {self.workflow_id}")
        
        # Initialize state
        self.state = await self._initialize_state(project_spec)
        
        # Define development phases
        phases = [
            {
                "phase": DevelopmentPhase.PLANNING,
                "agents": ["research"],
                "description": "Research and planning phase"
            },
            {
                "phase": DevelopmentPhase.DESIGN,
                "agents": ["code"],  # Code agent can also design
                "description": "Architecture and design phase"
            },
            {
                "phase": DevelopmentPhase.IMPLEMENTATION,
                "agents": ["code_generation", "code_analysis"],
                "description": "Code implementation phase"
            },
            {
                "phase": DevelopmentPhase.TESTING,
                "agents": ["test_generation", "testing"],
                "description": "Testing and quality assurance"
            },
            {
                "phase": DevelopmentPhase.DEPLOYMENT,
                "agents": ["deployment", "documentation"],
                "description": "Deployment and documentation"
            },
            {
                "phase": DevelopmentPhase.MONITORING,
                "agents": ["monitoring"],
                "description": "Post-deployment monitoring"
            }
        ]
        
        results = {}
        
        # Execute each phase
        for phase_config in phases:
            phase = phase_config["phase"]
            print(f"\n📋 Phase: {phase.value}")
            
            phase_result = await self._execute_phase(phase_config)
            results[phase.value] = phase_result
            
            if not phase_result["success"]:
                print(f"❌ Phase {phase.value} failed")
                return {
                    "success": False,
                    "workflow_id": self.workflow_id,
                    "failed_phase": phase.value,
                    "error": phase_result.get("error"),
                    "completed_phases": self.phases_completed
                }
            
            self.phases_completed.append(phase.value)
            print(f"✅ Phase {phase.value} completed")
        
        # Generate final deliverables
        deliverables = await self._generate_deliverables(results)
        
        return {
            "success": True,
            "workflow_id": self.workflow_id,
            "phases_completed": self.phases_completed,
            "deliverables": deliverables,
            "results": results,
            "summary": self._generate_summary(results)
        }
    
    async def execute_rapid_prototype(self, 
                                    idea: str) -> Dict[str, Any]:
        """Execute rapid prototyping workflow"""
        
        print(f"\n⚡ Rapid Prototyping: {idea}")
        
        self.state = await self._initialize_state({
            "type": "rapid_prototype",
            "idea": idea,
            "requirements": {
                "speed": "fast",
                "quality": "mvp",
                "testing": "basic"
            }
        })
        
        # Simplified workflow for rapid prototyping
        phases = [
            {
                "phase": "concept",
                "agents": ["research"],
                "timeout": 60
            },
            {
                "phase": "prototype",
                "agents": ["code_generation"],
                "timeout": 300
            },
            {
                "phase": "validation",
                "agents": ["code_analysis", "test_generation"],
                "timeout": 120
            }
        ]
        
        results = {}
        for phase_config in phases:
            result = await self._execute_phase(phase_config)
            results[phase_config["phase"]] = result
            
            if not result["success"]:
                return {
                    "success": False,
                    "error": result.get("error"),
                    "phase": phase_config["phase"]
                }
        
        # Generate prototype package
        prototype = await self._package_prototype(results)
        
        return {
            "success": True,
            "prototype": prototype,
            "time_taken": sum(r.get("execution_time", 0) for r in results.values()),
            "next_steps": [
                "Test the prototype",
                "Gather feedback",
                "Plan full implementation"
            ]
        }
    
    async def execute_code_review(self, 
                                code_path: str) -> Dict[str, Any]:
        """Execute comprehensive code review workflow"""
        
        print(f"\n🔍 Code Review: {code_path}")
        
        self.state = await self._initialize_state({
            "type": "code_review",
            "code_path": code_path,
            "review_aspects": [
                "security",
                "performance",
                "maintainability",
                "best_practices"
            ]
        })
        
        # Code review workflow
        review_tasks = [
            {
                "name": "static_analysis",
                "agent": "code_analysis",
                "focus": ["syntax", "complexity", "patterns"]
            },
            {
                "name": "security_scan",
                "agent": "code_analysis",
                "focus": ["vulnerabilities", "secrets", "injection"]
            },
            {
                "name": "test_coverage",
                "agent": "test_generation",
                "focus": ["coverage", "edge_cases", "mocks"]
            },
            {
                "name": "documentation_check",
                "agent": "documentation",
                "focus": ["completeness", "clarity", "examples"]
            }
        ]
        
        review_results = {}
        for task in review_tasks:
            result = await self._execute_review_task(task)
            review_results[task["name"]] = result
        
        # Generate comprehensive review report
        report = self._generate_review_report(review_results)
        
        return {
            "success": True,
            "report": report,
            "overall_score": report["overall_score"],
            "critical_issues": report["critical_issues"],
            "recommendations": report["recommendations"]
        }
    
    async def execute_bug_fix(self, 
                            bug_description: str,
                            affected_files: List[str]) -> Dict[str, Any]:
        """Execute bug fixing workflow"""
        
        print(f"\n🐛 Bug Fix Workflow: {bug_description}")
        
        self.state = await self._initialize_state({
            "type": "bug_fix",
            "bug_description": bug_description,
            "affected_files": affected_files
        })
        
        # Bug fix workflow
        fix_steps = [
            {
                "step": "analyze",
                "agents": ["code_analysis"],
                "task": "Analyze bug and identify root cause"
            },
            {
                "step": "fix",
                "agents": ["code_generation"],
                "task": "Generate bug fix"
            },
            {
                "step": "test",
                "agents": ["test_generation", "testing"],
                "task": "Create and run tests for the fix"
            },
            {
                "step": "verify",
                "agents": ["code_analysis"],
                "task": "Verify fix doesn't introduce new issues"
            }
        ]
        
        fix_results = {}
        for step in fix_steps:
            result = await self._execute_fix_step(step)
            fix_results[step["step"]] = result
            
            if not result["success"]:
                return {
                    "success": False,
                    "step_failed": step["step"],
                    "error": result.get("error")
                }
        
        # Generate fix package
        fix_package = self._package_bug_fix(fix_results)
        
        return {
            "success": True,
            "fix_package": fix_package,
            "tests_passed": fix_results["test"]["tests_passed"],
            "confidence": self._calculate_fix_confidence(fix_results)
        }
    
    async def execute_refactoring(self, 
                                target_files: List[str],
                                refactoring_goals: List[str]) -> Dict[str, Any]:
        """Execute code refactoring workflow"""
        
        print(f"\n♻️ Refactoring Workflow")
        
        self.state = await self._initialize_state({
            "type": "refactoring",
            "target_files": target_files,
            "goals": refactoring_goals
        })
        
        # Refactoring workflow
        refactor_phases = [
            {
                "phase": "analysis",
                "agents": ["code_analysis"],
                "task": "Analyze current code structure"
            },
            {
                "phase": "planning",
                "agents": ["code"],
                "task": "Plan refactoring approach"
            },
            {
                "phase": "implementation",
                "agents": ["code_generation"],
                "task": "Implement refactoring"
            },
            {
                "phase": "testing",
                "agents": ["test_generation", "testing"],
                "task": "Ensure functionality preserved"
            },
            {
                "phase": "optimization",
                "agents": ["code_analysis"],
                "task": "Verify improvements achieved"
            }
        ]
        
        refactor_results = {}
        for phase in refactor_phases:
            result = await self._execute_refactor_phase(phase)
            refactor_results[phase["phase"]] = result
        
        # Generate refactoring report
        report = self._generate_refactoring_report(refactor_results)
        
        return {
            "success": True,
            "report": report,
            "improvements": report["improvements"],
            "files_modified": len(target_files),
            "tests_status": report["tests_status"]
        }
    
    async def execute_api_development(self, 
                                    api_spec: Dict[str, Any]) -> Dict[str, Any]:
        """Execute API development workflow"""
        
        print(f"\n🌐 API Development Workflow")
        
        self.state = await self._initialize_state({
            "type": "api_development",
            "specification": api_spec
        })
        
        # API development workflow
        api_phases = [
            {
                "phase": "design",
                "agents": ["code"],
                "task": "Design API architecture"
            },
            {
                "phase": "implementation",
                "agents": ["code_generation"],
                "task": "Implement API endpoints"
            },
            {
                "phase": "validation",
                "agents": ["code_analysis"],
                "task": "Validate API design"
            },
            {
                "phase": "testing",
                "agents": ["test_generation"],
                "task": "Generate API tests"
            },
            {
                "phase": "documentation",
                "agents": ["documentation"],
                "task": "Generate API documentation"
            },
            {
                "phase": "deployment",
                "agents": ["deployment"],
                "task": "Prepare deployment configuration"
            }
        ]
        
        api_results = {}
        for phase in api_phases:
            result = await self._execute_api_phase(phase)
            api_results[phase["phase"]] = result
        
        # Generate API package
        api_package = await self._package_api(api_results)
        
        return {
            "success": True,
            "api_package": api_package,
            "endpoints": api_package["endpoints"],
            "documentation_url": api_package["docs_url"],
            "deployment_ready": True
        }
    
    # Helper methods
    
    async def _initialize_state(self, project_spec: Dict[str, Any]) -> AiCanAgentState:
        """Initialize workflow state"""
        return AiCanAgentState(
            task_id=self.workflow_id,
            current_step="initialization",
            accumulated_data={
                "project_spec": project_spec,
                "start_time": datetime.now().isoformat()
            },
            decisions_made=[],
            next_steps=[],
            artifacts={},
            confidence_scores={},
            error_log=[],
            metadata={
                "workflow_type": project_spec.get("type", "full_development"),
                "version": "1.0"
            },
            tasks=[],
            agent_memories={},
            shared_context={
                "workflow_id": self.workflow_id,
                "project_spec": project_spec
            }
        )
    
    async def _execute_phase(self, phase_config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a development phase"""
        phase_name = phase_config.get("phase", phase_config.get("name", "unknown"))
        agents = phase_config["agents"]
        
        phase_results = {
            "phase": phase_name,
            "start_time": datetime.now().isoformat(),
            "agents_used": agents,
            "artifacts": []
        }
        
        try:
            for agent_type in agents:
                # Create task for agent
                task = Task(
                    id=f"{agent_type}_{datetime.now().timestamp()}",
                    description=phase_config.get("description", f"Execute {phase_name}"),
                    priority=TaskPriority.HIGH,
                    status=TaskStatus.PENDING,
                    assigned_to=agent_type,
                    created_at=datetime.now(),
                    metadata={"phase": phase_name}
                )
                
                self.state["tasks"].append(task)
                
                # Execute agent
                try:
                    agent = create_agent(agent_type)
                    result = await agent.run(self.state)
                    
                    if result["success"]:
                        # Store artifact
                        artifact = result.get("artifact")
                        if artifact:
                            self.state["artifacts"][artifact["id"]] = artifact
                            phase_results["artifacts"].append(artifact["id"])
                        
                        # Update task status
                        task["status"] = TaskStatus.COMPLETED
                        task["completed_at"] = datetime.now()
                    else:
                        raise Exception(result.get("error", "Agent execution failed"))
                        
                except Exception as e:
                    # Handle missing agents gracefully
                    if "Unknown agent type" in str(e) and agent_type in ["code_generation", "code_analysis", "test_generation", "documentation"]:
                        # Use fallback agents
                        print(f"Using fallback for {agent_type}")
                        fallback_result = await self._execute_fallback_agent(agent_type, task)
                        if fallback_result["success"]:
                            phase_results["artifacts"].append(fallback_result["artifact_id"])
                        else:
                            raise e
                    else:
                        raise e
            
            phase_results["success"] = True
            phase_results["end_time"] = datetime.now().isoformat()
            
        except Exception as e:
            phase_results["success"] = False
            phase_results["error"] = str(e)
            phase_results["end_time"] = datetime.now().isoformat()
        
        return phase_results
    
    async def _execute_fallback_agent(self, agent_type: str, task: Task) -> Dict[str, Any]:
        """Execute fallback logic for development agents"""
        # Import development agents
        from aican.agents.development_agents import (
            CodeGenerationAgent, CodeAnalysisAgent, 
            TestGenerationAgent, DocumentationAgent
        )
        
        agent_map = {
            "code_generation": CodeGenerationAgent,
            "code_analysis": CodeAnalysisAgent,
            "test_generation": TestGenerationAgent,
            "documentation": DocumentationAgent
        }
        
        if agent_type in agent_map:
            agent_class = agent_map[agent_type]
            agent = agent_class(agent_type)
            result = await agent.run(self.state)
            
            if result["success"] and result.get("artifact"):
                artifact = result["artifact"]
                self.state["artifacts"][artifact["id"]] = artifact
                return {"success": True, "artifact_id": artifact["id"]}
        
        return {"success": False, "error": f"No fallback for {agent_type}"}
    
    async def _execute_review_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute code review task"""
        agent_type = task["agent"]
        
        # Add focus areas to state
        self.state["review_focus"] = task["focus"]
        
        # Execute agent
        try:
            agent = create_agent(agent_type)
            result = await agent.run(self.state)
            return result
        except:
            # Use fallback
            return await self._execute_fallback_agent(agent_type, task)
    
    async def _execute_fix_step(self, step: Dict[str, Any]) -> Dict[str, Any]:
        """Execute bug fix step"""
        results = {"step": step["step"], "success": False}
        
        for agent_type in step["agents"]:
            try:
                agent = create_agent(agent_type)
                result = await agent.run(self.state)
                
                if result["success"]:
                    results["success"] = True
                    results["output"] = result
                    break
            except:
                # Try fallback
                fallback = await self._execute_fallback_agent(agent_type, step)
                if fallback["success"]:
                    results["success"] = True
                    results["output"] = fallback
                    break
        
        return results
    
    async def _execute_refactor_phase(self, phase: Dict[str, Any]) -> Dict[str, Any]:
        """Execute refactoring phase"""
        return await self._execute_phase(phase)
    
    async def _execute_api_phase(self, phase: Dict[str, Any]) -> Dict[str, Any]:
        """Execute API development phase"""
        return await self._execute_phase(phase)
    
    async def _generate_deliverables(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate final deliverables package"""
        deliverables = {
            "source_code": [],
            "tests": [],
            "documentation": [],
            "configuration": [],
            "deployment": []
        }
        
        # Organize artifacts by type
        for artifact_id, artifact in self.state["artifacts"].items():
            artifact_type = artifact.get("type", "")
            
            if artifact_type == "CODE":
                if "test" in artifact_id.lower():
                    deliverables["tests"].append(artifact)
                else:
                    deliverables["source_code"].append(artifact)
            elif artifact_type == "DOCUMENTATION":
                deliverables["documentation"].append(artifact)
            elif artifact_type == "CONFIGURATION":
                deliverables["configuration"].append(artifact)
            elif artifact_type == "DEPLOYMENT":
                deliverables["deployment"].append(artifact)
        
        # Add summary
        deliverables["summary"] = {
            "total_files": sum(len(v) for v in deliverables.values()),
            "languages": self._detect_languages(deliverables["source_code"]),
            "test_coverage": self._estimate_coverage(deliverables),
            "documentation_completeness": len(deliverables["documentation"]) > 0
        }
        
        return deliverables
    
    async def _package_prototype(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Package rapid prototype"""
        prototype = {
            "concept": results.get("concept", {}).get("output", ""),
            "code": [],
            "validation": results.get("validation", {}),
            "ready_to_test": True
        }
        
        # Extract code from results
        for phase_result in results.values():
            if phase_result.get("artifacts"):
                for artifact_id in phase_result["artifacts"]:
                    artifact = self.state["artifacts"].get(artifact_id)
                    if artifact and artifact.get("type") == "CODE":
                        prototype["code"].append(artifact)
        
        return prototype
    
    def _generate_review_report(self, review_results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive code review report"""
        report = {
            "timestamp": datetime.now().isoformat(),
            "overall_score": 0,
            "critical_issues": [],
            "warnings": [],
            "suggestions": [],
            "recommendations": []
        }
        
        # Aggregate results
        total_score = 0
        score_count = 0
        
        for task_name, result in review_results.items():
            if result.get("success"):
                output = result.get("output", {})
                
                # Extract scores
                if "confidence" in output:
                    total_score += output["confidence"]
                    score_count += 1
                
                # Extract issues
                if "artifact" in output:
                    artifact = output["artifact"]
                    content = artifact.get("content", {})
                    
                    if "issues" in content:
                        for issue in content["issues"]:
                            if issue.get("severity") == "critical":
                                report["critical_issues"].append(issue)
                            elif issue.get("severity") == "warning":
                                report["warnings"].append(issue)
                    
                    if "suggestions" in content:
                        report["suggestions"].extend(content["suggestions"])
        
        # Calculate overall score
        if score_count > 0:
            report["overall_score"] = total_score / score_count
        
        # Generate recommendations
        if report["critical_issues"]:
            report["recommendations"].append("Address critical issues before deployment")
        
        if report["overall_score"] < 0.7:
            report["recommendations"].append("Consider major refactoring")
        elif report["overall_score"] < 0.85:
            report["recommendations"].append("Minor improvements recommended")
        else:
            report["recommendations"].append("Code quality is good")
        
        return report
    
    def _package_bug_fix(self, fix_results: Dict[str, Any]) -> Dict[str, Any]:
        """Package bug fix results"""
        package = {
            "analysis": fix_results.get("analyze", {}),
            "fix": fix_results.get("fix", {}),
            "tests": fix_results.get("test", {}),
            "verification": fix_results.get("verify", {}),
            "ready_to_deploy": False
        }
        
        # Check if all steps succeeded
        if all(result.get("success") for result in fix_results.values()):
            package["ready_to_deploy"] = True
        
        return package
    
    def _calculate_fix_confidence(self, fix_results: Dict[str, Any]) -> float:
        """Calculate confidence in bug fix"""
        confidence_scores = []
        
        for result in fix_results.values():
            if result.get("success") and "output" in result:
                output = result["output"]
                if "confidence" in output:
                    confidence_scores.append(output["confidence"])
        
        if confidence_scores:
            return sum(confidence_scores) / len(confidence_scores)
        return 0.0
    
    def _generate_refactoring_report(self, refactor_results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate refactoring report"""
        report = {
            "improvements": [],
            "metrics_before": {},
            "metrics_after": {},
            "tests_status": "unknown"
        }
        
        # Extract improvements
        if "analysis" in refactor_results:
            analysis = refactor_results["analysis"]
            if analysis.get("success"):
                report["metrics_before"] = analysis.get("output", {}).get("metrics", {})
        
        if "optimization" in refactor_results:
            optimization = refactor_results["optimization"]
            if optimization.get("success"):
                report["metrics_after"] = optimization.get("output", {}).get("metrics", {})
        
        # Calculate improvements
        if report["metrics_before"] and report["metrics_after"]:
            for metric, before_value in report["metrics_before"].items():
                after_value = report["metrics_after"].get(metric)
                if after_value and isinstance(before_value, (int, float)):
                    improvement = ((after_value - before_value) / before_value) * 100
                    report["improvements"].append({
                        "metric": metric,
                        "improvement_percentage": improvement
                    })
        
        # Check test status
        if "testing" in refactor_results:
            testing = refactor_results["testing"]
            if testing.get("success"):
                report["tests_status"] = "passed"
            else:
                report["tests_status"] = "failed"
        
        return report
    
    async def _package_api(self, api_results: Dict[str, Any]) -> Dict[str, Any]:
        """Package API development results"""
        package = {
            "endpoints": [],
            "documentation": {},
            "tests": [],
            "deployment_config": {},
            "docs_url": "/api/docs"
        }
        
        # Extract components from results
        for phase, result in api_results.items():
            if result.get("success") and result.get("artifacts"):
                for artifact_id in result["artifacts"]:
                    artifact = self.state["artifacts"].get(artifact_id)
                    if artifact:
                        if phase == "implementation":
                            # Extract endpoints from code
                            package["endpoints"] = self._extract_api_endpoints(artifact)
                        elif phase == "documentation":
                            package["documentation"] = artifact.get("content", {})
                        elif phase == "testing":
                            package["tests"].append(artifact)
                        elif phase == "deployment":
                            package["deployment_config"] = artifact.get("content", {})
        
        return package
    
    def _extract_api_endpoints(self, artifact: Dict[str, Any]) -> List[Dict[str, str]]:
        """Extract API endpoints from code artifact"""
        endpoints = []
        code = artifact.get("content", {}).get("code", "")
        
        # Simple extraction - in production use proper parsing
        import re
        patterns = [
            (r'@app\.get\("([^"]+)"\)', "GET"),
            (r'@app\.post\("([^"]+)"\)', "POST"),
            (r'@app\.put\("([^"]+)"\)', "PUT"),
            (r'@app\.delete\("([^"]+)"\)', "DELETE")
        ]
        
        for pattern, method in patterns:
            for match in re.finditer(pattern, code):
                endpoints.append({
                    "method": method,
                    "path": match.group(1)
                })
        
        return endpoints
    
    def _generate_summary(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate workflow summary"""
        summary = {
            "total_phases": len(results),
            "successful_phases": sum(1 for r in results.values() if r.get("success")),
            "total_artifacts": len(self.state["artifacts"]),
            "execution_time": self._calculate_total_time(results)
        }
        
        return summary
    
    def _calculate_total_time(self, results: Dict[str, Any]) -> float:
        """Calculate total execution time"""
        total_time = 0
        
        for result in results.values():
            if "start_time" in result and "end_time" in result:
                start = datetime.fromisoformat(result["start_time"])
                end = datetime.fromisoformat(result["end_time"])
                total_time += (end - start).total_seconds()
        
        return total_time
    
    def _detect_languages(self, code_artifacts: List[Dict[str, Any]]) -> List[str]:
        """Detect programming languages used"""
        languages = set()
        
        for artifact in code_artifacts:
            language = artifact.get("content", {}).get("language")
            if language:
                languages.add(language)
        
        return list(languages)
    
    def _estimate_coverage(self, deliverables: Dict[str, List]) -> float:
        """Estimate test coverage"""
        code_count = len(deliverables["source_code"])
        test_count = len(deliverables["tests"])
        
        if code_count == 0:
            return 0.0
        
        # Simple estimation
        return min((test_count / code_count) * 100, 95.0)


# Convenience functions for common workflows

async def develop_from_spec(spec: Dict[str, Any], 
                          orchestrator: Optional[BaseOrchestrator] = None) -> Dict[str, Any]:
    """Develop complete project from specification"""
    if not orchestrator:
        from aican.orchestrator.core import AiCanOrchestrator
        orchestrator = AiCanOrchestrator()
    
    workflow = DevelopmentWorkflow(orchestrator)
    return await workflow.execute_full_development(spec)


async def create_rapid_prototype(idea: str,
                               orchestrator: Optional[BaseOrchestrator] = None) -> Dict[str, Any]:
    """Create rapid prototype from idea"""
    if not orchestrator:
        from aican.orchestrator.core import AiCanOrchestrator
        orchestrator = AiCanOrchestrator()
    
    workflow = DevelopmentWorkflow(orchestrator)
    return await workflow.execute_rapid_prototype(idea)


async def review_code(code_path: str,
                     orchestrator: Optional[BaseOrchestrator] = None) -> Dict[str, Any]:
    """Review code comprehensively"""
    if not orchestrator:
        from aican.orchestrator.core import AiCanOrchestrator
        orchestrator = AiCanOrchestrator()
    
    workflow = DevelopmentWorkflow(orchestrator)
    return await workflow.execute_code_review(code_path)


async def fix_bug(bug_description: str, 
                 affected_files: List[str],
                 orchestrator: Optional[BaseOrchestrator] = None) -> Dict[str, Any]:
    """Fix bug with comprehensive workflow"""
    if not orchestrator:
        from aican.orchestrator.core import AiCanOrchestrator
        orchestrator = AiCanOrchestrator()
    
    workflow = DevelopmentWorkflow(orchestrator)
    return await workflow.execute_bug_fix(bug_description, affected_files)


async def refactor_code(target_files: List[str],
                       goals: List[str],
                       orchestrator: Optional[BaseOrchestrator] = None) -> Dict[str, Any]:
    """Refactor code with specific goals"""
    if not orchestrator:
        from aican.orchestrator.core import AiCanOrchestrator
        orchestrator = AiCanOrchestrator()
    
    workflow = DevelopmentWorkflow(orchestrator)
    return await workflow.execute_refactoring(target_files, goals)


async def develop_api(api_spec: Dict[str, Any],
                     orchestrator: Optional[BaseOrchestrator] = None) -> Dict[str, Any]:
    """Develop complete API from specification"""
    if not orchestrator:
        from aican.orchestrator.core import AiCanOrchestrator
        orchestrator = AiCanOrchestrator()
    
    workflow = DevelopmentWorkflow(orchestrator)
    return await workflow.execute_api_development(api_spec)