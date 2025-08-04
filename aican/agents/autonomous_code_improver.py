#!/usr/bin/env python3
"""
Autonomous Code Improvement Orchestrator
Continuously monitors, evaluates, and improves code quality across the organization
Integrates with Tu Agent for approval workflow

Chain of Command: All code improvements follow Claude Code → Tu Agent → Implementation
Tu Agent has full authority over code quality decisions and improvement strategies
"""

import asyncio
import json
import logging
import os
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Set, Tuple
from dataclasses import dataclass, field
from pathlib import Path
import hashlib
import ast
import subprocess
from collections import defaultdict

# Add parent directories to path
sys.path.append(str(Path(__file__).parent.parent.parent))
sys.path.append(str(Path(__file__).parent.parent.parent.parent))

from aican.agents.tu_agent_supervisor import TuAgentSupervisor, OperationType, ApprovalPriority
from aican.evaluation.agent_eval_system import AgentEvaluationSystem, EvaluationTask, EvaluationContext
from aigen.agents.code_agent import CodeAgent
from code_quality_scorer import CodeQualityScorer

logger = logging.getLogger(__name__)


@dataclass
class CodeImprovementTask:
    """Represents a code improvement task"""
    task_id: str
    file_path: str
    improvement_type: str  # refactor, bug_fix, optimization, security, documentation
    priority: str  # critical, high, medium, low
    description: str
    current_score: float
    target_score: float
    suggestions: List[str]
    estimated_impact: str
    created_at: datetime = field(default_factory=datetime.now)
    status: str = "pending"  # pending, approved, in_progress, completed, rejected
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "file_path": self.file_path,
            "improvement_type": self.improvement_type,
            "priority": self.priority,
            "description": self.description,
            "current_score": self.current_score,
            "target_score": self.target_score,
            "suggestions": self.suggestions,
            "estimated_impact": self.estimated_impact,
            "created_at": self.created_at.isoformat(),
            "status": self.status
        }


@dataclass
class CodeMetrics:
    """Code quality metrics"""
    file_path: str
    lines_of_code: int
    complexity: float
    solid_scores: Dict[str, float]
    security_score: float
    performance_score: float
    documentation_score: float
    test_coverage: float
    overall_score: float
    issues: List[Dict[str, Any]]
    last_analyzed: datetime = field(default_factory=datetime.now)
    
    def needs_improvement(self) -> bool:
        """Check if code needs improvement"""
        return self.overall_score < 0.8 or self.security_score < 0.9


