#!/usr/bin/env python3
"""
VSCode Copilot Tool Monitor Agent
Prevents "128 tools limit" errors through intelligent tool management
Fully SOLID-compliant architecture
"""

import asyncio
import json
import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Protocol, Set, Tuple
import numpy as np
from collections import Counter, deque
import hashlib


# ============= SOLID Principle: Dependency Inversion =============
# Define abstractions/interfaces that concrete classes will depend on

class IToolRegistry(Protocol):
    """Interface for tool registry operations"""
    def register_tool(self, tool: 'Tool', metadata: 'ToolMetadata') -> None: ...
    def get_tool(self, tool_id: str) -> Optional['Tool']: ...
    def get_all_tools(self) -> List['Tool']: ...
    def track_usage(self, tool_id: str, context: str) -> None: ...


class IToolSelector(Protocol):
    """Interface for tool selection strategies"""
    def select_tools(self, context: str, available_tools: List['Tool'], max_tools: int) -> List['Tool']: ...


class ICircuitBreaker(Protocol):
    """Interface for circuit breaker implementations"""
    def execute(self, tools: List['Tool'], request: str) -> 'ExecutionResult': ...
    def get_state(self) -> 'CircuitState': ...


class IMonitor(Protocol):
    """Interface for monitoring implementations"""
    def track_request(self, tools: List['Tool'], duration: float, success: bool) -> None: ...
    def get_metrics(self) -> Dict: ...
    def get_recommendations(self) -> List[str]: ...


class IPersistence(Protocol):
    """Interface for persistence operations"""
    def save(self, key: str, data: Dict) -> None: ...
    def load(self, key: str) -> Optional[Dict]: ...


# ============= SOLID Principle: Single Responsibility =============
# Each class has one reason to change

@dataclass
class Tool:
    """Represents a single tool with its properties"""
    id: str
    name: str
    category: str
    description: str
    priority: int = 5
    contexts: List[str] = field(default_factory=list)
    
    def __hash__(self):
        return hash(self.id)


@dataclass
class ToolMetadata:
    """Metadata for a tool"""
    added_date: datetime
    last_used: Optional[datetime] = None
    usage_count: int = 0
    success_rate: float = 1.0
    avg_execution_time: float = 0.0
    contexts: List[str] = field(default_factory=list)


class CircuitState(Enum):
    """Circuit breaker states"""
    CLOSED = "closed"  # Normal operation
    OPEN = "open"      # Failing, use fallback
    HALF_OPEN = "half_open"  # Testing recovery


@dataclass
class ExecutionResult:
    """Result of tool execution"""
    success: bool
    tools_used: List[Tool]
    response: str
    duration: float
    error: Optional[str] = None


# ============= SOLID Principle: Open/Closed =============
# Open for extension, closed for modification

class BaseToolSelector(ABC):
    """Abstract base for tool selection strategies"""
    
    @abstractmethod
    def select_tools(self, context: str, available_tools: List[Tool], max_tools: int) -> List[Tool]:
        """Select tools based on strategy"""
        pass


class PriorityBasedSelector(BaseToolSelector):
    """Selects tools based on priority"""
    
    def select_tools(self, context: str, available_tools: List[Tool], max_tools: int) -> List[Tool]:
        sorted_tools = sorted(available_tools, key=lambda t: t.priority, reverse=True)
        return sorted_tools[:max_tools]


class ContextAwareSelector(BaseToolSelector):
    """Selects tools based on context matching"""
    
    def __init__(self, usage_tracker: Optional['UsageTracker'] = None):
        self.usage_tracker = usage_tracker
    
    def select_tools(self, context: str, available_tools: List[Tool], max_tools: int) -> List[Tool]:
        context_words = set(context.lower().split())
        scored_tools = []
        
        for tool in available_tools:
            score = 0
            
            # Check context match
            tool_contexts = set(' '.join(tool.contexts).lower().split())
            context_overlap = len(context_words.intersection(tool_contexts))
            score += context_overlap * 10
            
            # Add priority
            score += tool.priority
            
            # Add usage frequency if available
            if self.usage_tracker:
                usage_score = self.usage_tracker.get_usage_score(tool.id)
                score += usage_score * 5
            
            scored_tools.append((tool, score))
        
        scored_tools.sort(key=lambda x: x[1], reverse=True)
        return [tool for tool, _ in scored_tools[:max_tools]]


