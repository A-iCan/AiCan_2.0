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
from aican.agents.simple_code_agent import SimpleCodeAgent
from aican.agents.git_pr_creator import GitIntegrationManager
from aican.agents.specialized_improvers import get_improvement_orchestrator
from aican.agents.multi_language_analyzer import get_multi_language_analyzer
from aican.monitoring.metrics_collector import get_metrics_collector

# Import the existing code quality scorer
sys.path.append("/Users/nguythe")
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
    
    def __init__(self, tu_agent: TuAgentSupervisor) -> Any:
        self.tu_agent = tu_agent
        self.code_agent = SimpleCodeAgent()
        self.quality_scorer = CodeQualityScorer()
        self.eval_system = AgentEvaluationSystem()
        self.git_manager = GitIntegrationManager()
        self.improvement_orchestrator = get_improvement_orchestrator()
        self.multi_language_analyzer = get_multi_language_analyzer()
        self.metrics_collector = get_metrics_collector()
        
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
    
    async def start(self, paths: List[str]) -> Any:
        """Start autonomous code improvement monitoring"""
        self.monitored_paths = set(paths)
        self.running = True
        
        logger.info(f"Starting autonomous code monitoring for paths: {paths}")
        
        # Initial scan
        await self._scan_codebase()
        
        # Start metrics collection
        await self.metrics_collector.start_collection(self)
        
        # Start continuous monitoring
        self._scan_task = asyncio.create_task(self._continuous_monitoring())
        
        return {
            "status": "started",
            "monitored_paths": list(self.monitored_paths),
            "scan_interval": self.scan_interval
        }
    
    async def stop(self) -> Any:
        """Stop code improvement monitoring"""
        self.running = False
        if self._scan_task:
            self._scan_task.cancel()
        
        # Stop metrics collection
        await self.metrics_collector.stop_collection()
        
        logger.info("Autonomous code monitoring stopped")
        
        return {
            "status": "stopped",
            "statistics": self.stats
        }
    
    async def _continuous_monitoring(self) -> Any:
        """Continuously monitor and improve code"""
        while self.running:
            try:
                await self._scan_codebase()
                await asyncio.sleep(self.scan_interval)
            except Exception as e:
                logger.error(f"Error in continuous monitoring: {e}")
                await asyncio.sleep(60)  # Wait before retrying
    
    async def _scan_codebase(self) -> Any:
        """Scan codebase for improvement opportunities"""
        logger.info("Starting codebase scan...")
        
        code_files = []
        for path in self.monitored_paths:
            code_files.extend(self._find_code_files(path))
        
        python_files = code_files  # For compatibility
        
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
        
        # Create PR if we have enough improvements
        await self._check_and_create_pr()
        
        logger.info(f"Codebase scan completed. Analyzed {len(python_files)} files")
    
    def _find_code_files(self, path: str) -> List[str]:
        """Find all supported code files in a directory"""
        code_files = []
        
        # Get supported extensions
        supported_extensions = ['.py'] + self.multi_language_analyzer.get_supported_extensions()
        
        try:
            if os.path.isfile(path):
                if any(path.endswith(ext) for ext in supported_extensions):
                    code_files.append(path)
            elif os.path.isdir(path):
                for root, dirs, files in os.walk(path):
                    # Skip virtual environments and hidden directories
                    dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ['venv', 'node_modules', 'vendor']]
                    
                    for file in files:
                        if any(file.endswith(ext) for ext in supported_extensions):
                            code_files.append(os.path.join(root, file))
        except Exception as e:
            logger.error(f"Error scanning {path}: {e}")
        
        return code_files
    
    async def _analyze_file(self, file_path: str) -> Any:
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
        
        # Check if it's a Python file or other language
        if file_path.endswith('.py'):
            # Use existing Python analysis
            return await self._calculate_python_metrics(file_path, code)
        else:
            # Use multi-language analyzer
            analysis = await self.multi_language_analyzer.analyze_file(file_path, code)
            
            # Convert to CodeMetrics format
            scores = analysis.get("scores", {})
            
            # Create fake SOLID scores for non-Python files
            solid_scores = {
                "S": scores.get("style", 0.7),
                "O": scores.get("complexity", 0.7),
                "L": 0.7,  # Not applicable
                "I": 0.7,  # Not applicable
                "D": scores.get("style", 0.7)
            }
            
            # Calculate lines of code
            lines = code.split('\n')
            loc = len([l for l in lines if l.strip()])
            
            return CodeMetrics(
                file_path=file_path,
                lines_of_code=loc,
                complexity=analysis.get("complexity", 10),
                solid_scores=solid_scores,
                security_score=scores.get("security", 0.7),
                performance_score=scores.get("performance", 0.7),
                documentation_score=scores.get("style", 0.7),  # Use style as proxy
                test_coverage=await self._estimate_test_coverage(file_path),
                overall_score=scores.get("overall", 0.7),
                issues=analysis.get("security_issues", []) + analysis.get("performance_issues", [])
            )
    
    async def _calculate_python_metrics(self, file_path: str, code: str) -> CodeMetrics:
        """Calculate metrics for Python code (original method)"""
        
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
    
    async def _generate_improvement_tasks(self) -> Any:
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
    
    async def _request_improvement_approval(self, task: CodeImprovementTask) -> Any:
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
    
    async def _process_improvement_tasks(self) -> Any:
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
        
        # Use specialized improvers
        improvement_types = []
        
        # Map task type to improver types
        if task.improvement_type == "security":
            improvement_types = ["security", "error_handling"]
        elif task.improvement_type == "optimization":
            improvement_types = ["performance"]
        elif task.improvement_type == "documentation":
            improvement_types = ["documentation", "type_hints"]
        else:  # refactor
            improvement_types = ["security", "performance", "error_handling", "type_hints"]
        
        # Apply improvements
        improved_code, applied = await self.improvement_orchestrator.improve(
            code, task.file_path, improvement_types
        )
        
        if applied and improved_code != code:
            # Verify improvements
            new_metrics = await self._calculate_metrics(task.file_path, improved_code)
            
            # Only apply if actually improved
            if new_metrics.overall_score > self.code_metrics[task.file_path].overall_score:
                logger.info(f"Applied improvements: {', '.join(applied)} to {task.file_path}")
                return improved_code
        
        # Fallback to simple improvements
        if task.improvement_type == "documentation":
            return await self._improve_documentation(code)
        elif task.improvement_type == "security":
            return await self._fix_security_issues(code)
        
        return None
    
    async def _improve_documentation(self, code: str) -> str:
        """Add missing documentation to code"""
        # Use CodeAgent to generate documentation
        doc_result = await self.code_agent._generate_documentation(code)
        
        # Return the documented code
        return doc_result.get('documented_code', code)
    
    async def _fix_security_issues(self, code: str) -> str:
        """Fix security issues in code"""
        # Basic security fixes
        improved = code
        
        # Replace eval() with safer alternatives - be more precise
        import re
        
        # Replace eval() function calls but not in function names
        improved = re.sub(r'\beval\s*\(', 'ast.literal_eval(', improved)
        
        # Add ast import if we made the replacement
        if 'ast.literal_eval(' in improved and 'import ast' not in improved:
            # Add import at the top
            lines = improved.split('\n')
            # Find first non-comment, non-docstring line
            insert_pos = 0
            for i, line in enumerate(lines):
                stripped = line.strip()
                if stripped and not stripped.startswith('#') and not stripped.startswith('"""') and not stripped.startswith("'''"):
                    insert_pos = i
                    break
            
            lines.insert(insert_pos, 'import ast')
            improved = '\n'.join(lines)
        
        return improved
    
    def _record_improvement(self, task: CodeImprovementTask, original: str, improved: str) -> Any:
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
        
        # Save to metrics database
        self.metrics_collector.save_improvement(
            file_path=task.file_path,
            improvement_type=task.improvement_type,
            before_score=task.current_score,
            after_score=task.target_score,
            description=f"Applied {len(task.suggestions)} improvements"
        )
    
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
    
    async def _check_and_create_pr(self) -> Any:
        """Check if we should create a PR for completed improvements"""
        
        # Get completed improvements
        completed_improvements = [
            task.to_dict() for task in self.improvement_tasks.values()
            if task.status == "completed"
        ]
        
        if len(completed_improvements) >= 5:  # Minimum improvements for PR
            # Calculate summary
            summary = {
                "avg_improvement": sum(t["target_score"] - t["original_score"] for t in completed_improvements) / len(completed_improvements),
                "security_fixes": len([t for t in completed_improvements if t["improvement_type"] == "security"]),
                "docs_added": len([t for t in completed_improvements if t["improvement_type"] == "documentation"])
            }
            
            # Create PR
            pr_result = await self.git_manager.process_improvements_for_pr(
                completed_improvements,
                summary
            )
            
            if pr_result.get("success"):
                logger.info(f"Created PR: {pr_result.get('pr_url', 'branch: ' + pr_result.get('branch_name'))}")
                
                # Clear completed tasks
                for task_id in list(self.improvement_tasks.keys()):
                    if self.improvement_tasks[task_id].status == "completed":
                        del self.improvement_tasks[task_id]
            else:
                logger.warning(f"PR creation failed: {pr_result.get('error', pr_result.get('reason'))}")


# Global instance
_code_improver = None


async def get_code_improver(tu_agent: TuAgentSupervisor) -> AutonomousCodeImprover:
    """Get or create global code improver instance"""
    global _code_improver
    if _code_improver is None:
        _code_improver = AutonomousCodeImprover(tu_agent)
    return _code_improver


async def main() -> Any:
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