#!/usr/bin/env python3
"""
Usage Limit Monitor Agent

Monitors Claude usage limits and automatically restarts agents when the limit resets.
Dynamically adapts to actual reset times rather than fixed schedules.
"""

import asyncio
import json
import logging
import subprocess
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum

from .base_agent import BaseAgent
from ..core.message_types import AgentMessage, MessageType


class UsageStatus(Enum):
    ACTIVE = "active"
    LIMIT_REACHED = "limit_reached"
    APPROACHING_LIMIT = "approaching_limit"
    RESET_DETECTED = "reset_detected"
    UNKNOWN = "unknown"


@dataclass
class UsageSnapshot:
    """Snapshot of current usage status"""
    timestamp: datetime
    status: UsageStatus
    current_usage: Optional[int]
    limit: Optional[int]
    percentage_used: Optional[float]
    time_since_last_reset: Optional[timedelta]
    estimated_reset_time: Optional[datetime]
    agent_activity: Dict[str, bool]


class UsageLimitMonitor(BaseAgent):
    """
    Monitors usage limits and triggers agent restarts when limits reset
    """
    
    def __init__(self):
        super().__init__("UsageLimitMonitor")
        self.check_interval = 60  # Check every minute
        self.usage_history = []
        self.limit_reached_time = None
        self.last_reset_time = None
        self.reset_duration = timedelta(hours=24)  # Default, will be learned
        self.usage_patterns = []
        self.restart_script = Path("/Users/nguythe/AiCan_2.0/scripts/emergency_restart_agents.sh")
        self.state_file = Path("/Users/nguythe/AiCan_2.0/data/usage_monitor_state.json")
        self.agents_paused = False
        
    async def initialize(self) -> bool:
        """Initialize the usage limit monitor"""
        try:
            await super().initialize()
            
            # Load previous state
            await self._load_state()
            
            # Start monitoring loop
            asyncio.create_task(self._monitoring_loop())
            
            self.logger.info("✅ Usage Limit Monitor initialized")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Failed to initialize Usage Limit Monitor: {e}")
            return False
    
    async def _monitoring_loop(self):
        """Main monitoring loop"""
        self.logger.info("🔍 Starting usage limit monitoring...")
        
        while self.is_active:
            try:
                # Check current usage status
                usage_snapshot = await self._check_usage_status()
                
                # Record snapshot
                self.usage_history.append(usage_snapshot)
                if len(self.usage_history) > 1440:  # Keep 24 hours of minute-by-minute data
                    self.usage_history = self.usage_history[-1440:]
                
                # Analyze usage patterns
                await self._analyze_usage_patterns(usage_snapshot)
                
                # Handle status changes
                await self._handle_status_change(usage_snapshot)
                
                # Save state
                await self._save_state()
                
                # Sleep until next check
                await asyncio.sleep(self.check_interval)
                
            except Exception as e:
                self.logger.error(f"❌ Error in monitoring loop: {e}")
                await asyncio.sleep(self.check_interval)
    
    async def _check_usage_status(self) -> UsageSnapshot:
        """Check current usage status"""
        try:
            # Check if Claude is responding to test queries
            claude_responsive = await self._test_claude_availability()
            
            # Check agent activity
            agent_activity = await self._check_agent_activity()
            
            # Analyze recent errors for rate limit indicators
            rate_limit_detected = await self._check_for_rate_limit_errors()
            
            # Determine current status
            if not claude_responsive and rate_limit_detected:
                status = UsageStatus.LIMIT_REACHED
                if not self.limit_reached_time:
                    self.limit_reached_time = datetime.now()
                    self.logger.warning("⚠️ Usage limit reached - agents will pause")
            elif claude_responsive and self.limit_reached_time:
                # Reset detected!
                status = UsageStatus.RESET_DETECTED
                self.last_reset_time = datetime.now()
                if self.limit_reached_time:
                    actual_duration = self.last_reset_time - self.limit_reached_time
                    self._update_reset_duration(actual_duration)
                self.limit_reached_time = None
                self.logger.info("✅ Usage limit reset detected - preparing to restart agents")
            elif claude_responsive:
                status = UsageStatus.ACTIVE
            else:
                status = UsageStatus.UNKNOWN
            
            # Calculate estimated reset time if limit is reached
            estimated_reset = None
            time_since_reset = None
            if self.limit_reached_time:
                estimated_reset = self.limit_reached_time + self.reset_duration
                time_since_reset = datetime.now() - self.limit_reached_time
            elif self.last_reset_time:
                time_since_reset = datetime.now() - self.last_reset_time
            
            return UsageSnapshot(
                timestamp=datetime.now(),
                status=status,
                current_usage=None,  # Would need API access for exact numbers
                limit=None,
                percentage_used=None,
                time_since_last_reset=time_since_reset,
                estimated_reset_time=estimated_reset,
                agent_activity=agent_activity
            )
            
        except Exception as e:
            self.logger.error(f"Error checking usage status: {e}")
            return UsageSnapshot(
                timestamp=datetime.now(),
                status=UsageStatus.UNKNOWN,
                current_usage=None,
                limit=None,
                percentage_used=None,
                time_since_last_reset=None,
                estimated_reset_time=None,
                agent_activity={}
            )
    
    async def _test_claude_availability(self) -> bool:
        """Test if Claude is available by making a simple request"""
        try:
            # Create a test file with a simple Claude query
            test_script = Path("/tmp/test_claude_availability.py")
            test_script.write_text("""
import subprocess
import sys

# Simple test to check if Claude responds
result = subprocess.run(
    ['claude', 'echo "test"'],
    capture_output=True,
    text=True,
    timeout=10
)

if result.returncode == 0 and 'test' in result.stdout:
    sys.exit(0)  # Success - Claude is available
else:
    sys.exit(1)  # Failure - Claude not responding
""")
            
            result = subprocess.run(
                ['python3', str(test_script)],
                capture_output=True,
                timeout=15
            )
            
            return result.returncode == 0
            
        except subprocess.TimeoutExpired:
            return False
        except Exception as e:
            self.logger.error(f"Error testing Claude availability: {e}")
            return False
        finally:
            if test_script.exists():
                test_script.unlink()
    
    async def _check_agent_activity(self) -> Dict[str, bool]:
        """Check which agents are currently active"""
        activity = {}
        
        agent_processes = {
            'deployment_monitor': 'deployment_monitor_agent',
            'task_processor': 'task_processor',
            'dashboard': 'streamlit.*dashboard',
            'tu_orchestration': 'tu_orchestration',
            'autonomous_agents': 'autonomous.*agent'
        }
        
        for agent_name, process_pattern in agent_processes.items():
            try:
                result = subprocess.run(
                    ['pgrep', '-f', process_pattern],
                    capture_output=True
                )
                activity[agent_name] = result.returncode == 0
            except Exception:
                activity[agent_name] = False
        
        return activity
    
    async def _check_for_rate_limit_errors(self) -> bool:
        """Check log files for rate limit error indicators"""
        log_paths = [
            "/Users/nguythe/AiCan_2.0/logs/agents/*.log",
            "/Users/nguythe/AiCan_2.0/logs/*.log"
        ]
        
        rate_limit_indicators = [
            "rate limit",
            "usage limit",
            "quota exceeded",
            "429",
            "too many requests",
            "limit reached"
        ]
        
        try:
            # Check recent log entries (last 5 minutes)
            five_minutes_ago = datetime.now() - timedelta(minutes=5)
            
            for log_pattern in log_paths:
                for log_file in Path("/Users/nguythe/AiCan_2.0/logs").rglob("*.log"):
                    if log_file.stat().st_mtime > five_minutes_ago.timestamp():
                        # Check last 50 lines
                        result = subprocess.run(
                            ['tail', '-50', str(log_file)],
                            capture_output=True,
                            text=True
                        )
                        
                        if result.stdout:
                            content_lower = result.stdout.lower()
                            for indicator in rate_limit_indicators:
                                if indicator in content_lower:
                                    return True
        except Exception as e:
            self.logger.error(f"Error checking for rate limit errors: {e}")
        
        return False
    
    async def _analyze_usage_patterns(self, snapshot: UsageSnapshot):
        """Analyze usage patterns to improve reset time predictions"""
        if snapshot.status == UsageStatus.RESET_DETECTED and self.limit_reached_time:
            # Record the actual reset duration
            actual_duration = snapshot.timestamp - self.limit_reached_time
            self.usage_patterns.append({
                'limit_reached': self.limit_reached_time,
                'reset_time': snapshot.timestamp,
                'duration': actual_duration.total_seconds()
            })
            
            # Keep only last 30 reset cycles
            if len(self.usage_patterns) > 30:
                self.usage_patterns = self.usage_patterns[-30:]
    
    def _update_reset_duration(self, actual_duration: timedelta):
        """Update estimated reset duration based on observed patterns"""
        if actual_duration.total_seconds() > 0:
            # Use exponential moving average to adapt to changes
            alpha = 0.3  # Weight for new observation
            new_seconds = actual_duration.total_seconds()
            old_seconds = self.reset_duration.total_seconds()
            
            updated_seconds = alpha * new_seconds + (1 - alpha) * old_seconds
            self.reset_duration = timedelta(seconds=updated_seconds)
            
            self.logger.info(f"📊 Updated reset duration estimate: {self.reset_duration}")
    
    async def _handle_status_change(self, snapshot: UsageSnapshot):
        """Handle changes in usage status"""
        if snapshot.status == UsageStatus.LIMIT_REACHED and not self.agents_paused:
            # Pause agents to prevent errors
            await self._pause_agents()
            self.agents_paused = True
            
            # Schedule restart check
            if snapshot.estimated_reset_time:
                wait_time = (snapshot.estimated_reset_time - datetime.now()).total_seconds()
                if wait_time > 0:
                    self.logger.info(f"⏰ Scheduling restart check in {wait_time/3600:.1f} hours")
                    asyncio.create_task(self._schedule_restart_check(wait_time))
        
        elif snapshot.status == UsageStatus.RESET_DETECTED:
            # Restart agents immediately
            await self._restart_agents()
            self.agents_paused = False
            
            # Notify about successful reset
            await self._notify_reset_complete(snapshot)
        
        elif snapshot.status == UsageStatus.APPROACHING_LIMIT:
            # Warn about approaching limit
            self.logger.warning("⚠️ Approaching usage limit - prepare for pause")
    
    async def _pause_agents(self):
        """Pause agents when limit is reached"""
        self.logger.info("⏸️ Pausing agents due to usage limit...")
        
        # Create pause marker file
        pause_marker = Path("/Users/nguythe/AiCan_2.0/data/agents_paused.marker")
        pause_marker.parent.mkdir(exist_ok=True)
        pause_marker.write_text(json.dumps({
            'paused_at': datetime.now().isoformat(),
            'reason': 'usage_limit_reached'
        }))
        
        # Stop non-essential agents
        subprocess.run(['pkill', '-f', 'autonomous.*agent'], capture_output=True)
        subprocess.run(['pkill', '-f', 'task_processor'], capture_output=True)
        
        self.logger.info("✅ Agents paused successfully")
    
    async def _restart_agents(self):
        """Restart agents after limit reset"""
        self.logger.info("🚀 Restarting agents after usage limit reset...")
        
        # Remove pause marker
        pause_marker = Path("/Users/nguythe/AiCan_2.0/data/agents_paused.marker")
        if pause_marker.exists():
            pause_marker.unlink()
        
        # Run restart script
        if self.restart_script.exists():
            result = subprocess.run(
                [str(self.restart_script)],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                self.logger.info("✅ Agents restarted successfully")
            else:
                self.logger.error(f"❌ Failed to restart agents: {result.stderr}")
        else:
            self.logger.error(f"❌ Restart script not found: {self.restart_script}")
    
    async def _schedule_restart_check(self, wait_seconds: float):
        """Schedule a check for when reset is expected"""
        # Add some buffer time before the expected reset
        check_time = max(0, wait_seconds - 300)  # Check 5 minutes early
        
        await asyncio.sleep(check_time)
        
        # Start checking more frequently near expected reset time
        self.logger.info("📍 Approaching expected reset time - increasing check frequency")
        
        original_interval = self.check_interval
        self.check_interval = 30  # Check every 30 seconds
        
        # Restore original interval after 2 hours
        await asyncio.sleep(7200)
        self.check_interval = original_interval
    
    async def _notify_reset_complete(self, snapshot: UsageSnapshot):
        """Notify about successful reset and restart"""
        notification = {
            'event': 'usage_limit_reset',
            'timestamp': snapshot.timestamp.isoformat(),
            'agents_restarted': True,
            'next_estimated_reset': (snapshot.timestamp + self.reset_duration).isoformat()
        }
        
        # Write to notification file
        notification_file = Path("/Users/nguythe/AiCan_2.0/data/usage_reset_notification.json")
        notification_file.write_text(json.dumps(notification, indent=2))
        
        # System notification if available
        try:
            subprocess.run([
                'osascript', '-e',
                f'display notification "Usage limit reset - agents restarted successfully" with title "AiCan Usage Monitor"'
            ])
        except Exception:
            pass
    
    async def _load_state(self):
        """Load previous state from file"""
        if self.state_file.exists():
            try:
                with open(self.state_file, 'r') as f:
                    state = json.load(f)
                
                if 'limit_reached_time' in state and state['limit_reached_time']:
                    self.limit_reached_time = datetime.fromisoformat(state['limit_reached_time'])
                
                if 'last_reset_time' in state and state['last_reset_time']:
                    self.last_reset_time = datetime.fromisoformat(state['last_reset_time'])
                
                if 'reset_duration_seconds' in state:
                    self.reset_duration = timedelta(seconds=state['reset_duration_seconds'])
                
                if 'usage_patterns' in state:
                    self.usage_patterns = state['usage_patterns']
                
                self.logger.info("📂 Loaded previous state successfully")
                
            except Exception as e:
                self.logger.error(f"Error loading state: {e}")
    
    async def _save_state(self):
        """Save current state to file"""
        try:
            state = {
                'limit_reached_time': self.limit_reached_time.isoformat() if self.limit_reached_time else None,
                'last_reset_time': self.last_reset_time.isoformat() if self.last_reset_time else None,
                'reset_duration_seconds': self.reset_duration.total_seconds(),
                'usage_patterns': self.usage_patterns[-30:],  # Keep last 30 patterns
                'agents_paused': self.agents_paused,
                'last_updated': datetime.now().isoformat()
            }
            
            self.state_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.state_file, 'w') as f:
                json.dump(state, f, indent=2)
                
        except Exception as e:
            self.logger.error(f"Error saving state: {e}")
    
    async def get_usage_status(self) -> Dict:
        """Get current usage status summary"""
        if not self.usage_history:
            return {"status": "no_data"}
        
        latest = self.usage_history[-1]
        
        summary = {
            "current_status": latest.status.value,
            "timestamp": latest.timestamp.isoformat(),
            "agents_paused": self.agents_paused,
            "active_agents": sum(1 for active in latest.agent_activity.values() if active),
            "total_agents": len(latest.agent_activity)
        }
        
        if self.limit_reached_time:
            summary["limit_reached_at"] = self.limit_reached_time.isoformat()
            summary["time_in_limit"] = str(datetime.now() - self.limit_reached_time)
            summary["estimated_reset"] = (self.limit_reached_time + self.reset_duration).isoformat()
        
        if self.last_reset_time:
            summary["last_reset"] = self.last_reset_time.isoformat()
            summary["time_since_reset"] = str(datetime.now() - self.last_reset_time)
        
        summary["learned_reset_duration"] = str(self.reset_duration)
        summary["pattern_count"] = len(self.usage_patterns)
        
        return summary
    
    async def execute(self, task: str) -> str:
        """Execute monitoring commands"""
        if task.startswith("status"):
            status = await self.get_usage_status()
            return json.dumps(status, indent=2)
        
        elif task.startswith("check"):
            snapshot = await self._check_usage_status()
            return f"Usage check completed: {snapshot.status.value}"
        
        elif task.startswith("force_restart"):
            await self._restart_agents()
            return "Agents restart initiated"
        
        elif task.startswith("patterns"):
            if self.usage_patterns:
                recent = self.usage_patterns[-5:]
                return f"Recent reset patterns: {json.dumps(recent, indent=2, default=str)}"
            return "No usage patterns recorded yet"
        
        return f"Unknown command: {task}"


if __name__ == "__main__":
    async def main():
        monitor = UsageLimitMonitor()
        await monitor.initialize()
        
        # Keep running
        try:
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            print("\n🛑 Shutting down Usage Limit Monitor...")
            await monitor.shutdown()
    
    asyncio.run(main())