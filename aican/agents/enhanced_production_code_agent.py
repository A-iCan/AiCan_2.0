#!/usr/bin/env python3
"""
Enhanced Production Code Agent with Advanced Features
Integrates caching, error handling, and configuration management for improved performance.
"""

import ast
import asyncio
import hashlib
import logging
import time
from typing import Dict, Any, List, Optional, Set, Tuple
from dataclasses import dataclass
from pathlib import Path

# Import our new systems
from aican.core.analysis_cache import get_analysis_cache, IntelligentAnalysisCache
from aican.core.error_handling import (
    get_error_handler,
    with_async_error_handling,
    ErrorContext,
    RecoveryAction,
    RecoveryStrategy,
)
from aican.core.config_manager import get_config_manager, get_config

# Import base components from original agent
try:
    from aican.agents.production_code_agent import (
        ProductionCodeAgent,
        SecurityIssue,
        PerformanceIssue,
        SecurityConfig,
        ASTAnalyzer,
        SecurityAnalyzer,
        PerformanceAnalyzer,
        IntelligentDocGenerator,
        SafeRefactorer,
    )
except ImportError:
    # Fallback if original agent components not available
    pass

logger = logging.getLogger(__name__)


@dataclass
class AnalysisResult:
    """Enhanced analysis result with metadata"""

    file_path: str
    analysis_type: str
    result: Dict[str, Any]
    cached: bool = False
    analysis_time: float = 0.0
    cache_hit: bool = False
    errors: List[str] = None


@dataclass
class AgentMetrics:
    """Agent performance metrics"""

    files_analyzed: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    avg_analysis_time: float = 0.0
    error_count: int = 0
    security_issues_found: int = 0
    performance_issues_found: int = 0


