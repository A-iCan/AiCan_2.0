#!/usr/bin/env python3
"""
Enhanced Autonomous Code Improver with Advanced Capabilities
Integrates caching, error handling, configuration management, and performance monitoring.
"""

import asyncio
import json
import logging
import os
import sys
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Set, Tuple
from dataclasses import dataclass, field, asdict
from pathlib import Path
import hashlib

# Import our new systems
from aican.core.analysis_cache import get_analysis_cache
from aican.core.error_handling import (
    get_error_handler, with_async_error_handling, ErrorContext,
    RecoveryAction, RecoveryStrategy
)
from aican.core.config_manager import get_config_manager, get_config

# Import enhanced agent
from aican.agents.enhanced_production_code_agent import (
    EnhancedProductionCodeAgent, AnalysisResult
)

logger = logging.getLogger(__name__)


@dataclass
class EnhancedCodeImprovementTask:
    """Enhanced code improvement task with additional metadata"""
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
    status: str = "pending"  # pending, approved, in_progress, completed, rejected, cached
    
    # Enhanced fields
    analysis_result: Optional[AnalysisResult] = None
    estimated_effort: str = "unknown"  # low, medium, high
    dependencies: List[str] = field(default_factory=list)
    retry_count: int = 0
    last_retry: Optional[datetime] = None
    cached_result: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        result = asdict(self)
        result["created_at"] = self.created_at.isoformat()
        if self.last_retry:
            result["last_retry"] = self.last_retry.isoformat()
        # Don't serialize complex analysis_result object
        result["analysis_result"] = None
        return result


@dataclass 
class EnhancedCodeMetrics:
    """Enhanced code quality metrics with trend tracking"""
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
    
    # Enhanced fields
    analysis_history: List[Dict[str, Any]] = field(default_factory=list)
    trend_direction: str = "stable"  # improving, declining, stable
    improvement_velocity: float = 0.0  # score change per day
    cached_analysis: bool = False
    language: str = "python"
    
    def needs_improvement(self) -> bool:
        """Check if code needs improvement"""
        return self.overall_score < get_config("analysis.quality_threshold", 0.7) or self.security_score < get_config("analysis.security_threshold", 0.9)
    
    def add_analysis_point(self, score: float):
        """Add analysis point to history"""
        self.analysis_history.append({
            "timestamp": datetime.now().isoformat(),
            "score": score
        })
        
        # Keep only recent history
        if len(self.analysis_history) > 50:
            self.analysis_history = self.analysis_history[-25:]
        
        # Update trend
        self._update_trend()
    
    def _update_trend(self):
        """Update trend analysis"""
        if len(self.analysis_history) < 2:
            return
        
        recent_scores = [point["score"] for point in self.analysis_history[-10:]]
        if len(recent_scores) >= 2:
            trend = (recent_scores[-1] - recent_scores[0]) / len(recent_scores)
            
            if trend > 0.01:
                self.trend_direction = "improving"
            elif trend < -0.01:
                self.trend_direction = "declining"
            else:
                self.trend_direction = "stable"
            
            self.improvement_velocity = trend