class IntelligentSelector(BaseToolSelector):
    """Advanced ML-based tool selection"""
    
    def __init__(self):
        self.embeddings_cache = {}
        self.context_history = deque(maxlen=100)
    
    def _get_embedding(self, text: str) -> np.ndarray:
        """Generate simple embedding (replace with real embeddings in production)"""
        # Simple hash-based embedding for demonstration
        hash_val = hashlib.md5(text.encode()).hexdigest()
        embedding = np.array([int(hash_val[i:i+2], 16) / 255.0 for i in range(0, 32, 2)])
        return embedding
    
    def _cosine_similarity(self, a: np.ndarray, b: np.ndarray) -> float:
        """Calculate cosine similarity between vectors"""
        dot_product = np.dot(a, b)
        norm_a = np.linalg.norm(a)
        norm_b = np.linalg.norm(b)
        
        if norm_a == 0 or norm_b == 0:
            return 0.0
        
        return dot_product / (norm_a * norm_b)
    
    def select_tools(self, context: str, available_tools: List[Tool], max_tools: int) -> List[Tool]:
        context_embedding = self._get_embedding(context)
        self.context_history.append(context)
        
        scored_tools = []
        for tool in available_tools:
            tool_text = f"{tool.name} {tool.description} {' '.join(tool.contexts)}"
            tool_embedding = self.embeddings_cache.get(tool.id)
            
            if tool_embedding is None:
                tool_embedding = self._get_embedding(tool_text)
                self.embeddings_cache[tool.id] = tool_embedding
            
            similarity = self._cosine_similarity(context_embedding, tool_embedding)
            score = similarity * 100 + tool.priority * 10
            
            scored_tools.append((tool, score))
        
        scored_tools.sort(key=lambda x: x[1], reverse=True)
        return [tool for tool, _ in scored_tools[:max_tools]]


# ============= SOLID Principle: Liskov Substitution =============
# Derived classes must be substitutable for their base classes

class ToolRegistry:
    """Concrete implementation of tool registry"""
    
    def __init__(self, persistence: Optional[IPersistence] = None):
        self.tools: Dict[str, Tool] = {}
        self.metadata: Dict[str, ToolMetadata] = {}
        self.usage_stats: Dict[str, Counter] = {}
        self.persistence = persistence
        self._load_state()
    
    def _load_state(self):
        """Load persisted state if available"""
        if self.persistence:
            state = self.persistence.load("tool_registry")
            if state:
                # Restore tools and metadata from persisted state
                pass
    
    def register_tool(self, tool: Tool, metadata: Optional[ToolMetadata] = None) -> None:
        """Register a new tool"""
        self.tools[tool.id] = tool
        self.metadata[tool.id] = metadata or ToolMetadata(added_date=datetime.now())
        
        if self.persistence:
            self._persist_state()
    
    def get_tool(self, tool_id: str) -> Optional[Tool]:
        """Get a tool by ID"""
        return self.tools.get(tool_id)
    
    def get_all_tools(self) -> List[Tool]:
        """Get all registered tools"""
        return list(self.tools.values())
    
    def track_usage(self, tool_id: str, context: str) -> None:
        """Track tool usage"""
        if tool_id not in self.usage_stats:
            self.usage_stats[tool_id] = Counter()
        
        self.usage_stats[tool_id][context] += 1
        
        if tool_id in self.metadata:
            self.metadata[tool_id].usage_count += 1
            self.metadata[tool_id].last_used = datetime.now()
    
    def _persist_state(self):
        """Persist current state"""
        if self.persistence:
            state = {
                "tools": {tid: vars(tool) for tid, tool in self.tools.items()},
                "metadata": {tid: vars(meta) for tid, meta in self.metadata.items()},
                "usage_stats": {tid: dict(stats) for tid, stats in self.usage_stats.items()}
            }
            self.persistence.save("tool_registry", state)


