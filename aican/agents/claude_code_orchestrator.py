"""
Claude Code Orchestrator Agent - Multi-Instance Management System

This specialized agent manages multiple Claude Code instances for parallel development,
implementing conflict resolution, task distribution, and resource management.
"""

import asyncio
import json
import subprocess
import os
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Set, Tuple
from enum import Enum
from pathlib import Path
import uuid
import psutil
import signal

from aican.agents.base_specialized_agent import (
    BaseSpecializedAgent,
    AgentMessage,
    MessagePriority,
    AgentStatus
)
from aican.utils.logger import get_logger


class ClaudeInstanceStatus(Enum):
    """Status of individual Claude Code instances"""
    IDLE = "idle"
    BUSY = "busy"
    BLOCKED = "blocked"
    ERROR = "error"
    TERMINATED = "terminated"


class TaskType(Enum):
    """Types of tasks for distribution"""
    FRONTEND = "frontend"
    BACKEND = "backend"
    DATABASE = "database"
    TESTING = "testing"
    DOCUMENTATION = "documentation"
    REFACTORING = "refactoring"
    DEBUGGING = "debugging"
    ANALYSIS = "analysis"


class ClaudeCodeInstance:
    """Represents a single Claude Code instance"""
    
    def __init__(
        self,
        instance_id: str,
        working_directory: str,
        task_type: TaskType,
        tmux_session: Optional[str] = None,
        worktree_path: Optional[str] = None
    ):
        self.instance_id = instance_id
        self.working_directory = Path(working_directory)
        self.task_type = task_type
        self.tmux_session = tmux_session or f"claude-{instance_id}"
        self.worktree_path = worktree_path
        self.status = ClaudeInstanceStatus.IDLE
        self.current_task = None
        self.assigned_files: Set[str] = set()
        self.process_pid = None
        self.started_at = datetime.utcnow()
        self.last_activity = datetime.utcnow()
        self.completed_tasks = 0
        self.failed_tasks = 0
        self.resource_usage = {"cpu": 0.0, "memory": 0.0}


class ConflictResolver:
    """Manages file-level conflict resolution between Claude instances"""
    
    def __init__(self):
        self.file_locks: Dict[str, str] = {}  # file_path -> instance_id
        self.dependency_graph: Dict[str, Set[str]] = {}  # file -> dependent_files
        self.modification_history: List[Dict[str, Any]] = []
    
    def acquire_lock(self, instance_id: str, file_paths: List[str]) -> Tuple[bool, List[str]]:
        """Try to acquire locks for multiple files"""
        conflicts = []
        acquired = []
        
        for file_path in file_paths:
            if file_path in self.file_locks:
                if self.file_locks[file_path] != instance_id:
                    conflicts.append(file_path)
            else:
                self.file_locks[file_path] = instance_id
                acquired.append(file_path)
        
        # Rollback if any conflicts
        if conflicts:
            for file_path in acquired:
                del self.file_locks[file_path]
            return False, conflicts
        
        return True, []
    
    def release_lock(self, instance_id: str, file_paths: List[str]) -> None:
        """Release locks held by an instance"""
        for file_path in file_paths:
            if self.file_locks.get(file_path) == instance_id:
                del self.file_locks[file_path]
    
    def check_dependencies(self, file_path: str, target_files: List[str]) -> bool:
        """Check if modifying file_path would conflict with target_files"""
        dependencies = self.dependency_graph.get(file_path, set())
        target_set = set(target_files)
        return bool(dependencies.intersection(target_set))


