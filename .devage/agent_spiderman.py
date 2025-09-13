#!/usr/bin/env python3
"""
🕷️ Agent Spiderman - Empire State Building Code Surveillance System
High-altitude monitoring with SpideySense for detecting coding disarray
Captures suspects and hands them off to 0BS Agent for interrogation
"""

import asyncio
import json
import logging
import time
import psutil
import signal
import sys
import subprocess
import re
import hashlib
import queue
import threading
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# Configure logging with web-slinging theme
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - 🕷️ SPIDERMAN - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('.devage/spiderman.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class SpideySenseDetector:
    """Advanced pattern detection for code disarray and hallucination patterns"""
    
    def __init__(self):
        # Spidey-sense patterns that trigger alerts
        self.danger_patterns = {
            'hallucination_indicators': [
                r'100%.*complete.*ready',
                r'all.*tests.*passing.*production',
                r'\d+/\d+.*100%.*operational',
                r'fully.*automated.*working',
                r'deployment.*successful.*ready.*use'
            ],
            'dangerous_commits': [
                r'production.ready',
                r'all.systems.go',
                r'100%.operational',
                r'everything.working',
                r'deployment.complete'
            ],
            'suspicious_claims': [
                r'agents?.*\d+.*running.*optimized',
                r'enhanced.*operational.*ready',
                r'enterprise.*grade.*deployed',
                r'real.time.*monitoring.*active'
            ],
            'code_smells': [
                r'TODO.*FIXME.*HACK',
                r'sys\.exit\(\d+\)',
                r'except:.*pass',
                r'eval\(.*\)',
                r'exec\(.*\)',
                r'__import__\(.*\)'
            ],
            'security_threats': [
                r'password.*=.*["\'][^"\']*["\']',
                r'api.key.*=.*["\'][^"\']*["\']',
                r'token.*=.*["\'][^"\']*["\']',
                r'secret.*=.*["\'][^"\']*["\']',
                r'rm.*-rf.*/',
                r'sudo.*rm.*'
            ]
        }
        
        self.web_strength = {
            'low': 1,
            'medium': 3,
            'high': 5,
            'critical': 10
        }
        
    def detect_threats(self, content: str, file_path: str) -> List[Dict[str, Any]]:
        """SpideySense detection of threats in code content"""
        threats = []
        
        for category, patterns in self.danger_patterns.items():
            for pattern in patterns:
                matches = re.finditer(pattern, content, re.IGNORECASE | re.MULTILINE)
                for match in matches:
                    threat_level = self._assess_threat_level(category, pattern, match.group())
                    threats.append({
                        'type': category,
                        'pattern': pattern,
                        'match': match.group(),
                        'line_number': content[:match.start()].count('\n') + 1,
                        'file_path': file_path,
                        'threat_level': threat_level,
                        'web_strength': self.web_strength[threat_level],
                        'spidey_sense_triggered': threat_level in ['high', 'critical']
                    })
        
        return threats
    
    def _assess_threat_level(self, category: str, pattern: str, match: str) -> str:
        """Assess the threat level using SpideySense algorithms"""
        if category == 'security_threats':
            return 'critical'
        elif category == 'hallucination_indicators':
            return 'high'
        elif category == 'dangerous_commits':
            return 'high'
        elif category == 'suspicious_claims':
            return 'medium'
        else:
            return 'low'

class CodeWatcher(FileSystemEventHandler):
    """File system watcher - Spiderman's eyes on the city"""
    
    def __init__(self, spiderman_agent):
        self.spiderman = spiderman_agent
        self.watched_extensions = {'.py', '.js', '.ts', '.jsx', '.tsx', '.json', '.md', '.yml', '.yaml'}
        self.file_queue = queue.Queue()
    
    def on_modified(self, event):
        if not event.is_directory:
            file_path = Path(event.src_path)
            if file_path.suffix in self.watched_extensions:
                # Thread-safe: put file path in queue for async processing
                self.file_queue.put(('modified', file_path))
    
    def on_created(self, event):
        if not event.is_directory:
            file_path = Path(event.src_path)
            if file_path.suffix in self.watched_extensions:
                # Thread-safe: put file path in queue for async processing
                self.file_queue.put(('created', file_path))

class AgentSpiderman:
    """🕷️ The Amazing Agent Spiderman - Code Guardian of the Digital City"""
    
    def __init__(self):
        self.running = True
        self.spidey_sense = SpideySenseDetector()
        self.suspects_captured = []
        self.webs_deployed = 0
        self.crimes_prevented = 0
        
        # Empire State Building vantage points (directories to monitor)
        self.vantage_points = [
            '.',  # Root directory
            'apps/',
            'scripts/',
            '.devage/',
            'aican/',
            'aicanfly/'
        ]
        
        # Surveillance metrics
        self.metrics = {
            'start_time': time.time(),
            'files_monitored': 0,
            'threats_detected': 0,
            'suspects_captured': 0,
            'handoffs_to_0bs': 0,
            'spidey_sense_activations': 0
        }
        
        # File system observers and queue processing
        self.observers = []
        self.event_handlers = []  # Store handlers to access their queues
        
    async def start_surveillance(self):
        """🕷️ Begin surveillance from Empire State Building"""
        logger.info("🕷️ Agent Spiderman starting surveillance from Empire State Building")
        logger.info("🕸️ SpideySense activated - watching for coding disarray")
        
        # Register signal handlers
        signal.signal(signal.SIGTERM, self._signal_handler)
        signal.signal(signal.SIGINT, self._signal_handler)
        
        # Deploy file system watchers
        await self._deploy_web_watchers()
        
        # Start main surveillance loop
        while self.running:
            try:
                await self._surveillance_cycle()
                await asyncio.sleep(30)  # Patrol every 30 seconds
            except Exception as e:
                logger.error(f"🚨 Surveillance error: {e}")
                await asyncio.sleep(10)
        
        # Cleanup watchers
        self._cleanup_watchers()
        logger.info("🕷️ Agent Spiderman surveillance ended")
    
    async def _deploy_web_watchers(self):
        """Deploy file system watchers across vantage points"""
        for vantage_point in self.vantage_points:
            if Path(vantage_point).exists():
                observer = Observer()
                event_handler = CodeWatcher(self)
                observer.schedule(event_handler, vantage_point, recursive=True)
                observer.start()
                self.observers.append(observer)
                self.event_handlers.append(event_handler)  # Store handler for queue access
                logger.info(f"🕸️ Web deployed at vantage point: {vantage_point}")
    
    async def _surveillance_cycle(self):
        """Main surveillance patrol cycle"""
        cycle_start = time.time()
        
        logger.info(f"🕷️ Patrol #{len(self.suspects_captured) + 1} - Scanning from Empire State Building")
        
        # Process realtime file events from watchdog queues
        await self._process_file_event_queues()
        
        # Active threat scanning
        threats_found = await self._active_threat_scan()
        
        # Process verification integration with 0BS
        integration_check = await self._check_0bs_integration()
        
        # Git activity monitoring
        git_threats = await self._monitor_git_activity()
        
        # Dashboard accuracy verification
        dashboard_suspects = await self._verify_dashboard_accuracy()
        
        # Compile all threats
        all_threats = threats_found + git_threats + dashboard_suspects
        
        # Capture suspects and hand off to 0BS
        if all_threats:
            captured = await self._capture_suspects(all_threats)
            if captured:
                await self._handoff_to_0bs(captured)
        
        # Update metrics
        self.metrics['threats_detected'] += len(all_threats)
        if integration_check['spidey_sense_triggered']:
            self.metrics['spidey_sense_activations'] += 1
        
        # Save surveillance report
        await self._save_surveillance_report({
            'timestamp': datetime.now().isoformat(),
            'patrol_duration': time.time() - cycle_start,
            'threats_detected': len(all_threats),
            'suspects_captured': len([t for t in all_threats if t.get('captured')]),
            'spidey_sense_triggered': any(t.get('spidey_sense_triggered') for t in all_threats),
            'integration_status': integration_check
        })
        
        logger.info(f"🕸️ Patrol complete - {len(all_threats)} threats detected")
    
    async def _process_file_event_queues(self):
        """Process file events from watchdog queues in a thread-safe manner"""
        file_events_processed = 0
        
        for handler in self.event_handlers:
            # Process all queued file events
            while True:
                try:
                    # Non-blocking get with timeout
                    event_type, file_path = handler.file_queue.get_nowait()
                    
                    # Async process the file event
                    threats = await self.investigate_file(file_path)
                    if threats:
                        logger.info(f"🔍 Realtime detection: {len(threats)} threats in {file_path}")
                        # Handle immediate threats
                        for threat in threats:
                            if threat.get('spidey_sense_triggered'):
                                await self._immediate_response(threat)
                    
                    file_events_processed += 1
                    self.metrics['files_monitored'] += 1
                    
                except queue.Empty:
                    # No more events in this handler's queue
                    break
                except Exception as e:
                    logger.error(f"🕷️ Error processing file event: {e}")
                    break
        
        if file_events_processed > 0:
            logger.info(f"🕸️ Processed {file_events_processed} realtime file events")
    
    async def investigate_file(self, file_path: Path):
        """Investigate a specific file for threats"""
        try:
            if file_path.exists() and file_path.stat().st_size < 1024 * 1024:  # Max 1MB
                content = file_path.read_text(encoding='utf-8', errors='ignore')
                threats = self.spidey_sense.detect_threats(content, str(file_path))
                
                if threats:
                    logger.warning(f"🚨 SpideySense detected {len(threats)} threats in {file_path}")
                    for threat in threats:
                        if threat['spidey_sense_triggered']:
                            await self._immediate_response(threat)
                
                return threats
        except Exception as e:
            logger.error(f"🕷️ Investigation failed for {file_path}: {e}")
        
        return []
    
    async def _active_threat_scan(self) -> List[Dict[str, Any]]:
        """Active scanning of critical files"""
        threats = []
        critical_files = [
            'sre-dashboard-deployment/index.html',
            '.devage/latest_verification.json',
            '.devage/enhanced_0bs.log',
            'scripts/test/mandatory_smoke.sh'
        ]
        
        for file_path in critical_files:
            path = Path(file_path)
            if path.exists():
                file_threats = await self.investigate_file(path)
                threats.extend(file_threats)
        
        return threats
    
    async def _check_0bs_integration(self) -> Dict[str, Any]:
        """Verify integration with 0BS Agent"""
        try:
            # Check if 0BS agent is running and generating reports
            obs_log = Path('.devage/enhanced_0bs.log')
            latest_verification = Path('.devage/latest_verification.json')
            
            integration_status = {
                '0bs_running': obs_log.exists() and (time.time() - obs_log.stat().st_mtime) < 120,
                'recent_verification': latest_verification.exists() and (time.time() - latest_verification.stat().st_mtime) < 120,
                'spidey_sense_triggered': False
            }
            
            # Check for recent hallucination alerts
            if latest_verification.exists():
                data = json.loads(latest_verification.read_text())
                accuracy = data.get('overall_accuracy', 1.0)
                if accuracy < 0.8:
                    integration_status['spidey_sense_triggered'] = True
                    integration_status['accuracy_concern'] = accuracy
            
            return integration_status
            
        except Exception as e:
            logger.error(f"🕷️ 0BS integration check failed: {e}")
            return {'error': str(e), 'spidey_sense_triggered': True}
    
    async def _monitor_git_activity(self) -> List[Dict[str, Any]]:
        """Monitor recent git commits for dangerous patterns"""
        threats = []
        try:
            # Get recent git log
            result = subprocess.run(
                ['git', 'log', '--oneline', '-10'],
                capture_output=True, text=True, timeout=10
            )
            
            if result.returncode == 0:
                commits = result.stdout.strip().split('\n')
                for commit in commits:
                    commit_threats = self.spidey_sense.detect_threats(commit, 'git_log')
                    for threat in commit_threats:
                        threat['commit'] = commit
                        threats.append(threat)
            
        except Exception as e:
            logger.error(f"🕷️ Git monitoring failed: {e}")
        
        return threats
    
    async def _verify_dashboard_accuracy(self) -> List[Dict[str, Any]]:
        """Cross-verify dashboard claims with 0BS reports"""
        suspects = []
        try:
            # Get current 0BS verification
            latest_verification = Path('.devage/latest_verification.json')
            if latest_verification.exists():
                verification = json.loads(latest_verification.read_text())
                
                agent_verification = verification.get('agent_verification', {})
                if agent_verification.get('discrepancy_detected', False):
                    suspects.append({
                        'type': 'dashboard_inaccuracy',
                        'threat_level': 'high',
                        'spidey_sense_triggered': True,
                        'details': {
                            'dashboard_claimed': agent_verification.get('dashboard_claimed'),
                            'processes_actual': agent_verification.get('processes_actual'),
                            'accuracy_score': agent_verification.get('accuracy_score')
                        },
                        'file_path': 'sre-dashboard-deployment/index.html'
                    })
        
        except Exception as e:
            logger.error(f"🕷️ Dashboard verification failed: {e}")
        
        return suspects
    
    async def _capture_suspects(self, threats: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Capture suspects using spider webs"""
        captured = []
        
        for threat in threats:
            if threat.get('threat_level') in ['high', 'critical'] or threat.get('spidey_sense_triggered'):
                # Deploy web to capture suspect
                suspect = {
                    **threat,
                    'captured': True,
                    'capture_time': datetime.now().isoformat(),
                    'web_strength_used': threat.get('web_strength', 1),
                    'capture_id': f"spidey-capture-{len(self.suspects_captured) + 1}"
                }
                
                captured.append(suspect)
                self.suspects_captured.append(suspect)
                self.webs_deployed += 1
                
                logger.warning(f"🕸️ SUSPECT CAPTURED: {threat['type']} - Web #{self.webs_deployed}")
        
        return captured
    
    async def _handoff_to_0bs(self, captured_suspects: List[Dict[str, Any]]):
        """Hand off captured suspects to 0BS Agent for interrogation"""
        handoff_report = {
            'timestamp': datetime.now().isoformat(),
            'suspects_count': len(captured_suspects),
            'suspects': captured_suspects,
            'handoff_id': f"spidey-to-0bs-{self.metrics['handoffs_to_0bs'] + 1}",
            'priority': 'HIGH' if any(s.get('threat_level') == 'critical' for s in captured_suspects) else 'MEDIUM'
        }
        
        # Save handoff report for 0BS agent to process
        handoff_file = Path('.devage/spiderman_handoffs.jsonl')
        with open(handoff_file, 'a') as f:
            f.write(json.dumps(handoff_report) + '\n')
        
        self.metrics['handoffs_to_0bs'] += 1
        
        logger.critical(f"🚨 HANDOFF TO 0BS: {len(captured_suspects)} suspects for interrogation")
        logger.info(f"📋 Handoff report saved: {handoff_report['handoff_id']}")
    
    async def _immediate_response(self, threat: Dict[str, Any]):
        """Immediate response to critical SpideySense activations"""
        logger.critical(f"🚨 SPIDEY-SENSE ACTIVATED: {threat['type']} detected!")
        logger.critical(f"🎯 Target: {threat['file_path']}:{threat.get('line_number', 'unknown')}")
        logger.critical(f"🕸️ Pattern: {threat['match']}")
        
        # Immediate alert to dashboard/monitoring system
        alert = {
            'timestamp': datetime.now().isoformat(),
            'alert_type': 'SPIDEY_SENSE_CRITICAL',
            'threat': threat,
            'response_time': 'IMMEDIATE',
            'action_taken': 'THREAT_LOGGED_AND_MONITORED'
        }
        
        # Save immediate alert
        alert_file = Path('.devage/spidey_alerts.jsonl')
        with open(alert_file, 'a') as f:
            f.write(json.dumps(alert) + '\n')
    
    async def _save_surveillance_report(self, report: Dict[str, Any]):
        """Save surveillance patrol report"""
        report['metrics'] = self.metrics
        
        # Save to log file
        reports_file = Path('.devage/spiderman_reports.jsonl')
        with open(reports_file, 'a') as f:
            f.write(json.dumps(report) + '\n')
        
        # Update latest status
        status_file = Path('.devage/spiderman_status.json')
        with open(status_file, 'w') as f:
            json.dump({
                'agent': 'spiderman',
                'status': 'active',
                'location': 'Empire State Building',
                'last_patrol': report['timestamp'],
                'uptime': time.time() - self.metrics['start_time'],
                'suspects_captured': len(self.suspects_captured),
                'webs_deployed': self.webs_deployed,
                'spidey_sense_activations': self.metrics['spidey_sense_activations']
            }, f, indent=2)
    
    def _cleanup_watchers(self):
        """Clean up file system watchers"""
        for observer in self.observers:
            observer.stop()
            observer.join()
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully"""
        logger.info(f"🕷️ Agent Spiderman received signal {signum}, ending surveillance...")
        self.running = False

async def main():
    """🕷️ Main entry point for Agent Spiderman"""
    spiderman = AgentSpiderman()
    
    # Create required directories
    Path('.devage').mkdir(exist_ok=True)
    
    try:
        await spiderman.start_surveillance()
    except KeyboardInterrupt:
        logger.info("🛑 Agent Spiderman surveillance interrupted by user")
    except Exception as e:
        logger.error(f"❌ Agent Spiderman fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    logger.info("🕷️ With great power comes great responsibility...")
    asyncio.run(main())