class EnhancedAutonomousCodeImprover:
    """
    Enhanced Autonomous Code Improver with:
    - Intelligent caching for analysis results and improvement suggestions
    - Advanced error handling with circuit breakers and recovery strategies
    - Dynamic configuration management with hot-reloading
    - Performance monitoring and analytics
    - Incremental analysis for large codebases
    - Smart prioritization based on impact and effort
    - Trend analysis and predictive insights
    """
    
    def __init__(self, agent_name: str = "enhanced_autonomous_code_improver"):
        """Initialize the enhanced autonomous code improver"""
        self.agent_name = agent_name
        
        # Core systems
        self.cache = get_analysis_cache()
        self.error_handler = get_error_handler()
        self.config_manager = get_config_manager()
        
        # Enhanced production code agent
        self.code_agent = EnhancedProductionCodeAgent("improver_code_agent")
        
        # Configuration
        self.config_section = f"agents.{agent_name}"
        self._load_agent_config()
        
        # State management (enhanced)
        self.monitored_paths: Set[str] = set()
        self.code_metrics: Dict[str, EnhancedCodeMetrics] = {}
        self.improvement_tasks: Dict[str, EnhancedCodeImprovementTask] = {}
        self.improvement_history: List[Dict[str, Any]] = []
        
        # Performance tracking
        self.performance_metrics = {
            "files_analyzed": 0,
            "improvements_suggested": 0,
            "improvements_applied": 0,
            "cache_hit_rate": 0.0,
            "avg_analysis_time": 0.0,
            "error_rate": 0.0,
            "uptime_start": datetime.now()
        }
        
        # Setup error recovery
        self._setup_error_recovery()
        
        # Task management
        self.running = False
        self._scan_task = None
        self._improvement_task = None
        
        logger.info(f"Enhanced Autonomous Code Improver '{agent_name}' initialized")
    
    def _load_agent_config(self):
        """Load enhanced agent configuration"""
        self.enabled = get_config(f"{self.config_section}.enabled", True)
        self.scan_interval = get_config(f"{self.config_section}.scan_interval", 300)
        self.auto_approve_threshold = get_config(f"{self.config_section}.auto_approve_threshold", 0.95)
        self.max_concurrent_improvements = get_config(f"{self.config_section}.max_concurrent_improvements", 3)
        self.incremental_analysis = get_config(f"{self.config_section}.incremental_analysis", True)
        self.trend_analysis_enabled = get_config(f"{self.config_section}.trend_analysis_enabled", True)
        
        # Quality thresholds
        self.min_quality_threshold = get_config("analysis.quality_threshold", 0.7)
        self.security_threshold = get_config("analysis.security_threshold", 0.9)
        self.auto_fix_threshold = get_config("analysis.auto_fix_threshold", 0.8)
    
    def _setup_error_recovery(self):
        """Setup error recovery configurations"""
        self.error_handler.register_recovery_config(
            "codebase_scan",
            RecoveryAction(
                strategy=RecoveryStrategy.RETRY,
                max_retries=2,
                retry_delay=5.0,
                fallback_result={"partial_scan": True}
            )
        )
        
        self.error_handler.register_recovery_config(
            "improvement_generation",
            RecoveryAction(
                strategy=RecoveryStrategy.FALLBACK,
                max_retries=1,
                fallback_result={"improvement_suggestions": ["Manual review recommended"]}
            )
        )
        
        self.error_handler.register_recovery_config(
            "file_analysis",
            RecoveryAction(
                strategy=RecoveryStrategy.GRACEFUL_DEGRADATION,
                max_retries=2,
                retry_delay=1.0,
                fallback_result={"analysis": "degraded", "basic_metrics": True}
            )
        )
    
    @with_async_error_handling(operation_name="start_autonomous_improvement")
    async def start(self, paths: List[str]) -> Dict[str, Any]:
        """Start enhanced autonomous code improvement monitoring"""
        if not self.enabled:
            logger.warning(f"Agent {self.agent_name} is disabled")
            return {"status": "disabled", "reason": "Agent disabled in configuration"}
        
        self.monitored_paths = set(paths)
        self.running = True
        
        logger.info(f"Starting enhanced autonomous code monitoring for {len(paths)} paths")
        
        # Validate paths
        valid_paths = [p for p in paths if Path(p).exists()]
        if len(valid_paths) != len(paths):
            logger.warning(f"Some paths don't exist: {set(paths) - set(valid_paths)}")
        
        # Initial comprehensive scan
        await self._comprehensive_scan()
        
        # Start continuous monitoring
        self._scan_task = asyncio.create_task(self._continuous_monitoring())
        self._improvement_task = asyncio.create_task(self._continuous_improvement())
        
        return {
            "status": "started",
            "monitored_paths": valid_paths,
            "scan_interval": self.scan_interval,
            "initial_metrics": self._get_summary_metrics(),
            "configuration": {
                "incremental_analysis": self.incremental_analysis,
                "auto_approve_threshold": self.auto_approve_threshold,
                "max_concurrent_improvements": self.max_concurrent_improvements
            }
        }
    
    @with_async_error_handling(operation_name="stop_autonomous_improvement")
    async def stop(self) -> Dict[str, Any]:
        """Stop enhanced code improvement monitoring"""
        self.running = False
        
        # Cancel tasks
        if self._scan_task:
            self._scan_task.cancel()
        if self._improvement_task:
            self._improvement_task.cancel()
        
        # Save state
        await self._save_state()
        
        # Generate final report
        uptime = datetime.now() - self.performance_metrics["uptime_start"]
        
        logger.info("Enhanced autonomous code monitoring stopped")
        
        return {
            "status": "stopped",
            "uptime": str(uptime),
            "final_metrics": self.performance_metrics,
            "tasks_in_queue": len([t for t in self.improvement_tasks.values() if t.status == "pending"]),
            "cache_stats": self.cache.get_cache_stats()
        }
    
    async def _continuous_monitoring(self):
        """Enhanced continuous monitoring with intelligent scanning"""
        while self.running:
            try:
                if self.incremental_analysis:
                    await self._incremental_scan()
                else:
                    await self._comprehensive_scan()
                
                await asyncio.sleep(self.scan_interval)
                
            except Exception as e:
                logger.error(f"Error in continuous monitoring: {e}")
                # Use exponential backoff on errors
                await asyncio.sleep(min(300, self.scan_interval * 2))
    
    async def _continuous_improvement(self):
        """Continuous improvement task processing"""
        while self.running:
            try:
                await self._process_improvement_queue()
                await asyncio.sleep(60)  # Process queue every minute
                
            except Exception as e:
                logger.error(f"Error in continuous improvement: {e}")
                await asyncio.sleep(120)
    
    @with_async_error_handling(operation_name="comprehensive_scan")
    async def _comprehensive_scan(self):
        """Perform comprehensive codebase scan"""
        logger.info("Starting comprehensive codebase scan...")
        
        code_files = []
        for path in self.monitored_paths:
            code_files.extend(self._find_code_files(path))
        
        logger.info(f"Found {len(code_files)} code files to analyze")
        
        # Analyze files in batches for better performance
        batch_size = get_config("system.batch_size", 10)
        for i in range(0, len(code_files), batch_size):
            batch = code_files[i:i+batch_size]
            await self._analyze_file_batch(batch)
            
            # Small delay between batches to prevent overload
            if self.running:
                await asyncio.sleep(0.1)
        
        logger.info("Comprehensive codebase scan completed")
    
    async def _incremental_scan(self):
        """Perform incremental scan of modified files"""
        logger.debug("Starting incremental scan...")
        
        modified_files = []
        for path in self.monitored_paths:
            modified_files.extend(self._find_modified_files(path))
        
        if modified_files:
            logger.info(f"Found {len(modified_files)} modified files")
            await self._analyze_file_batch(modified_files)
        else:
            logger.debug("No modified files found")
    
    def _find_modified_files(self, path: str) -> List[str]:
        """Find files modified since last scan"""
        modified_files = []
        base_path = Path(path)
        
        if not base_path.exists():
            return modified_files
        
        # Get last scan time
        last_scan = datetime.now() - timedelta(seconds=self.scan_interval * 2)
        
        # Find modified files
        for file_path in self._find_code_files(path):
            try:
                file_stat = Path(file_path).stat()
                modified_time = datetime.fromtimestamp(file_stat.st_mtime)
                
                if modified_time > last_scan:
                    modified_files.append(file_path)
                    
            except Exception as e:
                logger.warning(f"Error checking modification time for {file_path}: {e}")
        
        return modified_files
    
    def _find_code_files(self, path: str) -> List[str]:
        """Find code files in path with extension filtering"""
        code_files = []
        base_path = Path(path)
        
        if not base_path.exists():
            return code_files
        
        # Get supported extensions from config
        supported_extensions = get_config("security.allowed_file_extensions", [".py", ".js", ".ts", ".java"])
        
        if base_path.is_file():
            if base_path.suffix in supported_extensions:
                code_files.append(str(base_path))
        else:
            # Recursively find files
            for ext in supported_extensions:
                code_files.extend([str(p) for p in base_path.rglob(f"*{ext}")])
        
        return code_files
    
    async def _analyze_file_batch(self, file_paths: List[str]):
        """Analyze a batch of files concurrently"""
        try:
            # Use the enhanced agent for batch analysis
            results = await self.code_agent.batch_analyze(file_paths, "full")
            
            # Process results
            for result in results:
                await self._process_analysis_result(result)
                self.performance_metrics["files_analyzed"] += 1
            
        except Exception as e:
            logger.error(f"Error in batch analysis: {e}")
            # Process files individually as fallback
            for file_path in file_paths:
                try:
                    result = await self.code_agent.analyze_file(file_path)
                    await self._process_analysis_result(result)
                except Exception as file_error:
                    logger.error(f"Error analyzing {file_path}: {file_error}")
    
    async def _process_analysis_result(self, result: AnalysisResult):
        """Process individual analysis result"""
        if result.errors:
            logger.warning(f"Analysis had errors for {result.file_path}: {result.errors}")
            return
        
        # Create or update metrics
        metrics = self._create_enhanced_metrics(result)
        self.code_metrics[result.file_path] = metrics
        
        # Generate improvement tasks if needed
        if metrics.needs_improvement():
            await self._generate_improvement_tasks(result, metrics)
        
        # Update performance metrics
        if result.cache_hit:
            self.performance_metrics["cache_hit_rate"] = (
                (self.performance_metrics["cache_hit_rate"] * (self.performance_metrics["files_analyzed"] - 1) + 1) /
                self.performance_metrics["files_analyzed"]
            )
    
    def _create_enhanced_metrics(self, result: AnalysisResult) -> EnhancedCodeMetrics:
        """Create enhanced metrics from analysis result"""
        analysis = result.result
        
        # Extract scores with defaults
        metrics_data = analysis.get("metrics", {})
        complexity = analysis.get("complexity", {}).get("cyclomatic_complexity", 1)
        
        # Calculate overall score
        overall_score = self._calculate_overall_score(analysis)
        
        # Create enhanced metrics
        metrics = EnhancedCodeMetrics(
            file_path=result.file_path,
            lines_of_code=metrics_data.get("lines", 0),
            complexity=complexity,
            solid_scores={},  # Would be filled by detailed analysis
            security_score=1.0 - (len(analysis.get("security_issues", [])) * 0.1),
            performance_score=1.0 - (len(analysis.get("performance_issues", [])) * 0.1),
            documentation_score=0.8,  # Placeholder
            test_coverage=0.0,  # Would be calculated separately
            overall_score=overall_score,
            issues=analysis.get("issues", []),
            cached_analysis=result.cached,
            language=self.code_agent._detect_language(result.file_path)
        )
        
        # Add to history if we have previous metrics
        if result.file_path in self.code_metrics:
            previous_metrics = self.code_metrics[result.file_path]
            metrics.analysis_history = previous_metrics.analysis_history.copy()
        
        metrics.add_analysis_point(overall_score)
        
        return metrics
    
    def _calculate_overall_score(self, analysis: Dict[str, Any]) -> float:
        """Calculate overall code quality score"""
        # Base score
        score = 1.0
        
        # Deduct for issues
        security_issues = len(analysis.get("security_issues", []))
        performance_issues = len(analysis.get("performance_issues", []))
        general_issues = len(analysis.get("issues", []))
        
        score -= security_issues * 0.15  # Security issues are weighted heavily
        score -= performance_issues * 0.10
        score -= general_issues * 0.05
        
        # Complexity penalty
        complexity = analysis.get("complexity", {}).get("cyclomatic_complexity", 1)
        if complexity > 10:
            score -= (complexity - 10) * 0.02
        
        return max(0.0, min(1.0, score))
    
    async def _generate_improvement_tasks(self, result: AnalysisResult, metrics: EnhancedCodeMetrics):
        """Generate improvement tasks based on analysis"""
        analysis = result.result
        
        # Security improvements
        security_issues = analysis.get("security_issues", [])
        for issue in security_issues:
            task = self._create_improvement_task(
                file_path=result.file_path,
                improvement_type="security",
                priority="critical" if issue.get("severity") == "critical" else "high",
                description=f"Fix security issue: {issue.get('issue', 'Unknown security issue')}",
                current_score=metrics.security_score,
                target_score=min(1.0, metrics.security_score + 0.2),
                suggestions=[issue.get("recommendation", "Review and fix security issue")],
                analysis_result=result
            )
            self.improvement_tasks[task.task_id] = task
            self.performance_metrics["improvements_suggested"] += 1
        
        # Performance improvements
        performance_issues = analysis.get("performance_issues", [])
        for issue in performance_issues:
            task = self._create_improvement_task(
                file_path=result.file_path,
                improvement_type="optimization",
                priority="medium",
                description=f"Optimize performance: {issue.get('issue', 'Performance optimization')}",
                current_score=metrics.performance_score,
                target_score=min(1.0, metrics.performance_score + 0.15),
                suggestions=[issue.get("recommendation", "Review and optimize performance")],
                analysis_result=result
            )
            self.improvement_tasks[task.task_id] = task
            self.performance_metrics["improvements_suggested"] += 1
        
        # General code quality improvements
        if metrics.overall_score < self.min_quality_threshold:
            task = self._create_improvement_task(
                file_path=result.file_path,
                improvement_type="refactor",
                priority="medium",
                description="Improve overall code quality",
                current_score=metrics.overall_score,
                target_score=self.min_quality_threshold,
                suggestions=self.code_agent.get_suggestions(result),
                analysis_result=result
            )
            self.improvement_tasks[task.task_id] = task
            self.performance_metrics["improvements_suggested"] += 1
    
    def _create_improvement_task(self, **kwargs) -> EnhancedCodeImprovementTask:
        """Create an improvement task with unique ID"""
        file_path = kwargs["file_path"]
        improvement_type = kwargs["improvement_type"]
        
        # Generate unique task ID
        task_id = hashlib.md5(
            f"{file_path}:{improvement_type}:{datetime.now().isoformat()}".encode()
        ).hexdigest()[:16]
        
        # Estimate effort
        current_score = kwargs.get("current_score", 0.5)
        target_score = kwargs.get("target_score", 0.8)
        score_gap = target_score - current_score
        
        if score_gap < 0.1:
            effort = "low"
        elif score_gap < 0.3:
            effort = "medium"
        else:
            effort = "high"
        
        return EnhancedCodeImprovementTask(
            task_id=task_id,
            estimated_effort=effort,
            **kwargs
        )
    
    async def _process_improvement_queue(self):
        """Process pending improvement tasks"""
        pending_tasks = [
            task for task in self.improvement_tasks.values()
            if task.status == "pending"
        ]
        
        if not pending_tasks:
            return
        
        # Sort by priority and impact
        sorted_tasks = sorted(pending_tasks, key=self._task_priority_score, reverse=True)
        
        # Process up to max concurrent improvements
        active_tasks = [
            task for task in self.improvement_tasks.values()
            if task.status == "in_progress"
        ]
        
        available_slots = self.max_concurrent_improvements - len(active_tasks)
        tasks_to_process = sorted_tasks[:available_slots]
        
        for task in tasks_to_process:
            await self._process_improvement_task(task)
    
    def _task_priority_score(self, task: EnhancedCodeImprovementTask) -> float:
        """Calculate priority score for task sorting"""
        priority_scores = {
            "critical": 10,
            "high": 7,
            "medium": 5,
            "low": 2
        }
        
        effort_scores = {
            "low": 3,
            "medium": 2,
            "high": 1
        }
        
        # Higher score = higher priority
        score = priority_scores.get(task.priority, 1)
        score += effort_scores.get(task.estimated_effort, 1)
        
        # Boost score for files with declining trends
        if task.file_path in self.code_metrics:
            metrics = self.code_metrics[task.file_path]
            if metrics.trend_direction == "declining":
                score += 2
        
        return score
    
    async def _process_improvement_task(self, task: EnhancedCodeImprovementTask):
        """Process an individual improvement task"""
        logger.info(f"Processing improvement task: {task.task_id} ({task.improvement_type})")
        
        task.status = "in_progress"
        
        try:
            # For now, simulate processing
            # In a real implementation, this would apply actual improvements
            await asyncio.sleep(1)  # Simulate processing time
            
            # Auto-approve if score meets threshold
            if task.current_score >= self.auto_approve_threshold:
                task.status = "completed"
                self.performance_metrics["improvements_applied"] += 1
                logger.info(f"Auto-approved and completed task: {task.task_id}")
            else:
                task.status = "approved"  # Would need manual review
                logger.info(f"Task approved for manual review: {task.task_id}")
            
            # Record in history
            self.improvement_history.append({
                "timestamp": datetime.now().isoformat(),
                "task_id": task.task_id,
                "file_path": task.file_path,
                "improvement_type": task.improvement_type,
                "status": task.status,
                "impact": task.estimated_impact
            })
            
        except Exception as e:
            logger.error(f"Error processing improvement task {task.task_id}: {e}")
            task.status = "rejected"
            task.retry_count += 1
            task.last_retry = datetime.now()
            
            # Retry logic
            if task.retry_count < 3:
                task.status = "pending"  # Retry later
    
    def _get_summary_metrics(self) -> Dict[str, Any]:
        """Get summary metrics for the system"""
        total_files = len(self.code_metrics)
        if total_files == 0:
            return {"total_files": 0}
        
        # Calculate aggregate scores
        total_score = sum(m.overall_score for m in self.code_metrics.values())
        avg_score = total_score / total_files
        
        # Count files by quality
        high_quality = len([m for m in self.code_metrics.values() if m.overall_score >= 0.8])
        medium_quality = len([m for m in self.code_metrics.values() if 0.6 <= m.overall_score < 0.8])
        low_quality = len([m for m in self.code_metrics.values() if m.overall_score < 0.6])
        
        # Task statistics
        task_counts = {}
        for status in ["pending", "approved", "in_progress", "completed", "rejected"]:
            task_counts[status] = len([t for t in self.improvement_tasks.values() if t.status == status])
        
        return {
            "total_files": total_files,
            "average_quality_score": round(avg_score, 3),
            "quality_distribution": {
                "high_quality": high_quality,
                "medium_quality": medium_quality,  
                "low_quality": low_quality
            },
            "improvement_tasks": task_counts,
            "performance_metrics": self.performance_metrics
        }
    
    async def _save_state(self):
        """Save agent state to disk"""
        try:
            state_file = Path(get_config("system.state_dir", "/tmp")) / f"{self.agent_name}_state.json"
            
            state_data = {
                "metrics": {
                    path: {
                        "file_path": metrics.file_path,
                        "overall_score": metrics.overall_score,
                        "last_analyzed": metrics.last_analyzed.isoformat(),
                        "trend_direction": metrics.trend_direction,
                        "analysis_history": metrics.analysis_history
                    }
                    for path, metrics in self.code_metrics.items()
                },
                "improvement_tasks": {
                    task_id: task.to_dict()
                    for task_id, task in self.improvement_tasks.items()
                },
                "performance_metrics": self.performance_metrics,
                "timestamp": datetime.now().isoformat()
            }
            
            with open(state_file, 'w') as f:
                json.dump(state_data, f, indent=2, default=str)
            
            logger.info(f"Agent state saved to {state_file}")
            
        except Exception as e:
            logger.error(f"Error saving agent state: {e}")
    
    def get_agent_status(self) -> Dict[str, Any]:
        """Get comprehensive agent status"""
        cache_stats = self.cache.get_cache_stats()
        error_analytics = self.error_handler.get_error_analytics()
        
        return {
            "agent_name": self.agent_name,
            "enabled": self.enabled,
            "running": self.running,
            "monitored_paths": list(self.monitored_paths),
            "configuration": {
                "scan_interval": self.scan_interval,
                "auto_approve_threshold": self.auto_approve_threshold,
                "incremental_analysis": self.incremental_analysis,
                "max_concurrent_improvements": self.max_concurrent_improvements
            },
            "summary_metrics": self._get_summary_metrics(),
            "cache_stats": cache_stats,
            "error_analytics": error_analytics,
            "uptime": str(datetime.now() - self.performance_metrics["uptime_start"]) if self.running else "Not running"
        }
    
    def get_improvement_recommendations(self, top_n: int = 10) -> List[Dict[str, Any]]:
        """Get top improvement recommendations"""
        pending_tasks = [
            task for task in self.improvement_tasks.values()
            if task.status == "pending"
        ]
        
        # Sort by priority score
        sorted_tasks = sorted(pending_tasks, key=self._task_priority_score, reverse=True)
        
        recommendations = []
        for task in sorted_tasks[:top_n]:
            recommendations.append({
                "task_id": task.task_id,
                "file_path": task.file_path,
                "improvement_type": task.improvement_type,
                "priority": task.priority,
                "description": task.description,
                "estimated_effort": task.estimated_effort,
                "estimated_impact": task.estimated_impact,
                "suggestions": task.suggestions,
                "current_score": task.current_score,
                "target_score": task.target_score
            })
        
        return recommendations


# Convenience function to create an enhanced autonomous improver
def create_enhanced_autonomous_improver(agent_name: str = "enhanced_autonomous_code_improver") -> EnhancedAutonomousCodeImprover:
    """Create and configure an enhanced autonomous code improver"""
    return EnhancedAutonomousCodeImprover(agent_name)