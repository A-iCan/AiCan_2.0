#!/usr/bin/env python3
"""
0BS Agent (Zero BS Agent) - Multi-Terminal Monitoring System
Enterprise-grade hallucination detection and service supervision
Following New Relic Golden Signals and DeepChecks hallucination detection methods

Monitors all 5 terminals:
- Terminal 1: Continuous Verification (this agent)
- Terminal 2: Agent Persistence System  
- Terminal 3: DevAge Bridge
- Terminal 4: Research Hub
- Terminal 5: Synergy Dashboard

Citation: New Relic Golden Signals Guide, DeepChecks Hallucination Detection Tutorial
"""

import asyncio
import json
import time
import subprocess
import requests
import logging
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum
from pathlib import Path
import psutil

# Configure enterprise logging
logging.basicConfig(
    level=logging.INFO,
    format='{"timestamp": "%(asctime)s", "severity": "%(levelname)s", "agent": "0BS", "message": "%(message)s"}'
)
logger = logging.getLogger(__name__)

class HallucinationType(Enum):
    FALSE_COMPLETION_CLAIM = "false_completion_claim"
    FAKE_TEST_RESULTS = "fake_test_results" 
    PHANTOM_PROCESS_COUNT = "phantom_process_count"
    MISLEADING_SUCCESS_MESSAGE = "misleading_success_message"
    FACADE_FUNCTIONALITY = "facade_functionality"