class GitWorktreeManager:
    """Manages Git worktrees for parallel development"""
    
    def __init__(self, base_repo: Path):
        self.base_repo = base_repo
        self.worktrees: Dict[str, Path] = {}
        self.logger = get_logger(self.__class__.__name__)
    
    async def create_worktree(self, branch_name: str, base_branch: str = "main") -> Optional[Path]:
        """Create a new Git worktree for isolated development"""
        try:
            worktree_path = self.base_repo.parent / f"worktree-{branch_name}"
            
            # Create branch and worktree
            cmd = f"cd {self.base_repo} && git worktree add -b {branch_name} {worktree_path} {base_branch}"
            process = await asyncio.create_subprocess_shell(
                cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                self.worktrees[branch_name] = worktree_path
                self.logger.info(f"Created worktree at {worktree_path} for branch {branch_name}")
                return worktree_path
            else:
                self.logger.error(f"Failed to create worktree: {stderr.decode()}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error creating worktree: {e}")
            return None
    
    async def remove_worktree(self, branch_name: str) -> bool:
        """Remove a Git worktree"""
        if branch_name not in self.worktrees:
            return False
        
        try:
            worktree_path = self.worktrees[branch_name]
            cmd = f"cd {self.base_repo} && git worktree remove {worktree_path}"
            
            process = await asyncio.create_subprocess_shell(
                cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            await process.communicate()
            
            del self.worktrees[branch_name]
            return process.returncode == 0
            
        except Exception as e:
            self.logger.error(f"Error removing worktree: {e}")
            return False


class ClaudeCodeOrchestratorAgent(BaseSpecializedAgent):
    """
    Specialized orchestrator for managing multiple Claude Code instances
    with conflict resolution, resource management, and parallel task distribution
    """
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize Claude Code Orchestrator"""
        super().__init__(config)
        self.agent_type = "ClaudeCodeOrchestrator"
        
        # Instance management
        self.instances: Dict[str, ClaudeCodeInstance] = {}
        self.max_instances = config.get("max_instances", 4)
        self.instance_queue: asyncio.Queue = asyncio.Queue()
        
        # Conflict resolution
        self.conflict_resolver = ConflictResolver()
        
        # Git worktree management
        self.worktree_manager = GitWorktreeManager(Path(config.get("base_repo", os.getcwd())))
        
        # Task distribution
        self.task_queue: asyncio.Queue = asyncio.Queue()
        self.task_routing: Dict[TaskType, List[str]] = {}  # task_type -> instance_ids
        
        # Resource management
        self.resource_monitor = None
        self.max_memory_per_instance = config.get("max_memory_mb", 512) * 1024 * 1024
        self.max_cpu_per_instance = config.get("max_cpu_percent", 25.0)
        
        # Tmux session management
        self.tmux_enabled = config.get("enable_tmux", True)
        self.tmux_base_session = config.get("tmux_session", "claude-orchestrator")
        
        # Metrics
        self.orchestration_metrics = {
            "total_instances": 0,
            "active_instances": 0,
            "tasks_completed": 0,
            "tasks_failed": 0,
            "conflicts_resolved": 0,
            "average_task_time": 0.0
        }
        
        # Background tasks
        self._background_tasks = []
        
        self.logger.info("Claude Code Orchestrator initialized")
    
    async def _agent_specific_init(self) -> None:
        """Initialize orchestrator-specific functionality"""
        # Register handlers
        self.register_handler("spawn_instance", self._handle_spawn_instance)
        self.register_handler("terminate_instance", self._handle_terminate_instance)
        self.register_handler("distribute_task", self._handle_distribute_task)
        self.register_handler("instance_status", self._handle_instance_status)
        self.register_handler("resolve_conflict", self._handle_resolve_conflict)
        
        # Setup tmux if enabled
        if self.tmux_enabled:
            await self._setup_tmux_session()
        
        # Start background tasks
        self._background_tasks.append(
            asyncio.create_task(self._monitor_instances())
        )
        self._background_tasks.append(
            asyncio.create_task(self._process_task_queue())
        )
        self._background_tasks.append(
            asyncio.create_task(self._monitor_resources())
        )
        
        self.logger.info("Claude Code Orchestrator initialization complete")
    
    async def spawn_instance(
        self,
        task_type: TaskType,
        working_directory: Optional[str] = None,
        use_worktree: bool = False
    ) -> Optional[ClaudeCodeInstance]:
        """Spawn a new Claude Code instance"""
        if len(self.instances) >= self.max_instances:
            self.logger.warning(f"Maximum instances ({self.max_instances}) reached")
            return None
        
        try:
            instance_id = str(uuid.uuid4())[:8]
            
            # Setup working directory
            if use_worktree:
                worktree_path = await self.worktree_manager.create_worktree(
                    f"claude-{instance_id}",
                    "main"
                )
                if not worktree_path:
                    return None
                working_directory = str(worktree_path)
            elif not working_directory:
                working_directory = os.getcwd()
            
            # Create instance
            instance = ClaudeCodeInstance(
                instance_id=instance_id,
                working_directory=working_directory,
                task_type=task_type,
                worktree_path=working_directory if use_worktree else None
            )
            
            # Start Claude Code process
            if self.tmux_enabled:
                # Create tmux pane for this instance
                tmux_cmd = f"tmux split-window -t {self.tmux_base_session} -d 'cd {working_directory} && claude'"
                process = await asyncio.create_subprocess_shell(
                    tmux_cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                await process.communicate()
                
                # Rename the pane
                rename_cmd = f"tmux select-pane -t {self.tmux_base_session} -T 'Claude-{instance_id}'"
                await asyncio.create_subprocess_shell(rename_cmd)
            else:
                # Start in background without tmux
                process = await asyncio.create_subprocess_exec(
                    "claude",
                    cwd=working_directory,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                instance.process_pid = process.pid
            
            # Register instance
            self.instances[instance_id] = instance
            
            # Update routing
            if task_type not in self.task_routing:
                self.task_routing[task_type] = []
            self.task_routing[task_type].append(instance_id)
            
            # Update metrics
            self.orchestration_metrics["total_instances"] += 1
            self.orchestration_metrics["active_instances"] = len(self.instances)
            
            self.logger.info(f"Spawned Claude Code instance {instance_id} for {task_type.value}")
            return instance
            
        except Exception as e:
            self.logger.error(f"Failed to spawn instance: {e}")
            return None
    
    async def terminate_instance(self, instance_id: str) -> bool:
        """Terminate a Claude Code instance"""
        if instance_id not in self.instances:
            return False
        
        try:
            instance = self.instances[instance_id]
            
            # Release all file locks
            locked_files = [f for f, id in self.conflict_resolver.file_locks.items() if id == instance_id]
            self.conflict_resolver.release_lock(instance_id, locked_files)
            
            # Terminate process
            if instance.process_pid:
                try:
                    os.kill(instance.process_pid, signal.SIGTERM)
                    await asyncio.sleep(2)  # Grace period
                    os.kill(instance.process_pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            
            # Close tmux pane if used
            if self.tmux_enabled:
                kill_cmd = f"tmux kill-pane -t {instance.tmux_session}"
                await asyncio.create_subprocess_shell(kill_cmd)
            
            # Remove worktree if used
            if instance.worktree_path:
                branch_name = f"claude-{instance_id}"
                await self.worktree_manager.remove_worktree(branch_name)
            
            # Update routing
            if instance.task_type in self.task_routing:
                self.task_routing[instance.task_type].remove(instance_id)
            
            # Remove instance
            del self.instances[instance_id]
            
            # Update metrics
            self.orchestration_metrics["active_instances"] = len(self.instances)
            
            self.logger.info(f"Terminated Claude Code instance {instance_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to terminate instance {instance_id}: {e}")
            return False
    
    async def distribute_task(self, task: Dict[str, Any]) -> Optional[str]:
        """Distribute a task to an appropriate Claude Code instance"""
        task_type = TaskType(task.get("type", "backend"))
        files_to_modify = task.get("files", [])
        priority = task.get("priority", "medium")
        
        # Find available instance
        available_instances = []
        for instance_id in self.task_routing.get(task_type, []):
            instance = self.instances.get(instance_id)
            if instance and instance.status == ClaudeInstanceStatus.IDLE:
                # Check for conflicts
                can_acquire, conflicts = self.conflict_resolver.acquire_lock(
                    instance_id, files_to_modify
                )
                if can_acquire:
                    available_instances.append(instance)
                    # Release lock temporarily (will re-acquire when task starts)
                    self.conflict_resolver.release_lock(instance_id, files_to_modify)
        
        if not available_instances:
            # Try to spawn new instance if under limit
            if len(self.instances) < self.max_instances:
                instance = await self.spawn_instance(task_type, use_worktree=True)
                if instance:
                    available_instances.append(instance)
        
        if not available_instances:
            # Queue task for later
            await self.task_queue.put(task)
            self.logger.info(f"Task queued: no available instances for {task_type.value}")
            return None
        
        # Select instance with least load
        instance = min(available_instances, key=lambda i: i.completed_tasks)
        
        # Acquire locks for real
        can_acquire, conflicts = self.conflict_resolver.acquire_lock(
            instance.instance_id, files_to_modify
        )
        
        if not can_acquire:
            # Queue task due to conflicts
            await self.task_queue.put(task)
            self.logger.info(f"Task queued due to conflicts on files: {conflicts}")
            return None
        
        # Assign task
        instance.status = ClaudeInstanceStatus.BUSY
        instance.current_task = task
        instance.assigned_files = set(files_to_modify)
        instance.last_activity = datetime.utcnow()
        
        # Send task to instance (implementation depends on Claude Code API)
        await self._send_task_to_instance(instance, task)
        
        self.logger.info(f"Task distributed to instance {instance.instance_id}")
        return instance.instance_id
    
    async def _send_task_to_instance(self, instance: ClaudeCodeInstance, task: Dict[str, Any]) -> None:
        """Send task to Claude Code instance via tmux or API"""
        if self.tmux_enabled:
            # Send commands via tmux
            prompt = task.get("prompt", "")
            # Escape special characters for tmux
            prompt = prompt.replace("'", "'\\''")
            
            send_cmd = f"tmux send-keys -t {instance.tmux_session} '{prompt}' Enter"
            process = await asyncio.create_subprocess_shell(
                send_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            await process.communicate()
        else:
            # Alternative: Use file-based communication or API
            task_file = Path(instance.working_directory) / f".claude_task_{instance.instance_id}.json"
            with open(task_file, 'w') as f:
                json.dump(task, f, indent=2)
    
    async def _setup_tmux_session(self) -> None:
        """Setup main tmux session for orchestration"""
        try:
            # Check if session exists
            check_cmd = f"tmux has-session -t {self.tmux_base_session} 2>/dev/null"
            process = await asyncio.create_subprocess_shell(
                check_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            result = await process.communicate()
            
            if process.returncode != 0:
                # Create new session
                create_cmd = f"tmux new-session -d -s {self.tmux_base_session}"
                process = await asyncio.create_subprocess_shell(
                    create_cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                await process.communicate()
                self.logger.info(f"Created tmux session: {self.tmux_base_session}")
            else:
                self.logger.info(f"Using existing tmux session: {self.tmux_base_session}")
                
        except Exception as e:
            self.logger.error(f"Failed to setup tmux session: {e}")
            self.tmux_enabled = False
    
    async def _monitor_instances(self) -> None:
        """Monitor health and status of Claude Code instances"""
        while self.status in [AgentStatus.READY, AgentStatus.BUSY]:
            try:
                for instance_id, instance in list(self.instances.items()):
                    # Check if process is alive
                    if instance.process_pid:
                        try:
                            process = psutil.Process(instance.process_pid)
                            # Update resource usage
                            instance.resource_usage["cpu"] = process.cpu_percent()
                            instance.resource_usage["memory"] = process.memory_info().rss
                            
                            # Check resource limits
                            if instance.resource_usage["memory"] > self.max_memory_per_instance:
                                self.logger.warning(f"Instance {instance_id} exceeds memory limit")
                                await self.terminate_instance(instance_id)
                                continue
                                
                        except psutil.NoSuchProcess:
                            self.logger.warning(f"Instance {instance_id} process not found")
                            instance.status = ClaudeInstanceStatus.TERMINATED
                    
                    # Check for idle timeout (5 minutes)
                    if instance.status == ClaudeInstanceStatus.IDLE:
                        idle_time = datetime.utcnow() - instance.last_activity
                        if idle_time > timedelta(minutes=5):
                            # Mark as available for new tasks
                            instance.status = ClaudeInstanceStatus.IDLE
                    
                    # Check for stuck tasks (30 minutes)
                    if instance.status == ClaudeInstanceStatus.BUSY:
                        busy_time = datetime.utcnow() - instance.last_activity
                        if busy_time > timedelta(minutes=30):
                            self.logger.warning(f"Instance {instance_id} appears stuck")
                            instance.status = ClaudeInstanceStatus.ERROR
                
                await asyncio.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Error monitoring instances: {e}")
                await asyncio.sleep(30)
    
    async def _monitor_resources(self) -> None:
        """Monitor system resources and adjust instance limits"""
        while self.status in [AgentStatus.READY, AgentStatus.BUSY]:
            try:
                # Get system stats
                cpu_percent = psutil.cpu_percent(interval=1)
                memory = psutil.virtual_memory()
                
                # Throttle if system under pressure
                if cpu_percent > 90.0 or memory.percent > 85.0:
                    self.logger.warning(f"System resource pressure: CPU {cpu_percent}%, Memory {memory.percent}%")
                    
                    # Reduce max instances temporarily
                    if self.max_instances > 2:
                        self.max_instances = max(2, self.max_instances - 1)
                        self.logger.info(f"Reduced max instances to {self.max_instances}")
                    
                    # Terminate idle instances
                    for instance_id, instance in list(self.instances.items()):
                        if instance.status == ClaudeInstanceStatus.IDLE:
                            await self.terminate_instance(instance_id)
                            break
                
                # Restore limits if resources available
                elif cpu_percent < 50.0 and memory.percent < 60.0:
                    original_max = self.config.get("max_instances", 4)
                    if self.max_instances < original_max:
                        self.max_instances = min(original_max, self.max_instances + 1)
                        self.logger.info(f"Increased max instances to {self.max_instances}")
                
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as e:
                self.logger.error(f"Error monitoring resources: {e}")
                await asyncio.sleep(60)
    
    async def _process_task_queue(self) -> None:
        """Process queued tasks when instances become available"""
        while self.status in [AgentStatus.READY, AgentStatus.BUSY]:
            try:
                # Check for queued tasks
                if not self.task_queue.empty():
                    task = await self.task_queue.get()
                    
                    # Try to distribute
                    instance_id = await self.distribute_task(task)
                    
                    if not instance_id:
                        # Put back in queue if still can't process
                        await self.task_queue.put(task)
                        await asyncio.sleep(5)  # Wait before retry
                
                await asyncio.sleep(10)  # Check queue every 10 seconds
                
            except Exception as e:
                self.logger.error(f"Error processing task queue: {e}")
                await asyncio.sleep(10)
    
    async def _handle_spawn_instance(self, message: AgentMessage) -> AgentMessage:
        """Handle request to spawn new instance"""
        task_type = TaskType(message.payload.get("task_type", "backend"))
        use_worktree = message.payload.get("use_worktree", False)
        
        instance = await self.spawn_instance(task_type, use_worktree=use_worktree)
        
        if instance:
            return AgentMessage(
                sender=self.agent_id,
                recipient=message.sender,
                action="response",
                payload={
                    "success": True,
                    "instance_id": instance.instance_id,
                    "working_directory": str(instance.working_directory)
                },
                priority=message.priority
            )
        else:
            return AgentMessage(
                sender=self.agent_id,
                recipient=message.sender,
                action="response",
                payload={"success": False, "error": "Failed to spawn instance"},
                priority=message.priority
            )
    
    async def _handle_terminate_instance(self, message: AgentMessage) -> AgentMessage:
        """Handle request to terminate instance"""
        instance_id = message.payload.get("instance_id")
        success = await self.terminate_instance(instance_id)
        
        return AgentMessage(
            sender=self.agent_id,
            recipient=message.sender,
            action="response",
            payload={"success": success},
            priority=message.priority
        )
    
    async def _handle_distribute_task(self, message: AgentMessage) -> AgentMessage:
        """Handle task distribution request"""
        task = message.payload.get("task")
        instance_id = await self.distribute_task(task)
        
        return AgentMessage(
            sender=self.agent_id,
            recipient=message.sender,
            action="response",
            payload={
                "success": instance_id is not None,
                "instance_id": instance_id,
                "queued": instance_id is None
            },
            priority=message.priority
        )
    
    async def _handle_instance_status(self, message: AgentMessage) -> AgentMessage:
        """Handle status request"""
        status = {
            "instances": {},
            "metrics": self.orchestration_metrics,
            "task_queue_size": self.task_queue.qsize(),
            "file_locks": dict(self.conflict_resolver.file_locks)
        }
        
        for instance_id, instance in self.instances.items():
            status["instances"][instance_id] = {
                "status": instance.status.value,
                "task_type": instance.task_type.value,
                "current_task": instance.current_task,
                "completed_tasks": instance.completed_tasks,
                "failed_tasks": instance.failed_tasks,
                "resource_usage": instance.resource_usage,
                "assigned_files": list(instance.assigned_files)
            }
        
        return AgentMessage(
            sender=self.agent_id,
            recipient=message.sender,
            action="response",
            payload={"status": status},
            priority=message.priority
        )
    
    async def _handle_resolve_conflict(self, message: AgentMessage) -> AgentMessage:
        """Handle conflict resolution request"""
        instance_id = message.payload.get("instance_id")
        files = message.payload.get("files", [])
        
        can_acquire, conflicts = self.conflict_resolver.acquire_lock(instance_id, files)
        
        if can_acquire:
            self.orchestration_metrics["conflicts_resolved"] += 1
        
        return AgentMessage(
            sender=self.agent_id,
            recipient=message.sender,
            action="response",
            payload={
                "success": can_acquire,
                "conflicts": conflicts
            },
            priority=message.priority
        )
    
    async def cleanup(self) -> None:
        """Cleanup all instances and resources"""
        # Terminate all instances
        for instance_id in list(self.instances.keys()):
            await self.terminate_instance(instance_id)
        
        # Cancel background tasks
        for task in self._background_tasks:
            task.cancel()
        
        # Kill tmux session if used
        if self.tmux_enabled:
            kill_cmd = f"tmux kill-session -t {self.tmux_base_session}"
            await asyncio.create_subprocess_shell(kill_cmd)
        
        await super().cleanup()
    
    async def _agent_specific_health_check(self) -> Dict[str, Any]:
        """Perform Claude Code Orchestrator specific health check"""
        health_data = {
            "active_instances": len(self.instances),
            "max_instances": self.max_instances,
            "task_queue_size": self.task_queue.qsize(),
            "locked_files": len(self.conflict_resolver.file_locks),
            "worktrees": len(self.worktree_manager.worktrees),
            "metrics": self.orchestration_metrics,
            "instances_health": {}
        }
        
        # Check each instance health
        for instance_id, instance in self.instances.items():
            health_data["instances_health"][instance_id] = {
                "status": instance.status.value,
                "task_type": instance.task_type.value,
                "completed_tasks": instance.completed_tasks,
                "failed_tasks": instance.failed_tasks,
                "uptime": (datetime.utcnow() - instance.started_at).total_seconds()
            }
        
        return health_data
    
    async def _agent_specific_shutdown(self) -> None:
        """Perform Claude Code Orchestrator specific shutdown"""
        self.logger.info("Shutting down Claude Code Orchestrator...")
        
        # Gracefully terminate all instances
        for instance_id in list(self.instances.keys()):
            self.logger.info(f"Terminating instance {instance_id}")
            await self.terminate_instance(instance_id)
        
        # Cancel all background tasks
        for task in self._background_tasks:
            if not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
        
        # Cleanup tmux session
        if self.tmux_enabled:
            try:
                kill_cmd = f"tmux kill-session -t {self.tmux_base_session}"
                await asyncio.create_subprocess_shell(kill_cmd)
            except Exception as e:
                self.logger.error(f"Failed to kill tmux session: {e}")
        
        self.logger.info("Claude Code Orchestrator shutdown complete")
    
    async def _get_agent_state(self) -> Dict[str, Any]:
        """Get current agent state for persistence"""
        state = {
            "instances": {},
            "task_queue": [],
            "file_locks": dict(self.conflict_resolver.file_locks),
            "worktrees": {k: str(v) for k, v in self.worktree_manager.worktrees.items()},
            "metrics": self.orchestration_metrics,
            "config": {
                "max_instances": self.max_instances,
                "tmux_enabled": self.tmux_enabled,
                "tmux_session": self.tmux_base_session
            }
        }
        
        # Save instance states
        for instance_id, instance in self.instances.items():
            state["instances"][instance_id] = {
                "working_directory": str(instance.working_directory),
                "task_type": instance.task_type.value,
                "status": instance.status.value,
                "completed_tasks": instance.completed_tasks,
                "failed_tasks": instance.failed_tasks,
                "assigned_files": list(instance.assigned_files)
            }
        
        # Save queued tasks
        temp_queue = []
        while not self.task_queue.empty():
            try:
                task = self.task_queue.get_nowait()
                temp_queue.append(task)
            except asyncio.QueueEmpty:
                break
        
        # Put tasks back
        for task in temp_queue:
            await self.task_queue.put(task)
        
        state["task_queue"] = temp_queue
        
        return state
    
    async def _restore_agent_state(self, state: Dict[str, Any]) -> None:
        """Restore agent state from persistence"""
        self.logger.info("Restoring Claude Code Orchestrator state...")
        
        # Restore config
        config = state.get("config", {})
        self.max_instances = config.get("max_instances", self.max_instances)
        self.tmux_enabled = config.get("tmux_enabled", self.tmux_enabled)
        self.tmux_base_session = config.get("tmux_session", self.tmux_base_session)
        
        # Restore metrics
        self.orchestration_metrics = state.get("metrics", self.orchestration_metrics)
        
        # Restore file locks
        self.conflict_resolver.file_locks = state.get("file_locks", {})
        
        # Restore worktrees
        for branch, path in state.get("worktrees", {}).items():
            self.worktree_manager.worktrees[branch] = Path(path)
        
        # Restore task queue
        for task in state.get("task_queue", []):
            await self.task_queue.put(task)
        
        # Note: We don't restore running instances as processes would be dead
        # They would need to be respawned if needed
        
        self.logger.info(f"Restored state with {len(state.get('task_queue', []))} queued tasks")