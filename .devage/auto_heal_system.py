#!/usr/bin/env python3
"""
DevAge Auto-Heal System - Continuous system health monitoring and recovery
Part of RealityFix v2 framework
"""
import time
import json
import logging
import threading
import signal
import sys
from pathlib import Path
from typing import Dict, List, Optional
import subprocess
import psutil
from lib.service_manager_fixed import DevAgeServiceManager

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AutoHealSystem:
    """Continuous health monitoring and auto-healing"""
    
    def __init__(self, check_interval: int = 60):
        self.check_interval = check_interval
        self.devage_root = Path("/Users/nguythe/AiCan_2.0/.devage")
        self.status_file = self.devage_root / "auto_heal_status.json"
        self.running = False
        self.service_manager = DevAgeServiceManager()
        
        # Health thresholds
        self.memory_threshold = 85  # percent
        self.cpu_threshold = 90     # percent
        self.min_free_disk_gb = 1   # GB
        
        # Auto-heal statistics
        self.stats = {
            "start_time": time.time(),
            "heal_cycles": 0,
            "services_healed": 0,
            "memory_cleanups": 0,
            "critical_alerts": 0,
            "last_heal": None
        }
    
    def check_system_health(self) -> Dict:
        """Comprehensive system health check"""
        health = {
            "timestamp": time.time(),
            "memory": {
                "percent": psutil.virtual_memory().percent,
                "available_gb": psutil.virtual_memory().available / (1024**3),
                "healthy": psutil.virtual_memory().percent < self.memory_threshold
            },
            "cpu": {
                "percent": psutil.cpu_percent(interval=1),
                "healthy": psutil.cpu_percent(interval=1) < self.cpu_threshold
            },
            "disk": {
                "percent": psutil.disk_usage('/').percent,
                "free_gb": psutil.disk_usage('/').free / (1024**3),
                "healthy": psutil.disk_usage('/').free / (1024**3) > self.min_free_disk_gb
            },
            "services": self.service_manager.get_service_status(),
            "processes": {
                "total": len(psutil.pids()),
                "python_processes": len([p for p in psutil.process_iter() 
                                       if 'python' in p.name().lower()])
            }
        }
        
        # Overall health assessment
        health["overall_healthy"] = all([
            health["memory"]["healthy"],
            health["cpu"]["healthy"],
            health["disk"]["healthy"],
            any(svc["health"] == "healthy" for svc in health["services"].values())
        ])
        
        return health
    
    def identify_healing_actions(self, health: Dict) -> List[str]:
        """Identify what healing actions are needed"""
        actions = []
        
        # Memory management
        if not health["memory"]["healthy"]:
            actions.append("memory_cleanup")
            
        # Service recovery
        unhealthy_services = [name for name, svc in health["services"].items()
                            if svc["health"] == "unhealthy"]
        
        critical_services = ["obs_agent", "server_agent", "integration_agent"]
        for service in critical_services:
            if service in unhealthy_services:
                actions.append(f"restart_service:{service}")
        
        # Process management
        if health["processes"]["python_processes"] > 50:
            actions.append("prune_processes")
            
        # Disk cleanup
        if not health["disk"]["healthy"]:
            actions.append("disk_cleanup")
        
        return actions
    
    def execute_healing_action(self, action: str) -> bool:
        """Execute a specific healing action"""
        logger.info(f"Executing healing action: {action}")
        
        try:
            if action == "memory_cleanup":
                return self.cleanup_memory()
                
            elif action.startswith("restart_service:"):
                service_name = action.split(":")[1]
                return self.service_manager.restart_service(service_name)
                
            elif action == "prune_processes":
                return self.prune_non_critical_processes()
                
            elif action == "disk_cleanup":
                return self.cleanup_disk_space()
                
            else:
                logger.warning(f"Unknown healing action: {action}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to execute healing action {action}: {e}")
            return False
    
    def cleanup_memory(self) -> bool:
        """Clean up memory by removing non-critical processes"""
        logger.info("Starting memory cleanup")
        cleaned = 0
        
        # Target patterns for cleanup
        cleanup_patterns = [
            'comprehensive_88_test_suite',
            'test_',
            '/tmp/',
            'background_task'
        ]
        
        for proc in psutil.process_iter(['pid', 'cmdline', 'memory_percent']):
            try:
                cmdline = ' '.join(proc.info['cmdline'] or [])
                
                # Skip if not matching cleanup patterns
                if not any(pattern in cmdline for pattern in cleanup_patterns):
                    continue
                
                # Skip if using minimal memory
                if proc.info['memory_percent'] < 1:
                    continue
                
                logger.info(f"Terminating memory-heavy process: {proc.pid}")
                proc.terminate()
                cleaned += 1
                
                # Don't clean too many at once
                if cleaned >= 10:
                    break
                    
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        
        self.stats["memory_cleanups"] += 1
        logger.info(f"Memory cleanup completed: {cleaned} processes terminated")
        return cleaned > 0
    
    def prune_non_critical_processes(self) -> bool:
        """Prune non-critical processes when too many are running"""
        logger.info("Pruning non-critical processes")
        
        # Find old background processes
        pruned = 0
        current_time = time.time()
        
        for proc in psutil.process_iter(['pid', 'cmdline', 'create_time']):
            try:
                cmdline = ' '.join(proc.info['cmdline'] or [])
                age_hours = (current_time - proc.info['create_time']) / 3600
                
                # Target old background tasks
                if ('background' in cmdline or 
                    'test_' in cmdline or
                    '/tmp/' in cmdline) and age_hours > 1:
                    
                    logger.info(f"Pruning old process: {proc.pid} (age: {age_hours:.1f}h)")
                    proc.terminate()
                    pruned += 1
                    
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        
        logger.info(f"Process pruning completed: {pruned} processes removed")
        return pruned > 0
    
    def cleanup_disk_space(self) -> bool:
        """Clean up disk space"""
        logger.info("Starting disk cleanup")
        
        cleanup_commands = [
            # Clean temporary files
            "find /tmp -name '*.tmp' -mtime +1 -delete 2>/dev/null",
            "find /tmp -name '*.log' -mtime +7 -delete 2>/dev/null",
            # Clean DevAge logs older than 7 days
            f"find {self.devage_root}/logs -name '*.log' -mtime +7 -delete 2>/dev/null"
        ]
        
        for cmd in cleanup_commands:
            try:
                subprocess.run(cmd, shell=True, check=False)
            except Exception as e:
                logger.warning(f"Disk cleanup command failed: {e}")
        
        logger.info("Disk cleanup completed")
        return True
    
    def run_heal_cycle(self):
        """Run one complete healing cycle"""
        logger.info("Starting heal cycle")
        self.stats["heal_cycles"] += 1
        
        # Check system health
        health = self.check_system_health()
        
        # Update status file
        self.update_status(health)
        
        # Check if healing is needed
        if health["overall_healthy"]:
            logger.info("System healthy - no healing required")
            return
        
        # Identify and execute healing actions
        actions = self.identify_healing_actions(health)
        
        if not actions:
            logger.info("No healing actions identified")
            return
        
        logger.warning(f"System unhealthy - executing {len(actions)} healing actions")
        self.stats["critical_alerts"] += 1
        
        healed_count = 0
        for action in actions:
            if self.execute_healing_action(action):
                healed_count += 1
        
        self.stats["services_healed"] += healed_count
        self.stats["last_heal"] = time.time()
        
        logger.info(f"Heal cycle completed: {healed_count}/{len(actions)} actions successful")
    
    def update_status(self, health: Dict):
        """Update the auto-heal status file"""
        status = {
            "timestamp": time.time(),
            "running": self.running,
            "stats": self.stats,
            "current_health": health,
            "next_check": time.time() + self.check_interval
        }
        
        with open(self.status_file, 'w') as f:
            json.dump(status, f, indent=2)
    
    def start_monitoring(self):
        """Start continuous monitoring"""
        self.running = True
        logger.info(f"Starting auto-heal monitoring (interval: {self.check_interval}s)")
        
        def signal_handler(signum, frame):
            logger.info("Shutting down auto-heal system")
            self.running = False
            sys.exit(0)
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        try:
            while self.running:
                self.run_heal_cycle()
                
                # Wait for next check
                for _ in range(self.check_interval):
                    if not self.running:
                        break
                    time.sleep(1)
                    
        except Exception as e:
            logger.error(f"Auto-heal system error: {e}")
        finally:
            self.running = False
            logger.info("Auto-heal system stopped")
    
    def show_status(self):
        """Show current auto-heal status"""
        if self.status_file.exists():
            with open(self.status_file, 'r') as f:
                status = json.load(f)
            
            print("🔧 Auto-Heal System Status")
            print("=" * 30)
            print(f"Running: {'Yes' if status['running'] else 'No'}")
            print(f"Uptime: {(time.time() - status['stats']['start_time'])/3600:.1f} hours")
            print(f"Heal Cycles: {status['stats']['heal_cycles']}")
            print(f"Services Healed: {status['stats']['services_healed']}")
            print(f"Memory Cleanups: {status['stats']['memory_cleanups']}")
            print(f"Critical Alerts: {status['stats']['critical_alerts']}")
            
            if status['stats']['last_heal']:
                last_heal_ago = (time.time() - status['stats']['last_heal']) / 60
                print(f"Last Heal: {last_heal_ago:.1f} minutes ago")
            else:
                print("Last Heal: Never")
            
            # Current health summary
            health = status['current_health']
            print(f"\nSystem Health:")
            print(f"Memory: {health['memory']['percent']:.1f}% ({'✅' if health['memory']['healthy'] else '❌'})")
            print(f"CPU: {health['cpu']['percent']:.1f}% ({'✅' if health['cpu']['healthy'] else '❌'})")
            print(f"Disk: {health['disk']['percent']:.1f}% ({'✅' if health['disk']['healthy'] else '❌'})")
            
            healthy_services = sum(1 for s in health['services'].values() if s['health'] == 'healthy')
            total_services = len(health['services'])
            print(f"Services: {healthy_services}/{total_services} healthy")
            
        else:
            print("Auto-heal system not running or no status available")

def main():
    """Main function"""
    auto_heal = AutoHealSystem()
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "start":
            auto_heal.start_monitoring()
        elif command == "status":
            auto_heal.show_status()
        elif command == "heal":
            auto_heal.run_heal_cycle()
        else:
            print("Usage: auto_heal_system.py {start|status|heal}")
    else:
        auto_heal.show_status()

if __name__ == "__main__":
    main()