class UsageTracker:
    """Tracks and analyzes tool usage patterns"""
    
    def __init__(self):
        self.usage_history: Dict[str, List[Tuple[datetime, str]]] = {}
        self.performance_metrics: Dict[str, List[float]] = {}
    
    def track_usage(self, tool_id: str, context: str, duration: float, success: bool):
        """Track tool usage event"""
        if tool_id not in self.usage_history:
            self.usage_history[tool_id] = []
            self.performance_metrics[tool_id] = []
        
        self.usage_history[tool_id].append((datetime.now(), context))
        self.performance_metrics[tool_id].append(duration if success else -1)
    
    def get_usage_score(self, tool_id: str) -> float:
        """Calculate usage score for a tool"""
        if tool_id not in self.usage_history:
            return 0.0
        
        # Recent usage weighted higher
        now = datetime.now()
        score = 0.0
        
        for timestamp, _ in self.usage_history[tool_id]:
            age = (now - timestamp).total_seconds() / 3600  # Hours
            if age < 24:
                score += 10
            elif age < 168:  # 1 week
                score += 5
            else:
                score += 1
        
        # Factor in performance
        if tool_id in self.performance_metrics:
            valid_times = [t for t in self.performance_metrics[tool_id] if t >= 0]
            if valid_times:
                avg_time = sum(valid_times) / len(valid_times)
                if avg_time < 1.0:
                    score *= 1.5
                elif avg_time > 5.0:
                    score *= 0.5
        
        return score


# ============= SOLID Principle: Interface Segregation =============
# Many specific interfaces instead of one general interface

