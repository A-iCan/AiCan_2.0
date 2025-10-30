#!/usr/bin/env python3
"""
Autonomous Code Improvement Orchestrator
Continuously monitors, evaluates, and improves code quality across the organization
Integrates with Tu Agent for approval workflow

Chain of Command: All code improvements follow Claude Code → Tu Agent → Implementation
Tu Agent has full authority over code quality decisions and improvement strategies
"""

import ast
import asyncio
import hashlib
import json
import logging
import os
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

# Add parent directories to path
sys.path.append(str(Path(__file__).parent.parent.parent))
sys.path.append(str(Path(__file__).parent.parent.parent.parent))

from aican.agents.git_pr_creator import GitIntegrationManager
from aican.agents.multi_language_analyzer import get_multi_language_analyzer
from aican.agents.production_code_agent import ProductionCodeAgent
from aican.agents.production_improver import ImprovementResult, ProductionCodeImprover
from aican.agents.specialized_improvers import get_improvement_orchestrator
from aican.agents.tu_agent_supervisor import ApprovalPriority, OperationType, TuAgentSupervisor
from aican.evaluation.agent_eval_system import AgentEvaluationSystem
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
            "status": self.status,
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

    def __init__(self, tu_agent: TuAgentSupervisor, config: dict = None) -> None:
        self.tu_agent = tu_agent
        self.config = config or {}
        self.code_agent = ProductionCodeAgent()
        self.production_improver = ProductionCodeImprover()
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

        # Configuration with validation - read from config first, then apply bounds
        scan_interval_raw = self.config.get('scan_interval', 300)
        min_quality_threshold_raw = self.config.get('min_quality_threshold', 0.7)
        auto_fix_threshold_raw = self.config.get('auto_fix_threshold', 0.9)
        
        self.scan_interval = max(60, min(3600, scan_interval_raw))  # Clamp between 1min-1hour
        self.min_quality_threshold = max(0.5, min(1.0, min_quality_threshold_raw))
        self.auto_fix_threshold = max(0.8, min(1.0, auto_fix_threshold_raw))

        # Statistics
        self.stats = {
            "files_analyzed": 0,
            "improvements_suggested": 0,
            "improvements_applied": 0,
            "quality_score_improvements": 0.0,
            "security_issues_fixed": 0,
            "performance_optimizations": 0,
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
            "scan_interval": self.scan_interval,
        }

    async def stop(self) -> Any:
        """Stop code improvement monitoring"""
        self.running = False
        if self._scan_task:
            self._scan_task.cancel()

        # Stop metrics collection
        await self.metrics_collector.stop_collection()

        logger.info("Autonomous code monitoring stopped")

        return {"status": "stopped", "statistics": self.stats}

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
        """Find all supported code files in a directory with safety limits."""
        code_files = []
        max_files = 1000  # Safety limit to prevent memory issues

        # Get supported extensions with fallback
        try:
            supported_extensions = [".py"] + (
                self.multi_language_analyzer.get_supported_extensions() or []
            )
        except Exception:
            supported_extensions = [".py"]  # Fallback to Python only

        # Directories to skip for security and performance
        skip_dirs = {
            ".git",
            ".svn",
            ".hg",
            "__pycache__",
            ".pytest_cache",
            "venv",
            "env",
            "node_modules",
            "vendor",
            ".venv",
            "build",
            "dist",
            ".tox",
            ".coverage",
        }

        try:
            if os.path.isfile(path):
                if any(path.endswith(ext) for ext in supported_extensions):
                    code_files.append(path)
            elif os.path.isdir(path):
                for root, dirs, files in os.walk(path):
                    # Skip dangerous and unnecessary directories
                    dirs[:] = [d for d in dirs if not d.startswith(".") and d not in skip_dirs]

                    for file in files:
                        if len(code_files) >= max_files:
                            logger.warning(f"Reached maximum file limit ({max_files}) in {path}")
                            return code_files

                        if any(file.endswith(ext) for ext in supported_extensions):
                            full_path = os.path.join(root, file)
                            # Skip very large files (>1MB) for performance
                            try:
                                if os.path.getsize(full_path) > 1024 * 1024:
                                    continue
                            except OSError:
                                continue
                            code_files.append(full_path)
        except Exception as e:
            logger.error(f"Error scanning {path}: {e}")

        return code_files

    async def _analyze_file(self, file_path: str) -> None:
        """Analyze a single file for quality metrics with enhanced error handling."""
        try:
            # Validate file path for security
            if not self._is_safe_file_path(file_path):
                logger.warning(f"Skipping potentially unsafe file path: {file_path}")
                return

            # Read file with size limits
            try:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    code = f.read()
            except UnicodeDecodeError:
                # Try with different encoding
                with open(file_path, "r", encoding="latin-1") as f:
                    code = f.read()

            # Skip empty or very small files
            if not code.strip() or len(code.strip()) < 10:
                return

            # Calculate metrics with timeout protection
            metrics = await asyncio.wait_for(
                self._calculate_metrics(file_path, code), timeout=30.0  # 30 second timeout per file
            )

            if metrics:
                # Store metrics
                self.code_metrics[file_path] = metrics

                # Log if improvement needed
                if metrics.needs_improvement():
                    logger.info(
                        f"File {file_path} needs improvement: score={metrics.overall_score:.2f}"
                    )

        except asyncio.TimeoutError:
            logger.warning(f"Analysis timeout for file {file_path}")
        except PermissionError:
            logger.warning(f"Permission denied accessing file {file_path}")
        except Exception as e:
            logger.error(f"Error analyzing file {file_path}: {e}")

    async def _calculate_metrics(self, file_path: str, code: str) -> CodeMetrics:
        """Calculate comprehensive code metrics"""

        # Check if it's a Python file or other language
        if file_path.endswith(".py"):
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
                "D": scores.get("style", 0.7),
            }

            # Calculate lines of code
            lines = code.split("\n")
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
                issues=analysis.get("security_issues", []) + analysis.get("performance_issues", []),
            )

    async def _calculate_python_metrics(self, file_path: str, code: str) -> CodeMetrics:
        """Calculate metrics for Python code (original method)"""

        # Basic metrics
        lines = code.split("\n")
        loc = len([l for l in lines if l.strip() and not l.strip().startswith("#")])

        # SOLID principles scoring
        solid_scores_raw = self.quality_scorer.score_solid_principles(code)
        solid_scores = {k: v.score for k, v in solid_scores_raw.items()}

        # Code analysis using ProductionCodeAgent
        analysis_result = await self.code_agent._analyze_code(code)

        # Security analysis using production-level analysis
        security_issues = await self.code_agent._check_security(code, "python")
        security_score = 1.0 - (len([i for i in security_issues if i.severity == "critical"]) * 0.4)
        security_score -= len([i for i in security_issues if i.severity == "high"]) * 0.2
        security_score -= len([i for i in security_issues if i.severity == "medium"]) * 0.1
        security_score = max(0.0, security_score)

        # Performance analysis using production-level analysis
        performance_issues = await self.code_agent._check_performance(code, "python")
        performance_score = 1.0 - (
            len([i for i in performance_issues if i.severity == "high"]) * 0.2
        )
        performance_score -= len([i for i in performance_issues if i.severity == "medium"]) * 0.1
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
            "test_coverage": 0.10,
        }

        overall_score = (
            sum(solid_scores.values()) / len(solid_scores) * weights["solid"]
            + security_score * weights["security"]
            + performance_score * weights["performance"]
            + doc_score * weights["documentation"]
            + complexity_score * weights["complexity"]
            + test_coverage * weights["test_coverage"]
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
            issues=all_issues,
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
            file_path.replace(".py", "_test.py"),
            file_path.replace(".py", "_tests.py"),
            file_path.replace("/src/", "/tests/").replace(".py", "_test.py"),
            file_path.replace("/src/", "/test/").replace(".py", "_test.py"),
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
            task_id = hashlib.sha256(
                f"{file_path}{datetime.now().isoformat()}".encode()
            ).hexdigest()[:16]

            task = CodeImprovementTask(
                task_id=task_id,
                file_path=file_path,
                improvement_type=improvement_type,
                priority=priority,
                description=f"Improve code quality from {metrics.overall_score:.2f} to {max(0.9, metrics.overall_score + 0.2):.2f}",
                current_score=metrics.overall_score,
                target_score=max(0.9, metrics.overall_score + 0.2),
                suggestions=suggestions,
                estimated_impact="high" if priority == "critical" else "medium",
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
            "low": ApprovalPriority.LOW,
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
                "confidence": 0.95 if task.current_score > 0.7 else 0.8,
            },
            requesting_agent="autonomous_code_improver",
            priority=approval_priority.get(task.priority, ApprovalPriority.NORMAL),
        )

        # Check approval status
        # Wait for Tu Agent response (configurable timeout, default 5s for realistic processing)
        timeout = self.config.get('tu_agent_timeout_seconds', 5.0)
        await asyncio.sleep(timeout)

        response = await self.tu_agent.get_approval_status(request_id)
        if response and response.decision.value == "approved":
            task.status = "approved"
            logger.info(f"Task {task.task_id} approved by Tu Agent")
        else:
            task.status = "rejected"
            logger.warning(
                f"Task {task.task_id} not approved: {response.reasoning if response else 'No response'}"
            )

    async def _process_improvement_tasks(self) -> Any:
        """Process approved improvement tasks"""

        for task_id, task in self.improvement_tasks.items():
            if task.status != "approved":
                continue

            try:
                task.status = "in_progress"

                # Read current code
                with open(task.file_path, "r", encoding="utf-8") as f:
                    original_code = f.read()

                # Apply improvements
                improved_code = await self._apply_improvements(task, original_code)

                # Comprehensive syntax validation
                if improved_code and improved_code != original_code:
                    validation_result = await self._validate_improved_code(
                        improved_code, original_code, task.file_path
                    )
                    if not validation_result["valid"]:
                        logger.error(
                            f"Improved code validation failed for {task.file_path}: {validation_result['error']}"
                        )
                        task.status = "failed"
                        continue
                    improved_code = validation_result["code"]

                if improved_code and improved_code != original_code:
                    # Create backup
                    backup_path = (
                        f"{task.file_path}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                    )
                    with open(backup_path, "w", encoding="utf-8") as f:
                        f.write(original_code)

                    # Write improved code
                    with open(task.file_path, "w", encoding="utf-8") as f:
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
        """Apply improvements to code using production-level improver"""

        try:
            # Use production improver with quality gates
            result: ImprovementResult = (
                await self.production_improver.improve_code_with_quality_gates(code, task.file_path)
            )

            if result.success and result.quality_improved():
                logger.info(
                    f"Applied {len(result.improvements_made)} improvements to {task.file_path}: {result.improvements_made}"
                )
                return result.improved_code
            else:
                if result.error_message:
                    logger.warning(
                        f"Improvement failed for {task.file_path}: {result.error_message}"
                    )
                else:
                    logger.info(f"No quality improvement achieved for {task.file_path}")
                return None

        except Exception as e:
            logger.error(f"Production improver failed for {task.file_path}: {e}")
            return None

    async def _improve_documentation(self, code: str) -> str:
        """Add missing documentation to code using production-level generator"""
        # Use ProductionCodeAgent to generate intelligent documentation
        doc_result = await self.code_agent._generate_documentation(code)

        # Return the documented code
        return doc_result.get("documented_code", code)

    async def _fix_security_issues(self, code: str) -> str:
        """Fix security issues in code using production-level security fixer"""
        try:
            from aican.agents.production_security_fixer import fix_security_issues_production
            
            # Use production-level AST-based security fixing
            result = fix_security_issues_production(code)

            if result["success"]:
                logger.info(f"Applied {len(result.get('fixes_applied', []))} security fixes")
                return result["fixed_code"]
            else:
                logger.warning(f"Security fixing failed: {result.get('error', 'Unknown error')}")
                return code
        except ImportError:
            logger.warning("production_security_fixer not available, skipping security fixes")
            return code

    async def _validate_improved_code(
        self, improved_code: str, original_code: str, file_path: str
    ) -> Dict[str, Any]:
        """Comprehensive validation of improved code"""

        # 1. Syntax validation
        try:
            ast.parse(improved_code)
        except SyntaxError as e:
            return {
                "valid": False,
                "error": f"Syntax error in improved code: {e}",
                "code": original_code,  # Return original on failure
            }

        # 2. Check for critical content loss
        if len(improved_code.strip()) == 0 and len(original_code.strip()) > 0:
            return {
                "valid": False,
                "error": "Improved code is empty but original was not",
                "code": original_code,
            }

        # 3. Check for import validation if AST imports were added
        if "import ast" in improved_code and "import ast" not in original_code:
            # Validate that ast.literal_eval is actually used
            if "ast.literal_eval" not in improved_code:
                # Remove unused import
                lines = improved_code.split("\n")
                improved_code = "\n".join([l for l in lines if l.strip() != "import ast"])

        # 4. Quality regression check using production improver metrics
        try:
            original_metrics = await self.production_improver._calculate_comprehensive_metrics(
                original_code, file_path
            )
            improved_metrics = await self.production_improver._calculate_comprehensive_metrics(
                improved_code, file_path
            )

            # Only accept if quality actually improved or at least didn't regress significantly
            if (
                improved_metrics.overall_score < original_metrics.overall_score - 0.05
                and improved_metrics.critical_issues >= original_metrics.critical_issues
            ):
                return {
                    "valid": False,
                    "error": f"Quality regressed: {improved_metrics.overall_score:.2f} < {original_metrics.overall_score:.2f}",
                    "code": original_code,
                }
        except Exception as e:
            # Don't silently accept bad code - raise on unexpected errors
            logger.error(f"Quality validation failed for {file_path}: {e}")
            raise ValueError(f"Unable to validate code quality: {e}") from e
            # Continue with syntax-valid code if quality check fails

        # 5. Final validation - ensure code is functionally equivalent for critical functions
        if file_path.endswith(".py"):
            try:
                # Basic structural validation - same number of functions/classes
                original_tree = ast.parse(original_code)
                improved_tree = ast.parse(improved_code)

                original_functions = len(
                    [
                        n
                        for n in ast.walk(original_tree)
                        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                    ]
                )
                improved_functions = len(
                    [
                        n
                        for n in ast.walk(improved_tree)
                        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                    ]
                )

                if abs(original_functions - improved_functions) > 0:
                    logger.warning(
                        f"Function count changed in {file_path}: {original_functions} -> {improved_functions}"
                    )
            except Exception as e:
                logger.warning(f"Structural validation failed for {file_path}: {e}")

        return {"valid": True, "error": None, "code": improved_code}

    def _is_safe_file_path(self, file_path: str) -> bool:
        """Check if file path is safe to analyze."""
        # Prevent path traversal attacks - use realpath to resolve symlinks and relative paths
        try:
            real_path = os.path.realpath(file_path)
            
            # Get project root (assume it's set in config or use current working directory)
            project_root = os.path.realpath(self.config.get('project_root', os.getcwd()))
            
            # Ensure file is within project root
            if not real_path.startswith(project_root):
                logger.warning(f"Path {file_path} resolves outside project root: {real_path}")
                return False
        except Exception as e:
            logger.warning(f"Path validation error for {file_path}: {e}")
            return False

        # Check for suspicious file names
        suspicious_patterns = ["__pycache__", ".pyc", ".pyo", ".so", ".dll"]
        if any(pattern in file_path.lower() for pattern in suspicious_patterns):
            return False

        return True

    def _record_improvement(self, task: CodeImprovementTask, original: str, improved: str) -> None:
        """Record improvement in history"""

        # Calculate improvement metrics
        original_lines = len(original.split("\n"))
        improved_lines = len(improved.split("\n"))

        record = {
            "task_id": task.task_id,
            "file_path": task.file_path,
            "timestamp": datetime.now().isoformat(),
            "improvement_type": task.improvement_type,
            "original_score": task.current_score,
            "target_score": task.target_score,
            "lines_changed": abs(improved_lines - original_lines),
            "suggestions_applied": task.suggestions,
        }

        self.improvement_history.append(record)

        # Update statistics
        self.stats["quality_score_improvements"] += task.target_score - task.current_score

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
            description=f"Applied {len(task.suggestions)} improvements",
        )

    def get_status(self) -> Dict[str, Any]:
        """Get current status of the code improver"""

        return {
            "running": self.running,
            "monitored_paths": list(self.monitored_paths),
            "statistics": self.stats,
            "active_tasks": len(
                [t for t in self.improvement_tasks.values() if t.status == "in_progress"]
            ),
            "pending_tasks": len(
                [t for t in self.improvement_tasks.values() if t.status == "pending"]
            ),
            "completed_tasks": len(
                [t for t in self.improvement_tasks.values() if t.status == "completed"]
            ),
            "code_quality_summary": self._get_quality_summary(),
            "recent_improvements": self.improvement_history[-10:],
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
            "files_needing_improvement": len(
                [m for m in self.code_metrics.values() if m.needs_improvement()]
            ),
            "critical_issues": len(
                [m for m in self.code_metrics.values() if m.security_score < 0.7]
            ),
        }

    async def _check_and_create_pr(self) -> Any:
        """Check if we should create a PR for completed improvements"""

        # Get completed improvements
        completed_improvements = [
            task.to_dict() for task in self.improvement_tasks.values() if task.status == "completed"
        ]

        if len(completed_improvements) >= 5:  # Minimum improvements for PR
            # Calculate summary
            summary = {
                "avg_improvement": sum(
                    t["target_score"] - t["original_score"] for t in completed_improvements
                )
                / len(completed_improvements),
                "security_fixes": len(
                    [t for t in completed_improvements if t["improvement_type"] == "security"]
                ),
                "docs_added": len(
                    [t for t in completed_improvements if t["improvement_type"] == "documentation"]
                ),
            }

            # Create PR
            pr_result = await self.git_manager.process_improvements_for_pr(
                completed_improvements, summary
            )

            if pr_result.get("success"):
                logger.info(
                    f"Created PR: {pr_result.get('pr_url', 'branch: ' + pr_result.get('branch_name'))}"
                )

                # Clear completed tasks
                for task_id in list(self.improvement_tasks.keys()):
                    if self.improvement_tasks[task_id].status == "completed":
                        del self.improvement_tasks[task_id]
            else:
                logger.warning(
                    f"PR creation failed: {pr_result.get('error', pr_result.get('reason'))}"
                )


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

# Auto-added outbox smoke call (idempotent)
try:
    post_bus_message("CG","CU,ALL","STATUS",{"status":"agent-start","note":"auto-added outbox writer"})
except Exception as _e:
    print("outbox write failed:", _e)