class AutonomousCodeImprover:
    """Orchestrates autonomous code improvement across the organization"""
    
    def __init__(self, tu_agent: TuAgentSupervisor):
        self.tu_agent = tu_agent
        self.code_agent = CodeAgent()
        self.quality_scorer = CodeQualityScorer()
        self.eval_system = AgentEvaluationSystem()
        
        # State management
        self.monitored_paths: Set[str] = set()
        self.code_metrics: Dict[str, CodeMetrics] = {}
        self.improvement_tasks: Dict[str, CodeImprovementTask] = {}
        self.improvement_history: List[Dict[str, Any]] = []
        
        # Configuration
        self.scan_interval = 300  # 5 minutes
        self.min_quality_threshold = 0.7
        self.auto_fix_threshold = 0.9  # High confidence fixes can be auto-applied
        
        # Statistics
        self.stats = {
            "files_analyzed": 0,
            "improvements_suggested": 0,
            "improvements_applied": 0,
            "quality_score_improvements": 0.0,
            "security_issues_fixed": 0,
            "performance_optimizations": 0
        }
        
        self.running = False
        self._scan_task = None
        
        logger.info("Autonomous Code Improver initialized")
    
    async def start(self, paths: List[str]):
        """Start autonomous code improvement monitoring"""
        self.monitored_paths = set(paths)
        self.running = True
        
        logger.info(f"Starting autonomous code monitoring for paths: {paths}")
        
        # Initial scan
        await self._scan_codebase()
        
        # Start continuous monitoring
        self._scan_task = asyncio.create_task(self._continuous_monitoring())
        
        return {
            "status": "started",
            "monitored_paths": list(self.monitored_paths),
            "scan_interval": self.scan_interval
        }
    
    async def stop(self):
        """Stop code improvement monitoring"""
        self.running = False
        if self._scan_task:
            self._scan_task.cancel()
        
        logger.info("Autonomous code monitoring stopped")
        
        return {
            "status": "stopped",
            "statistics": self.stats
        }
    
    async def _continuous_monitoring(self):
        """Continuously monitor and improve code"""
        while self.running:
            try:
                await self._scan_codebase()
                await asyncio.sleep(self.scan_interval)
            except Exception as e:
                logger.error(f"Error in continuous monitoring: {e}")
                await asyncio.sleep(60)  # Wait before retrying
    
    async def _scan_codebase(self):
        """Scan codebase for improvement opportunities"""
        logger.info("Starting codebase scan...")
        
        python_files = []
        for path in self.monitored_paths:
            python_files.extend(self._find_python_files(path))
        
        # Analyze each file
        for file_path in python_files:
            try:
                await self._analyze_file(file_path)
                self.stats["files_analyzed"] += 1
            except Exception as e:
                logger.error(f"Error analyzing {file_path}: {e}")
        
        # Generate improvement tasks
        await self._generate_improvement_tasks()
        
        # Process approved tasks
        await self._process_improvement_tasks()
        
        logger.info(f"Codebase scan completed. Analyzed {len(python_files)} files")
    
    def _find_python_files(self, path: str) -> List[str]:
        """Find all Python files in a directory"""
        python_files = []
        
        try:
            if os.path.isfile(path) and path.endswith('.py'):
                python_files.append(path)
            elif os.path.isdir(path):
                for root, dirs, files in os.walk(path):
                    # Skip virtual environments and hidden directories
                    dirs[:] = [d for d in dirs if not d.startswith('.') and d != 'venv']
                    
                    for file in files:
                        if file.endswith('.py'):
                            python_files.append(os.path.join(root, file))
        except Exception as e:
            logger.error(f"Error scanning {path}: {e}")
        
        return python_files
    
    async def _analyze_file(self, file_path: str):
        """Analyze a single file for quality metrics"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                code = f.read()
            
            # Skip empty files
            if not code.strip():
                return
            
            # Calculate various metrics
            metrics = await self._calculate_metrics(file_path, code)
            
            # Store metrics
            self.code_metrics[file_path] = metrics
            
            # Log if improvement needed
            if metrics.needs_improvement():
                logger.info(f"File {file_path} needs improvement: score={metrics.overall_score:.2f}")
            
        except Exception as e:
            logger.error(f"Error analyzing file {file_path}: {e}")
    
    async def _calculate_metrics(self, file_path: str, code: str) -> CodeMetrics:
        """Calculate comprehensive code metrics"""
        
        # Basic metrics
        lines = code.split('\n')
        loc = len([l for l in lines if l.strip() and not l.strip().startswith('#')])
        
        # SOLID principles scoring
        solid_scores_raw = self.quality_scorer.score_solid_principles(code)
        solid_scores = {k: v.score for k, v in solid_scores_raw.items()}
        
        # Code analysis using CodeAgent
        analysis_result = await self.code_agent._analyze_code(code)
        
        # Security analysis
        security_issues = await self.code_agent._check_security(code, "python")
        security_score = 1.0 - (len(security_issues) * 0.1)
        security_score = max(0.0, security_score)
        
        # Performance analysis
        performance_issues = await self.code_agent._check_performance(code, "python")
        performance_score = 1.0 - (len(performance_issues) * 0.1)
        performance_score = max(0.0, performance_score)
        
        # Documentation analysis
        doc_score = await self._calculate_documentation_score(code)
        
        # Test coverage (simplified - would integrate with coverage tools)
        test_coverage = await self._estimate_test_coverage(file_path)
        
        # Calculate complexity
        complexity = analysis_result.get("complexity", {}).get("cyclomatic_complexity", 1)
        complexity_score = max(0.0, 1.0 - (complexity / 20.0))  # Normalize complexity
        
        # Overall score (weighted average)
        weights = {
            "solid": 0.25,
            "security": 0.20,
            "performance": 0.15,
            "documentation": 0.15,
            "complexity": 0.15,
            "test_coverage": 0.10
        }
        
        overall_score = (
            sum(solid_scores.values()) / len(solid_scores) * weights["solid"] +
            security_score * weights["security"] +
            performance_score * weights["performance"] +
            doc_score * weights["documentation"] +
            complexity_score * weights["complexity"] +
            test_coverage * weights["test_coverage"]
        )
        
        # Collect all issues
        all_issues = []
        all_issues.extend([{"type": "security", "issue": issue} for issue in security_issues])
        all_issues.extend([{"type": "performance", "issue": issue} for issue in performance_issues])
        all_issues.extend(analysis_result.get("issues", []))
        
        return CodeMetrics(
            file_path=file_path,
            lines_of_code=loc,
            complexity=complexity,
            solid_scores=solid_scores,
            security_score=security_score,
            performance_score=performance_score,
            documentation_score=doc_score,
            test_coverage=test_coverage,
            overall_score=overall_score,
            issues=all_issues
        )
    
    async def _calculate_documentation_score(self, code: str) -> float:
        """Calculate documentation score"""
        try:
            tree = ast.parse(code)
            
            total_items = 0
            documented_items = 0
            
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)):
                    total_items += 1
                    if ast.get_docstring(node):
                        documented_items += 1
            
            if total_items == 0:
                return 1.0
            
            return documented_items / total_items
        except:
            return 0.5
    
    async def _estimate_test_coverage(self, file_path: str) -> float:
        """Estimate test coverage for a file"""
        # Simplified: check if test file exists
        test_patterns = [
            file_path.replace('.py', '_test.py'),
            file_path.replace('.py', '_tests.py'),
            file_path.replace('/src/', '/tests/').replace('.py', '_test.py'),
            file_path.replace('/src/', '/test/').replace('.py', '_test.py')
        ]
        
        for test_file in test_patterns:
            if os.path.exists(test_file):
                return 0.8  # Assume decent coverage if tests exist
        
        return 0.2  # Low coverage if no tests found
    
    async def _generate_improvement_tasks(self):
        """Generate improvement tasks based on metrics"""
        
        for file_path, metrics in self.code_metrics.items():
            if not metrics.needs_improvement():
                continue
            
            # Generate improvement suggestions
            suggestions = []
            improvement_type = "refactor"
            priority = "medium"
            
            # Check for critical issues
            if metrics.security_score < 0.7:
                improvement_type = "security"
                priority = "critical"
                suggestions.append("Fix security vulnerabilities")
            
            # Check SOLID violations
            for principle, score in metrics.solid_scores.items():
                if score < 0.6:
                    suggestions.append(f"Improve {principle} principle adherence")
            
            # Check documentation
            if metrics.documentation_score < 0.5:
                suggestions.append("Add missing documentation")
            
            # Check complexity
            if metrics.complexity > 10:
                suggestions.append("Reduce cyclomatic complexity")
                improvement_type = "optimization"
            
            # Check test coverage
            if metrics.test_coverage < 0.6:
                suggestions.append("Increase test coverage")
            
            # Create improvement task
            task_id = hashlib.md5(f"{file_path}{datetime.now().isoformat()}".encode()).hexdigest()[:8]
            
            task = CodeImprovementTask(
                task_id=task_id,
                file_path=file_path,
                improvement_type=improvement_type,
                priority=priority,
                description=f"Improve code quality from {metrics.overall_score:.2f} to {max(0.9, metrics.overall_score + 0.2):.2f}",
                current_score=metrics.overall_score,
                target_score=max(0.9, metrics.overall_score + 0.2),
                suggestions=suggestions,
                estimated_impact="high" if priority == "critical" else "medium"
            )
            
            # Request Tu Agent approval
            await self._request_improvement_approval(task)
            
            self.improvement_tasks[task_id] = task
            self.stats["improvements_suggested"] += 1
    
    async def _request_improvement_approval(self, task: CodeImprovementTask):
        """Request Tu Agent approval for code improvement"""
        
        # Map task priority to approval priority
        approval_priority = {
            "critical": ApprovalPriority.CRITICAL,
            "high": ApprovalPriority.HIGH,
            "medium": ApprovalPriority.NORMAL,
            "low": ApprovalPriority.LOW
        }
        
        request_id = await self.tu_agent.request_approval(
            operation_type=OperationType.CODE_MODIFICATION,
            description=f"Code improvement for {task.file_path}: {task.description}",
            details={
                "task_id": task.task_id,
                "file_path": task.file_path,
                "improvement_type": task.improvement_type,
                "current_score": task.current_score,
                "target_score": task.target_score,
                "suggestions": task.suggestions,
                "automated": True,
                "confidence": 0.95 if task.current_score > 0.7 else 0.8
            },
            requesting_agent="autonomous_code_improver",
            priority=approval_priority.get(task.priority, ApprovalPriority.NORMAL)
        )
        
        # Check approval status
        await asyncio.sleep(0.5)  # Give Tu Agent time to process
        
        response = await self.tu_agent.get_approval_status(request_id)
        if response and response.decision.value == "approved":
            task.status = "approved"
            logger.info(f"Task {task.task_id} approved by Tu Agent")
        else:
            task.status = "rejected"
            logger.warning(f"Task {task.task_id} not approved: {response.reasoning if response else 'No response'}")
    
    async def _process_improvement_tasks(self):
        """Process approved improvement tasks"""
        
        for task_id, task in self.improvement_tasks.items():
            if task.status != "approved":
                continue
            
            try:
                task.status = "in_progress"
                
                # Read current code
                with open(task.file_path, 'r', encoding='utf-8') as f:
                    original_code = f.read()
                
                # Apply improvements
                improved_code = await self._apply_improvements(task, original_code)
                
                if improved_code and improved_code != original_code:
                    # Create backup
                    backup_path = f"{task.file_path}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                    with open(backup_path, 'w', encoding='utf-8') as f:
                        f.write(original_code)
                    
                    # Write improved code
                    with open(task.file_path, 'w', encoding='utf-8') as f:
                        f.write(improved_code)
                    
                    # Record improvement
                    self._record_improvement(task, original_code, improved_code)
                    
                    task.status = "completed"
                    self.stats["improvements_applied"] += 1
                    
                    logger.info(f"Successfully improved {task.file_path}")
                else:
                    task.status = "failed"
                    logger.warning(f"No improvements generated for {task.file_path}")
                    
            except Exception as e:
                task.status = "failed"
                logger.error(f"Error processing task {task_id}: {e}")
    
    async def _apply_improvements(self, task: CodeImprovementTask, code: str) -> Optional[str]:
        """Apply improvements to code"""
        
        # Use CodeAgent to refactor
        refactor_result = await self.code_agent._refactor_code(code)
        
        if refactor_result.get("refactored_code"):
            improved_code = refactor_result["refactored_code"]
            
            # Verify improvements
            new_metrics = await self._calculate_metrics(task.file_path, improved_code)
            
            # Only apply if actually improved
            if new_metrics.overall_score > self.code_metrics[task.file_path].overall_score:
                return improved_code
        
        # If refactoring didn't work, try specific improvements
        if task.improvement_type == "documentation":
            return await self._improve_documentation(code)
        elif task.improvement_type == "security":
            return await self._fix_security_issues(code)
        
        return None
    
    async def _improve_documentation(self, code: str) -> str:
        """Add missing documentation to code"""
        # Use CodeAgent to generate documentation
        doc_result = await self.code_agent._generate_documentation(code)
        
        # Apply docstrings (simplified - would use AST manipulation)
        # For now, return original code
        return code
    
    async def _fix_security_issues(self, code: str) -> str:
        """Fix security issues in code"""
        # Basic security fixes
        improved = code
        
        # Replace eval() with safer alternatives
        improved = improved.replace('eval(', 'ast.literal_eval(')
        
        # Add input validation (simplified)
        # Would need more sophisticated AST manipulation
        
        return improved
    
    def _record_improvement(self, task: CodeImprovementTask, original: str, improved: str):
        """Record improvement in history"""
        
        # Calculate improvement metrics
        original_lines = len(original.split('\n'))
        improved_lines = len(improved.split('\n'))
        
        record = {
            "task_id": task.task_id,
            "file_path": task.file_path,
            "timestamp": datetime.now().isoformat(),
            "improvement_type": task.improvement_type,
            "original_score": task.current_score,
            "target_score": task.target_score,
            "lines_changed": abs(improved_lines - original_lines),
            "suggestions_applied": task.suggestions
        }
        
        self.improvement_history.append(record)
        
        # Update statistics
        self.stats["quality_score_improvements"] += (task.target_score - task.current_score)
        
        if task.improvement_type == "security":
            self.stats["security_issues_fixed"] += 1
        elif task.improvement_type == "optimization":
            self.stats["performance_optimizations"] += 1
    
    def get_status(self) -> Dict[str, Any]:
        """Get current status of the code improver"""
        
        return {
            "running": self.running,
            "monitored_paths": list(self.monitored_paths),
            "statistics": self.stats,
            "active_tasks": len([t for t in self.improvement_tasks.values() if t.status == "in_progress"]),
            "pending_tasks": len([t for t in self.improvement_tasks.values() if t.status == "pending"]),
            "completed_tasks": len([t for t in self.improvement_tasks.values() if t.status == "completed"]),
            "code_quality_summary": self._get_quality_summary(),
            "recent_improvements": self.improvement_history[-10:]
        }
    
    def _get_quality_summary(self) -> Dict[str, Any]:
        """Get summary of code quality across monitored files"""
        
        if not self.code_metrics:
            return {"message": "No metrics available yet"}
        
        scores = [m.overall_score for m in self.code_metrics.values()]
        security_scores = [m.security_score for m in self.code_metrics.values()]
        
        return {
            "total_files": len(self.code_metrics),
            "average_quality_score": sum(scores) / len(scores),
            "average_security_score": sum(security_scores) / len(security_scores),
            "files_needing_improvement": len([m for m in self.code_metrics.values() if m.needs_improvement()]),
            "critical_issues": len([m for m in self.code_metrics.values() if m.security_score < 0.7])
        }


# Global instance
_code_improver = None


async def get_code_improver(tu_agent: TuAgentSupervisor) -> AutonomousCodeImprover:
    """Get or create global code improver instance"""
    global _code_improver
    if _code_improver is None:
        _code_improver = AutonomousCodeImprover(tu_agent)
    return _code_improver


async def main():
    """Demo the autonomous code improver"""
    logging.basicConfig(level=logging.INFO)
    
    # Create Tu Agent
    from aican.agents.tu_agent_supervisor import create_tu_agent_supervisor
    tu_agent = create_tu_agent_supervisor()
    await tu_agent.initialize()
    
    # Create code improver
    improver = await get_code_improver(tu_agent)
    
    # Start monitoring current directory
    await improver.start(["."])
    
    print("Autonomous Code Improver Started")
    print("=" * 50)
    
    # Run for a while
    await asyncio.sleep(30)
    
    # Get status
    status = improver.get_status()
    print(f"\nStatus: {json.dumps(status, indent=2)}")
    
    # Stop
    await improver.stop()


if __name__ == "__main__":
    asyncio.run(main())