class CircuitBreaker:
    """Circuit breaker for tool overload protection"""
    
    def __init__(self, threshold: int = 128, fallback_limit: int = 100, 
                 recovery_timeout: int = 60):
        self.threshold = threshold
        self.fallback_limit = fallback_limit
        self.recovery_timeout = recovery_timeout
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.last_failure_time = None
        self.success_count = 0
        self.logger = logging.getLogger(__name__)
    
    def execute(self, tools: List[Tool], request: str) -> ExecutionResult:
        """Execute request with circuit breaker protection"""
        start_time = time.time()
        
        # Check if we should attempt recovery
        if self.state == CircuitState.OPEN:
            if self._should_attempt_reset():
                self.state = CircuitState.HALF_OPEN
                self.logger.info("Circuit breaker entering HALF_OPEN state")
            else:
                return self._fallback_execution(tools, request, start_time)
        
        # Check tool count
        if len(tools) > self.threshold:
            self._record_failure()
            return self._fallback_execution(tools, request, start_time)
        
        # Attempt normal execution
        try:
            result = self._normal_execution(tools, request)
            
            if self.state == CircuitState.HALF_OPEN:
                self._record_success()
            
            duration = time.time() - start_time
            return ExecutionResult(
                success=True,
                tools_used=tools,
                response=result,
                duration=duration
            )
            
        except Exception as e:
            self._record_failure()
            duration = time.time() - start_time
            return ExecutionResult(
                success=False,
                tools_used=tools[:self.fallback_limit],
                response="Fallback response due to error",
                duration=duration,
                error=str(e)
            )
    
    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to attempt reset"""
        if self.last_failure_time is None:
            return True
        
        elapsed = (datetime.now() - self.last_failure_time).total_seconds()
        return elapsed >= self.recovery_timeout
    
    def _record_failure(self):
        """Record a failure event"""
        self.failure_count += 1
        self.last_failure_time = datetime.now()
        
        if self.failure_count >= 3:
            self.state = CircuitState.OPEN
            self.logger.warning(f"Circuit breaker OPEN after {self.failure_count} failures")
    
    def _record_success(self):
        """Record a success event"""
        self.success_count += 1
        
        if self.state == CircuitState.HALF_OPEN and self.success_count >= 3:
            self.state = CircuitState.CLOSED
            self.failure_count = 0
            self.success_count = 0
            self.logger.info("Circuit breaker CLOSED after successful recovery")
    
    def _normal_execution(self, tools: List[Tool], request: str) -> str:
        """Simulate normal execution with all tools"""
        # In production, this would call the actual VSCode Copilot API
        return f"Executed with {len(tools)} tools"
    
    def _fallback_execution(self, tools: List[Tool], request: str, start_time: float) -> ExecutionResult:
        """Execute with reduced tool set"""
        limited_tools = tools[:self.fallback_limit]
        self.logger.info(f"Fallback execution with {len(limited_tools)} tools (limit: {self.fallback_limit})")
        
        duration = time.time() - start_time
        return ExecutionResult(
            success=True,
            tools_used=limited_tools,
            response=f"Fallback execution with {len(limited_tools)} tools",
            duration=duration,
            error="Tool limit exceeded - using fallback"
        )
    
    def get_state(self) -> CircuitState:
        """Get current circuit breaker state"""
        return self.state


class Monitor:
    """Monitoring and observability for tool operations"""
    
    def __init__(self):
        self.metrics = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'tool_counts': [],
            'durations': [],
            'errors': Counter(),
            'circuit_breaker_trips': 0
        }
        self.recent_requests = deque(maxlen=100)
    
    def track_request(self, tools: List[Tool], duration: float, success: bool, error: Optional[str] = None):
        """Track a request"""
        self.metrics['total_requests'] += 1
        
        if success:
            self.metrics['successful_requests'] += 1
        else:
            self.metrics['failed_requests'] += 1
            if error:
                self.metrics['errors'][error] += 1
        
        self.metrics['tool_counts'].append(len(tools))
        self.metrics['durations'].append(duration)
        
        self.recent_requests.append({
            'timestamp': datetime.now(),
            'tool_count': len(tools),
            'duration': duration,
            'success': success,
            'error': error
        })
    
    def get_metrics(self) -> Dict:
        """Get current metrics"""
        if self.metrics['tool_counts']:
            avg_tools = sum(self.metrics['tool_counts']) / len(self.metrics['tool_counts'])
            max_tools = max(self.metrics['tool_counts'])
            min_tools = min(self.metrics['tool_counts'])
        else:
            avg_tools = max_tools = min_tools = 0
        
        if self.metrics['durations']:
            avg_duration = sum(self.metrics['durations']) / len(self.metrics['durations'])
        else:
            avg_duration = 0
        
        success_rate = (
            self.metrics['successful_requests'] / self.metrics['total_requests']
            if self.metrics['total_requests'] > 0 else 0
        )
        
        return {
            'total_requests': self.metrics['total_requests'],
            'success_rate': success_rate,
            'avg_tool_count': avg_tools,
            'max_tool_count': max_tools,
            'min_tool_count': min_tools,
            'avg_duration': avg_duration,
            'top_errors': self.metrics['errors'].most_common(5),
            'circuit_breaker_trips': self.metrics['circuit_breaker_trips']
        }
    
    def get_recommendations(self) -> List[str]:
        """Generate recommendations based on metrics"""
        recommendations = []
        metrics = self.get_metrics()
        
        if metrics['avg_tool_count'] > 100:
            recommendations.append(
                f"High average tool count ({metrics['avg_tool_count']:.1f}). "
                "Consider implementing more aggressive tool filtering."
            )
        
        if metrics['max_tool_count'] > 120:
            recommendations.append(
                f"Maximum tool count ({metrics['max_tool_count']}) approaching limit. "
                "Implement preventive batching."
            )
        
        if metrics['success_rate'] < 0.95:
            recommendations.append(
                f"Success rate ({metrics['success_rate']:.2%}) below target. "
                "Review error patterns and adjust circuit breaker settings."
            )
        
        if metrics['avg_duration'] > 2.0:
            recommendations.append(
                f"High average duration ({metrics['avg_duration']:.2f}s). "
                "Consider caching tool selections or optimizing selector algorithm."
            )
        
        if self.metrics['errors'].get('Tool limit exceeded', 0) > 10:
            recommendations.append(
                "Frequent tool limit errors detected. "
                "Reduce default tool selection threshold."
            )
        
        return recommendations


class FilePersistence:
    """File-based persistence implementation"""
    
    def __init__(self, base_path: Path):
        self.base_path = base_path
        self.base_path.mkdir(parents=True, exist_ok=True)
    
    def save(self, key: str, data: Dict) -> None:
        """Save data to file"""
        file_path = self.base_path / f"{key}.json"
        
        # Convert datetime objects to strings
        def serialize(obj):
            if isinstance(obj, datetime):
                return obj.isoformat()
            return obj
        
        with open(file_path, 'w') as f:
            json.dump(data, f, default=serialize, indent=2)
    
    def load(self, key: str) -> Optional[Dict]:
        """Load data from file"""
        file_path = self.base_path / f"{key}.json"
        
        if not file_path.exists():
            return None
        
        try:
            with open(file_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            logging.error(f"Failed to load {key}: {e}")
            return None


# ============= Main Agent Class =============

class VSCodeCopilotToolMonitor:
    """
    Main agent for monitoring and managing VSCode Copilot tools
    Orchestrates all components following SOLID principles
    """
    
    def __init__(self, config_path: Optional[Path] = None):
        self.base_dir = Path("/Users/nguythe/AiCan_2.0")
        self.data_dir = self.base_dir / "data" / "vscode_monitor"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize persistence
        self.persistence = FilePersistence(self.data_dir)
        
        # Initialize components (Dependency Injection)
        self.registry = ToolRegistry(self.persistence)
        self.usage_tracker = UsageTracker()
        
        # Initialize selectors
        self.selectors = {
            'priority': PriorityBasedSelector(),
            'context': ContextAwareSelector(self.usage_tracker),
            'intelligent': IntelligentSelector()
        }
        self.active_selector = 'intelligent'
        
        # Initialize circuit breaker and monitor
        self.circuit_breaker = CircuitBreaker()
        self.monitor = Monitor()
        
        # Configuration
        self.config = self._load_config(config_path)
        self.max_tools = self.config.get('max_tools', 100)
        self.warning_threshold = self.config.get('warning_threshold', 90)
        
        # Logging
        self._setup_logging()
        
        # State
        self.running = False
        self.monitor_task = None
    
    def _load_config(self, config_path: Optional[Path]) -> Dict:
        """Load configuration"""
        default_config = {
            'max_tools': 100,
            'warning_threshold': 90,
            'monitor_interval': 30,
            'selector': 'intelligent',
            'circuit_breaker': {
                'threshold': 128,
                'fallback_limit': 100,
                'recovery_timeout': 60
            }
        }
        
        if config_path and config_path.exists():
            try:
                with open(config_path, 'r') as f:
                    user_config = json.load(f)
                    default_config.update(user_config)
            except Exception as e:
                logging.error(f"Failed to load config: {e}")
        
        return default_config
    
    def _setup_logging(self):
        """Setup logging configuration"""
        log_file = self.data_dir / "vscode_monitor.log"
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    async def start(self):
        """Start the monitoring agent"""
        self.running = True
        self.logger.info("VSCode Copilot Tool Monitor started")
        
        # Load initial tools
        await self._load_initial_tools()
        
        # Start monitoring loop
        self.monitor_task = asyncio.create_task(self._monitor_loop())
        
        # Start dashboard
        asyncio.create_task(self._run_dashboard())
    
    async def stop(self):
        """Stop the monitoring agent"""
        self.running = False
        
        if self.monitor_task:
            self.monitor_task.cancel()
            try:
                await self.monitor_task
            except asyncio.CancelledError:
                pass
        
        # Save final state
        self._save_state()
        
        self.logger.info("VSCode Copilot Tool Monitor stopped")
    
    async def _load_initial_tools(self):
        """Load initial tool set"""
        # In production, this would scan VSCode extensions
        # For now, create sample tools
        
        categories = ['file', 'web', 'database', 'api', 'git', 'debug', 'test']
        
        for i in range(150):  # Create 150 tools to simulate real scenario
            tool = Tool(
                id=f"tool_{i}",
                name=f"Tool {i}",
                category=categories[i % len(categories)],
                description=f"Description for tool {i}",
                priority=5 + (i % 5),
                contexts=[categories[i % len(categories)], "general"]
            )
            
            self.registry.register_tool(tool)
        
        self.logger.info(f"Loaded {len(self.registry.get_all_tools())} tools")
    
    async def _monitor_loop(self):
        """Main monitoring loop"""
        while self.running:
            try:
                # Simulate processing requests
                await self._process_sample_request()
                
                # Check metrics and generate alerts
                metrics = self.monitor.get_metrics()
                
                if metrics['avg_tool_count'] > self.warning_threshold:
                    self.logger.warning(
                        f"Tool count approaching limit: {metrics['avg_tool_count']:.1f} average"
                    )
                
                # Get and log recommendations
                recommendations = self.monitor.get_recommendations()
                if recommendations:
                    self.logger.info(f"Recommendations: {recommendations}")
                
                # Sleep before next iteration
                await asyncio.sleep(self.config['monitor_interval'])
                
            except Exception as e:
                self.logger.error(f"Error in monitor loop: {e}")
                await asyncio.sleep(5)
    
    async def _process_sample_request(self):
        """Process a sample request for testing"""
        # Simulate different contexts
        contexts = [
            "debug python code error",
            "connect to database and query",
            "create web API endpoint",
            "run unit tests",
            "git commit and push changes"
        ]
        
        import random
        context = random.choice(contexts)
        
        # Select tools
        all_tools = self.registry.get_all_tools()
        selector = self.selectors[self.active_selector]
        selected_tools = selector.select_tools(context, all_tools, self.max_tools)
        
        # Execute with circuit breaker
        result = self.circuit_breaker.execute(selected_tools, context)
        
        # Track metrics
        self.monitor.track_request(
            result.tools_used,
            result.duration,
            result.success,
            result.error
        )
        
        # Track usage
        for tool in result.tools_used:
            self.registry.track_usage(tool.id, context)
            self.usage_tracker.track_usage(
                tool.id, context, result.duration, result.success
            )
        
        self.logger.debug(
            f"Processed request: context='{context}', "
            f"tools={len(result.tools_used)}, success={result.success}"
        )
    
    async def _run_dashboard(self):
        """Run monitoring dashboard"""
        while self.running:
            try:
                # Generate dashboard output
                metrics = self.monitor.get_metrics()
                state = self.circuit_breaker.get_state()
                
                dashboard = f"""