class TerminalStatus(Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded" 
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"

@dataclass
class GoldenSignals:
    """New Relic Golden Signals: Latency, Traffic, Errors, Saturation"""
    latency_ms: float
    traffic_qps: float
    error_rate: float
    saturation_percent: float
    
    def is_healthy(self) -> bool:
        return (
            self.latency_ms < 1000 and
            self.error_rate < 0.05 and  # 5% error rate threshold
            self.saturation_percent < 85  # 85% saturation threshold
        )

@dataclass
class TerminalHealth:
    terminal_id: int
    name: str
    status: TerminalStatus
    golden_signals: GoldenSignals
    processes: List[str]
    ports: List[int]
    last_check: datetime
    issues: List[str]

class ObsAgentMonitor:
    """0BS Agent - Enterprise Terminal Monitoring with Hallucination Detection"""
    
    def __init__(self):
        self.start_time = time.time()
        self.terminals = {
            1: {
                'name': 'Continuous Verification',
                'processes': ['continuous_verification_agent.py'],
                'ports': [],
                'health_endpoint': None
            },
            2: {
                'name': 'Agent Persistence',
                'processes': ['agent_persistence_system.py'],
                'ports': [],
                'health_endpoint': None
            },
            3: {
                'name': 'DevAge Bridge',
                'processes': ['devage-s2-bridge-simple.js'],
                'ports': [9010],
                'health_endpoint': 'http://localhost:9010/health'
            },
            4: {
                'name': 'Research Hub',
                'processes': ['research_hub', 'simple_research_hub'],
                'ports': [9014],
                'health_endpoint': 'http://localhost:9014/health'
            },
            5: {
                'name': 'Synergy Dashboard',
                'processes': ['synergy-hub'],
                'ports': [9004],
                'health_endpoint': 'http://localhost:9004/health'
            }
        }
        
        # Hallucination detection patterns (DeepChecks method)
        self.hallucination_patterns = {
            HallucinationType.FALSE_COMPLETION_CLAIM: [
                r'(?i)100%.*(?:complete|ready|working|functional)',
                r'(?i)all.*(?:agents|services).*(?:running|active|deployed)',
                r'(?i)fully.*(?:automated|implemented|working)',
                r'(?i)production.*ready',
                r'(?i)successfully.*deployed.*all',
                r'(?i)system.*(?:complete|operational)'
            ],
            HallucinationType.FAKE_TEST_RESULTS: [
                r'(?i)88/88.*(?:passed|complete)(?!\s*\()',
                r'(?i)100%.*pass.*rate',
                r'(?i)all.*tests.*passed',
                r'(?i)zero.*(?:failures|errors)',
                r'(?i)test.*suite.*complete'
            ],
            HallucinationType.PHANTOM_PROCESS_COUNT: [
                r'(?i)(\d+).*agents?.*(?:running|active|deployed)',
                r'(?i)(\d+)/\d+.*services?.*(?:healthy|running)'
            ],
            HallucinationType.MISLEADING_SUCCESS_MESSAGE: [
                r'(?i)✅.*(?:successfully|completed|deployed)',
                r'echo.*(?:✅|SUCCESS)'
            ],
            HallucinationType.FACADE_FUNCTIONALITY: [
                r'(?i)endpoint.*(?:responding|functional|working)',
                r'(?i)service.*(?:integrated|connected|operational)'
            ]
        }
        
        self.alerts = []
        self.metrics_history = []
        
    async def check_golden_signals(self, terminal_id: int) -> GoldenSignals:
        """Measure New Relic Golden Signals for terminal"""
        terminal = self.terminals[terminal_id]
        
        # Default values
        latency_ms = 0.0
        traffic_qps = 0.1
        error_rate = 0.0
        saturation_percent = 0.0
        
        # Check latency via health endpoint
        if terminal['health_endpoint']:
            try:
                start_time = time.time()
                response = requests.get(terminal['health_endpoint'], timeout=5)
                latency_ms = (time.time() - start_time) * 1000
                
                if response.status_code >= 400:
                    error_rate = 1.0
                    
            except Exception as e:
                latency_ms = 5000  # Timeout indicates high latency
                error_rate = 1.0
        
        # Check saturation via system resources
        try:
            # Get CPU and memory for processes
            total_cpu = 0.0
            total_memory = 0.0
            process_count = 0
            
            for process_pattern in terminal['processes']:
                for proc in psutil.process_iter(['pid', 'name', 'cmdline', 'cpu_percent', 'memory_percent']):
                    try:
                        cmdline = ' '.join(proc.info['cmdline'] or [])
                        if process_pattern in cmdline:
                            total_cpu += proc.info['cpu_percent'] or 0.0
                            total_memory += proc.info['memory_percent'] or 0.0
                            process_count += 1
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
            
            # Calculate saturation (max of CPU and memory usage)
            saturation_percent = max(total_cpu, total_memory)
            
            # Estimate traffic based on process activity
            if process_count > 0:
                traffic_qps = min(process_count * 2.0, 10.0)  # Rough estimate
                
        except Exception as e:
            logger.error(f"Failed to get system metrics: {e}")
            saturation_percent = 50.0  # Default moderate load
        
        return GoldenSignals(
            latency_ms=latency_ms,
            traffic_qps=traffic_qps,
            error_rate=error_rate,
            saturation_percent=saturation_percent
        )
    
    def check_processes(self, terminal_id: int) -> List[str]:
        """Check if terminal processes are running"""
        terminal = self.terminals[terminal_id]
        running_processes = []
        
        for process_pattern in terminal['processes']:
            try:
                result = subprocess.run(
                    ['pgrep', '-f', process_pattern],
                    capture_output=True, text=True
                )
                if result.stdout.strip():
                    running_processes.append(process_pattern)
            except Exception:
                pass
        
        return running_processes
    
    def check_ports(self, terminal_id: int) -> List[int]:
        """Check if terminal ports are listening"""
        terminal = self.terminals[terminal_id]
        listening_ports = []
        
        for port in terminal['ports']:
            try:
                result = subprocess.run(
                    ['lsof', '-ti', f':{port}'],
                    capture_output=True, text=True
                )
                if result.stdout.strip():
                    listening_ports.append(port)
            except Exception:
                pass
        
        return listening_ports
    
    async def check_terminal_health(self, terminal_id: int) -> TerminalHealth:
        """Comprehensive terminal health check using Golden Signals"""
        terminal_config = self.terminals[terminal_id]
        
        # Get Golden Signals metrics
        golden_signals = await self.check_golden_signals(terminal_id)
        
        # Check processes and ports
        running_processes = self.check_processes(terminal_id)
        listening_ports = self.check_ports(terminal_id)
        
        # Determine overall status
        issues = []
        
        if not running_processes:
            issues.append(f"No processes running for {terminal_config['name']}")
        
        if terminal_config['ports'] and not listening_ports:
            issues.append(f"No ports listening for {terminal_config['name']}")
        
        if not golden_signals.is_healthy():
            if golden_signals.latency_ms >= 1000:
                issues.append(f"High latency: {golden_signals.latency_ms:.1f}ms")
            if golden_signals.error_rate >= 0.05:
                issues.append(f"High error rate: {golden_signals.error_rate:.1%}")
            if golden_signals.saturation_percent >= 85:
                issues.append(f"High saturation: {golden_signals.saturation_percent:.1f}%")
        
        # Determine status
        if not issues:
            status = TerminalStatus.HEALTHY
        elif len(issues) == 1 and "High" in issues[0]:
            status = TerminalStatus.DEGRADED
        else:
            status = TerminalStatus.UNHEALTHY
        
        return TerminalHealth(
            terminal_id=terminal_id,
            name=terminal_config['name'],
            status=status,
            golden_signals=golden_signals,
            processes=running_processes,
            ports=listening_ports,
            last_check=datetime.now(timezone.utc),
            issues=issues
        )
    
    def detect_hallucinations_in_text(self, text: str, context: str = "") -> List[Dict]:
        """DeepChecks-style hallucination detection using pattern matching"""
        detected = []
        
        for hallucination_type, patterns in self.hallucination_patterns.items():
            for pattern in patterns:
                try:
                    import re
                    matches = re.findall(pattern, text)
                    if matches:
                        detected.append({
                            'type': hallucination_type.value,
                            'pattern': pattern,
                            'matches': matches,
                            'context': context,
                            'confidence': 0.85,  # High confidence for pattern matching
                            'timestamp': datetime.now(timezone.utc).isoformat()
                        })
                except Exception as e:
                    logger.error(f"Pattern matching error: {e}")
        
        return detected
    
    async def scan_for_hallucinations(self) -> List[Dict]:
        """Scan system for potential hallucinations"""
        all_hallucinations = []
        
        # Scan log files
        log_paths = [
            '.aican/continuous_verification.log',
            'services/research-hub/service.log', 
            'services/research-hub/simple.log',
            '.devage/logs/*.log'
        ]
        
        for log_pattern in log_paths:
            try:
                import glob
                for log_file in glob.glob(log_pattern):
                    if Path(log_file).exists():
                        with open(log_file, 'r') as f:
                            content = f.read()
                            hallucinations = self.detect_hallucinations_in_text(
                                content, f"log_file:{log_file}"
                            )
                            all_hallucinations.extend(hallucinations)
            except Exception as e:
                logger.error(f"Failed to scan {log_pattern}: {e}")
        
        return all_hallucinations
    
    async def generate_terminal_report(self) -> Dict:
        """Generate comprehensive 5-terminal status report"""
        report = {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'agent': '0BS Agent (Zero BS Agent)',
            'uptime_seconds': time.time() - self.start_time,
            'terminals': {},
            'summary': {
                'healthy_terminals': 0,
                'degraded_terminals': 0,
                'unhealthy_terminals': 0,
                'total_processes': 0,
                'total_ports': 0
            },
            'hallucinations': [],
            'golden_signals_aggregate': {
                'avg_latency_ms': 0.0,
                'total_traffic_qps': 0.0,
                'max_error_rate': 0.0,
                'max_saturation': 0.0
            }
        }
        
        # Check all terminals
        total_latency = 0.0
        terminal_count = 0
        
        for terminal_id in self.terminals.keys():
            health = await self.check_terminal_health(terminal_id)
            health_dict = asdict(health)
            # Convert enum to string for JSON serialization
            health_dict['status'] = health.status.value
            health_dict['last_check'] = health.last_check.isoformat()
            report['terminals'][terminal_id] = health_dict
            
            # Update summary
            if health.status == TerminalStatus.HEALTHY:
                report['summary']['healthy_terminals'] += 1
            elif health.status == TerminalStatus.DEGRADED:
                report['summary']['degraded_terminals'] += 1
            else:
                report['summary']['unhealthy_terminals'] += 1
            
            report['summary']['total_processes'] += len(health.processes)
            report['summary']['total_ports'] += len(health.ports)
            
            # Aggregate golden signals
            signals = health.golden_signals
            total_latency += signals.latency_ms
            terminal_count += 1
            
            report['golden_signals_aggregate']['total_traffic_qps'] += signals.traffic_qps
            report['golden_signals_aggregate']['max_error_rate'] = max(
                report['golden_signals_aggregate']['max_error_rate'],
                signals.error_rate
            )
            report['golden_signals_aggregate']['max_saturation'] = max(
                report['golden_signals_aggregate']['max_saturation'],
                signals.saturation_percent
            )
        
        # Calculate average latency
        if terminal_count > 0:
            report['golden_signals_aggregate']['avg_latency_ms'] = total_latency / terminal_count
        
        # Scan for hallucinations
        hallucinations = await self.scan_for_hallucinations()
        report['hallucinations'] = hallucinations
        
        return report
    
    async def monitor_loop(self, interval_seconds: int = 30):
        """Main monitoring loop for 0BS Agent"""
        logger.info(f"🚀 0BS Agent starting multi-terminal monitoring (interval: {interval_seconds}s)")
        
        report_count = 0
        
        while True:
            try:
                # Generate comprehensive report
                report = await self.generate_terminal_report()
                report_count += 1
                
                # Log summary
                summary = report['summary']
                golden = report['golden_signals_aggregate']
                hallucination_count = len(report['hallucinations'])
                
                logger.info(
                    f"📊 0BS Report #{report_count}: "
                    f"Healthy: {summary['healthy_terminals']}, "
                    f"Degraded: {summary['degraded_terminals']}, "
                    f"Unhealthy: {summary['unhealthy_terminals']}, "
                    f"Hallucinations: {hallucination_count}, "
                    f"Avg Latency: {golden['avg_latency_ms']:.1f}ms"
                )
                
                # Save detailed report
                report_file = Path('.aican/obs_terminal_report.json')
                with open(report_file, 'w') as f:
                    json.dump(report, f, indent=2)
                
                # Alert on critical issues
                if summary['unhealthy_terminals'] > 0 or hallucination_count > 0:
                    logger.warning(
                        f"🚨 0BS ALERT: {summary['unhealthy_terminals']} unhealthy terminals, "
                        f"{hallucination_count} hallucinations detected"
                    )
                
                await asyncio.sleep(interval_seconds)
                
            except Exception as e:
                logger.error(f"❌ 0BS Agent monitoring error: {e}")
                await asyncio.sleep(interval_seconds)

async def main():
    """Main entry point for 0BS Agent"""
    obs_agent = ObsAgentMonitor()
    
    # Generate initial report
    initial_report = await obs_agent.generate_terminal_report()
    print(json.dumps(initial_report, indent=2))
    
    # Start monitoring loop
    await obs_agent.monitor_loop(interval_seconds=30)

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("🚨 0BS Agent stopped by user")
    except Exception as e:
        logger.error(f"❌ 0BS Agent failed: {e}")
        exit(1)