class EnhancedProductionCodeAgent:
    """
    Enhanced Production Code Agent with:
    - Intelligent caching for analysis results
    - Advanced error handling and recovery
    - Dynamic configuration management
    - Performance monitoring and metrics
    - Multi-language support framework
    - Incremental analysis capabilities
    """

    def __init__(self, agent_name: str = "enhanced_production_code_agent"):
        """Initialize the enhanced production code agent"""
        self.agent_name = agent_name

        # Core systems
        self.cache = get_analysis_cache()
        self.error_handler = get_error_handler()
        self.config_manager = get_config_manager()

        # Original agent (if available)
        try:
            self.base_agent = ProductionCodeAgent()
        except:
            self.base_agent = None
            logger.warning(
                "Base ProductionCodeAgent not available, using fallback implementation"
            )

        # Configuration
        self.config_section = f"agents.{agent_name}"
        self._load_agent_config()

        # Metrics and state
        self.metrics = AgentMetrics()
        self.supported_languages = set(
            get_config("analysis.supported_languages", ["python"])
        )
        self.analysis_timeout = get_config("analysis.analysis_timeout", 30)
        self.max_file_size_mb = get_config("analysis.max_file_size_mb", 10)

        # Performance tracking
        self._analysis_times: List[float] = []

        logger.info(f"Enhanced Production Code Agent '{agent_name}' initialized")

    def _load_agent_config(self):
        """Load agent-specific configuration"""
        self.enabled = get_config(f"{self.config_section}.enabled", True)
        self.priority = get_config(f"{self.config_section}.priority", 9)
        self.analysis_depth = get_config(
            f"{self.config_section}.analysis_depth", "full"
        )
        self.enable_suggestions = get_config(
            f"{self.config_section}.enable_suggestions", True
        )

        # Setup error recovery configurations
        self._setup_error_recovery()

    def _setup_error_recovery(self):
        """Setup error recovery configurations"""
        self.error_handler.register_recovery_config(
            "file_analysis",
            RecoveryAction(
                strategy=RecoveryStrategy.RETRY,
                max_retries=get_config("error_handling.max_retries", 3),
                retry_delay=get_config("error_handling.retry_delay", 1.0),
                fallback_result={"error": "analysis_failed", "partial_result": True},
            ),
        )

        self.error_handler.register_recovery_config(
            "ast_parsing",
            RecoveryAction(
                strategy=RecoveryStrategy.FALLBACK,
                max_retries=1,
                fallback_result={"syntax_error": True, "analysis_skipped": True},
            ),
        )

    @with_async_error_handling(operation_name="analyze_code")
    async def analyze_code(
        self,
        code: str,
        file_path: str = "unknown",
        language: str = "python",
        analysis_type: str = "full",
        use_cache: bool = True,
    ) -> AnalysisResult:
        """
        Enhanced code analysis with caching and error handling

        Args:
            code: Source code to analyze
            file_path: Path to the source file
            language: Programming language
            analysis_type: Type of analysis (full, security, performance, documentation)
            use_cache: Whether to use caching

        Returns:
            AnalysisResult with comprehensive analysis data
        """
        start_time = time.time()

        # Validate inputs
        if not self._validate_analysis_request(code, file_path, language):
            return AnalysisResult(
                file_path=file_path,
                analysis_type=analysis_type,
                result={"error": "invalid_input"},
                analysis_time=time.time() - start_time,
            )

        # Check cache first
        cached_result = None
        if use_cache:
            cached_result = self.cache.get_analysis(file_path, analysis_type)
            if cached_result:
                self.metrics.cache_hits += 1
                return AnalysisResult(
                    file_path=file_path,
                    analysis_type=analysis_type,
                    result=cached_result,
                    cached=True,
                    cache_hit=True,
                    analysis_time=time.time() - start_time,
                )

        self.metrics.cache_misses += 1

        # Perform analysis
        try:
            if language.lower() == "python":
                result = await self._analyze_python_code(code, analysis_type)
            else:
                result = await self._analyze_generic_code(code, language, analysis_type)

            # Cache the result
            if use_cache and result:
                self.cache.store_analysis(file_path, result, analysis_type)

            # Update metrics
            analysis_time = time.time() - start_time
            self._update_metrics(result, analysis_time)

            return AnalysisResult(
                file_path=file_path,
                analysis_type=analysis_type,
                result=result,
                analysis_time=analysis_time,
            )

        except Exception as e:
            self.metrics.error_count += 1
            logger.error(f"Analysis failed for {file_path}: {e}")

            # Return error result
            return AnalysisResult(
                file_path=file_path,
                analysis_type=analysis_type,
                result={"error": str(e), "analysis_failed": True},
                analysis_time=time.time() - start_time,
                errors=[str(e)],
            )

    def _validate_analysis_request(
        self, code: str, file_path: str, language: str
    ) -> bool:
        """Validate analysis request parameters"""

        # Check if agent is enabled
        if not self.enabled:
            logger.warning(f"Agent {self.agent_name} is disabled")
            return False

        # Check language support
        if language.lower() not in self.supported_languages:
            logger.warning(f"Language {language} not supported by {self.agent_name}")
            return False

        # Check code content
        if not code or not code.strip():
            logger.warning(f"Empty or invalid code for {file_path}")
            return False

        # Check file size
        code_size_mb = len(code.encode("utf-8")) / (1024 * 1024)
        if code_size_mb > self.max_file_size_mb:
            logger.warning(f"File {file_path} too large: {code_size_mb:.1f}MB")
            return False

        return True

    async def _analyze_python_code(
        self, code: str, analysis_type: str
    ) -> Dict[str, Any]:
        """Analyze Python code using AST"""

        # Use base agent if available
        if self.base_agent:
            return await self.base_agent._analyze_code(code)

        # Fallback implementation
        try:
            tree = ast.parse(code)

            # Basic AST analysis
            analyzer = self._get_fallback_analyzer()
            result = analyzer.analyze(tree, code)

            # Add enhanced analysis based on type
            if analysis_type in ["full", "security"]:
                result["security_issues"] = self._basic_security_check(code)

            if analysis_type in ["full", "performance"]:
                result["performance_issues"] = self._basic_performance_check(code)

            return result

        except SyntaxError as e:
            return {
                "syntax_error": str(e),
                "error_line": getattr(e, "lineno", 0),
                "error_column": getattr(e, "offset", 0),
            }

    async def _analyze_generic_code(
        self, code: str, language: str, analysis_type: str
    ) -> Dict[str, Any]:
        """Analyze non-Python code (basic implementation)"""

        lines = code.split("\n")
        non_empty_lines = [
            line for line in lines if line.strip() and not line.strip().startswith("//")
        ]

        return {
            "language": language,
            "analysis_type": analysis_type,
            "metrics": {
                "total_lines": len(lines),
                "code_lines": len(non_empty_lines),
                "comment_lines": len(lines) - len(non_empty_lines),
                "estimated_complexity": min(len(non_empty_lines) // 10, 10),
            },
            "issues": [],
            "suggestions": ["Multi-language analysis available in basic mode"],
        }

    def _get_fallback_analyzer(self):
        """Get fallback AST analyzer"""

        class FallbackAnalyzer:
            def analyze(self, tree, code):
                lines = code.split("\n")
                non_empty_lines = [
                    l for l in lines if l.strip() and not l.strip().startswith("#")
                ]

                return {
                    "complexity": {"cyclomatic_complexity": 1},
                    "metrics": {
                        "lines": len(non_empty_lines),
                        "functions": len(
                            [
                                n
                                for n in ast.walk(tree)
                                if isinstance(n, ast.FunctionDef)
                            ]
                        ),
                        "classes": len(
                            [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
                        ),
                    },
                    "issues": [],
                }

        return FallbackAnalyzer()

    def _basic_security_check(self, code: str) -> List[Dict[str, Any]]:
        """Basic security check for fallback"""
        issues = []

        dangerous_patterns = ["eval(", "exec(", "import pickle", "shell=True"]
        lines = code.split("\n")

        for i, line in enumerate(lines, 1):
            for pattern in dangerous_patterns:
                if pattern in line:
                    issues.append(
                        {
                            "severity": "high",
                            "issue": f"Potentially dangerous pattern: {pattern}",
                            "line": i,
                            "pattern": pattern,
                        }
                    )

        return issues

    def _basic_performance_check(self, code: str) -> List[Dict[str, Any]]:
        """Basic performance check for fallback"""
        issues = []

        # Check for nested loops (basic pattern matching)
        lines = code.split("\n")
        loop_depth = 0
        max_depth = 0

        for i, line in enumerate(lines, 1):
            stripped = line.strip()
            if stripped.startswith("for ") or stripped.startswith("while "):
                loop_depth += 1
                max_depth = max(max_depth, loop_depth)
            elif loop_depth > 0 and not stripped:
                loop_depth = max(0, loop_depth - 1)

        if max_depth >= 3:
            issues.append(
                {
                    "severity": "medium",
                    "issue": f"High loop nesting detected (depth: {max_depth})",
                    "line": 0,
                    "recommendation": "Consider algorithm optimization",
                }
            )

        return issues

    def _update_metrics(self, result: Dict[str, Any], analysis_time: float):
        """Update agent metrics"""
        self.metrics.files_analyzed += 1

        # Track analysis time
        self._analysis_times.append(analysis_time)
        if len(self._analysis_times) > 100:  # Keep last 100 measurements
            self._analysis_times.pop(0)

        self.metrics.avg_analysis_time = sum(self._analysis_times) / len(
            self._analysis_times
        )

        # Count issues
        if "security_issues" in result:
            self.metrics.security_issues_found += len(result["security_issues"])

        if "performance_issues" in result:
            self.metrics.performance_issues_found += len(result["performance_issues"])

    async def analyze_file(
        self, file_path: str, analysis_type: str = "full"
    ) -> AnalysisResult:
        """
        Analyze a file with automatic language detection

        Args:
            file_path: Path to the file to analyze
            analysis_type: Type of analysis to perform

        Returns:
            AnalysisResult with analysis data
        """
        try:
            # Read file
            path = Path(file_path)
            if not path.exists():
                return AnalysisResult(
                    file_path=file_path,
                    analysis_type=analysis_type,
                    result={"error": "file_not_found"},
                    errors=["File not found"],
                )

            # Detect language
            language = self._detect_language(file_path)

            # Read content
            with open(file_path, "r", encoding="utf-8") as f:
                code = f.read()

            # Analyze
            return await self.analyze_code(code, file_path, language, analysis_type)

        except Exception as e:
            logger.error(f"Error analyzing file {file_path}: {e}")
            return AnalysisResult(
                file_path=file_path,
                analysis_type=analysis_type,
                result={"error": str(e)},
                errors=[str(e)],
            )

    def _detect_language(self, file_path: str) -> str:
        """Detect programming language from file extension"""
        extension_map = {
            ".py": "python",
            ".js": "javascript",
            ".ts": "typescript",
            ".java": "java",
            ".cpp": "cpp",
            ".c": "c",
            ".cs": "csharp",
            ".php": "php",
            ".rb": "ruby",
            ".go": "go",
            ".rs": "rust",
        }

        ext = Path(file_path).suffix.lower()
        return extension_map.get(ext, "unknown")

    async def batch_analyze(
        self, file_paths: List[str], analysis_type: str = "full"
    ) -> List[AnalysisResult]:
        """
        Analyze multiple files concurrently

        Args:
            file_paths: List of file paths to analyze
            analysis_type: Type of analysis to perform

        Returns:
            List of AnalysisResult objects
        """
        logger.info(f"Starting batch analysis of {len(file_paths)} files")

        # Create tasks for concurrent execution
        tasks = [
            self.analyze_file(file_path, analysis_type) for file_path in file_paths
        ]

        # Execute with concurrency limit
        max_concurrent = get_config("system.max_concurrent_analysis", 5)
        semaphore = asyncio.Semaphore(max_concurrent)

        async def analyze_with_semaphore(task):
            async with semaphore:
                return await task

        # Run analyses
        results = await asyncio.gather(
            *[analyze_with_semaphore(task) for task in tasks], return_exceptions=True
        )

        # Process results
        analysis_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                analysis_results.append(
                    AnalysisResult(
                        file_path=file_paths[i],
                        analysis_type=analysis_type,
                        result={"error": str(result)},
                        errors=[str(result)],
                    )
                )
            else:
                analysis_results.append(result)

        logger.info(f"Batch analysis completed: {len(analysis_results)} results")
        return analysis_results

    def get_agent_status(self) -> Dict[str, Any]:
        """Get comprehensive agent status"""
        cache_stats = self.cache.get_cache_stats()
        error_analytics = self.error_handler.get_error_analytics()

        return {
            "agent_name": self.agent_name,
            "enabled": self.enabled,
            "priority": self.priority,
            "supported_languages": list(self.supported_languages),
            "metrics": {
                "files_analyzed": self.metrics.files_analyzed,
                "cache_hit_rate": (
                    (
                        self.metrics.cache_hits
                        / max(1, self.metrics.cache_hits + self.metrics.cache_misses)
                    )
                    * 100
                ),
                "avg_analysis_time": self.metrics.avg_analysis_time,
                "error_rate": (
                    self.metrics.error_count / max(1, self.metrics.files_analyzed)
                )
                * 100,
                "security_issues_found": self.metrics.security_issues_found,
                "performance_issues_found": self.metrics.performance_issues_found,
            },
            "cache_stats": cache_stats,
            "error_analytics": error_analytics,
            "configuration": {
                "analysis_depth": self.analysis_depth,
                "enable_suggestions": self.enable_suggestions,
                "analysis_timeout": self.analysis_timeout,
                "max_file_size_mb": self.max_file_size_mb,
            },
        }

    def invalidate_cache(self, file_path: str = None, directory: str = None) -> int:
        """
        Invalidate cache entries

        Args:
            file_path: Specific file to invalidate (optional)
            directory: Directory to invalidate (optional)

        Returns:
            Number of entries invalidated
        """
        if file_path:
            return self.cache.invalidate_file(file_path)
        elif directory:
            return self.cache.invalidate_directory(directory)
        else:
            self.cache.clear_cache()
            return -1  # All entries cleared

    def get_suggestions(self, analysis_result: AnalysisResult) -> List[str]:
        """
        Get improvement suggestions based on analysis results

        Args:
            analysis_result: Analysis result to generate suggestions from

        Returns:
            List of improvement suggestions
        """
        if not self.enable_suggestions:
            return []

        suggestions = []
        result = analysis_result.result

        # Performance suggestions
        if "performance_issues" in result and result["performance_issues"]:
            suggestions.append("Consider optimizing algorithms to reduce complexity")
            suggestions.append("Review loop structures for potential optimization")

        # Security suggestions
        if "security_issues" in result and result["security_issues"]:
            suggestions.append("Address security vulnerabilities found in code")
            suggestions.append(
                "Consider using safer alternatives for flagged functions"
            )

        # Code quality suggestions
        metrics = result.get("metrics", {})
        if metrics.get("functions", 0) > 20:
            suggestions.append(
                "Consider breaking down large modules into smaller files"
            )

        complexity = result.get("complexity", {}).get("cyclomatic_complexity", 0)
        if complexity > 10:
            suggestions.append("High complexity detected - consider refactoring")

        # Caching suggestions
        if analysis_result.analysis_time > 5.0:  # Slow analysis
            suggestions.append(
                "Consider enabling caching for frequently analyzed files"
            )

        return suggestions


# Convenience function to create an enhanced agent
def create_enhanced_production_agent(
    agent_name: str = "enhanced_production_code_agent",
) -> EnhancedProductionCodeAgent:
    """Create and configure an enhanced production code agent"""
    return EnhancedProductionCodeAgent(agent_name)