╔══════════════════════════════════════════════════════════════════╗
║          VSCode Copilot Tool Monitor Dashboard                   ║
╠══════════════════════════════════════════════════════════════════╣
║ Circuit Breaker: {state.value:12} │ Tools Loaded: {len(self.registry.get_all_tools()):4}        ║
║ Total Requests:  {metrics['total_requests']:12} │ Success Rate: {metrics['success_rate']:.1%}        ║
║ Avg Tool Count:  {metrics['avg_tool_count']:12.1f} │ Max Tools:    {metrics['max_tool_count']:4}        ║
║ Avg Duration:    {metrics['avg_duration']:10.2f}s │ Warnings:     {len(self.monitor.get_recommendations()):4}        ║
╚══════════════════════════════════════════════════════════════════╝
"""
                
                # Save dashboard to file for external monitoring
                dashboard_file = self.data_dir / "dashboard.txt"
                with open(dashboard_file, 'w') as f:
                    f.write(dashboard)
                
                await asyncio.sleep(10)
                
            except Exception as e:
                self.logger.error(f"Dashboard error: {e}")
                await asyncio.sleep(30)
    
    def _save_state(self):
        """Save current state"""
        state = {
            'config': self.config,
            'metrics': self.monitor.get_metrics(),
            'circuit_breaker_state': self.circuit_breaker.get_state().value,
            'recommendations': self.monitor.get_recommendations()
        }
        
        self.persistence.save('monitor_state', state)
        self.logger.info("State saved successfully")
    
    async def handle_request(self, context: str) -> ExecutionResult:
        """
        Public API for handling tool selection requests
        This is what would be called by VSCode Copilot integration
        """
        start_time = time.time()
        
        try:
            # Get all available tools
            all_tools = self.registry.get_all_tools()
            
            # Select tools based on context
            selector = self.selectors[self.active_selector]
            selected_tools = selector.select_tools(context, all_tools, self.max_tools)
            
            self.logger.info(f"Selected {len(selected_tools)} tools for context: {context}")
            
            # Execute with circuit breaker protection
            result = self.circuit_breaker.execute(selected_tools, context)
            
            # Track metrics
            self.monitor.track_request(
                result.tools_used,
                result.duration,
                result.success,
                result.error
            )
            
            # Track usage
            for tool in result.tools_used:
                self.registry.track_usage(tool.id, context)
                self.usage_tracker.track_usage(
                    tool.id, context, result.duration, result.success
                )
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error handling request: {e}")
            duration = time.time() - start_time
            
            return ExecutionResult(
                success=False,
                tools_used=[],
                response="Error processing request",
                duration=duration,
                error=str(e)
            )


# ============= Entry Point =============

async def main():
    """Main entry point for the agent"""
    monitor = VSCodeCopilotToolMonitor()
    
    try:
        await monitor.start()
        
        # Keep running until interrupted
        while True:
            await asyncio.sleep(1)
            
    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        await monitor.stop()


if __name__ == "__main__":
    asyncio.run(main())