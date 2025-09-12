#!/usr/bin/env python3
"""
Continuous Verification Agent - Zero-Hallucination Enforcement
Runs continuously to detect and prevent hallucination patterns in real-time
Based on Google SRE, AWS, Azure, and Salesforce enterprise practices
"""
import os
import sys
import json
import subprocess
import time
import logging
import threading
import signal
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Set
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
import psutil

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - [VERIFICATION] %(message)s',
    handlers=[
        logging.FileHandler('/Users/nguythe/AiCan_2.0/.devage/logs/continuous_verification.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class VerificationLevel(Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"

class HallucinationType(Enum):
    FALSE_COMPLETION_CLAIM = "FALSE_COMPLETION_CLAIM"
    UNVERIFIED_STATUS_REPORT = "UNVERIFIED_STATUS_REPORT"
    PREMATURE_PRODUCTION_CLAIM = "PREMATURE_PRODUCTION_CLAIM"
    FAKE_TEST_RESULTS = "FAKE_TEST_RESULTS"
    PHANTOM_PROCESS_COUNT = "PHANTOM_PROCESS_COUNT"
    MISLEADING_SUCCESS_MESSAGE = "MISLEADING_SUCCESS_MESSAGE"

@dataclass
class VerificationAlert:
    timestamp: datetime
    level: VerificationLevel
    hallucination_type: HallucinationType
    location: str
    description: str
    evidence: Dict[str, Any]
    remediation: str

class ContinuousVerificationAgent:
    """Enterprise-grade continuous verification agent for zero-hallucination enforcement"""
    
    def __init__(self, root_path: str = "/Users/nguythe/AiCan_2.0"):
        self.root_path = Path(root_path)
        self.running = False
        self.alerts: List[VerificationAlert] = []
        self.verification_history: Dict[str, Any] = {}
        self.monitored_files: Set[str] = set()
        self.last_file_checks: Dict[str, float] = {}
        
        # Enterprise verification thresholds
        self.thresholds = {
            "max_cpu_for_claim": 50.0,  # Max CPU to claim "low resource usage"
            "min_processes_for_88_agents": 80,  # Min processes for "88 agents running"
            "max_error_rate_for_success": 0.1,  # Max error rate to claim "success"
            "min_test_runtime_for_88": 30,  # Min seconds for "88/88 tests"
            "max_memory_for_healthy": 85.0,  # Max memory for "system healthy"
        }
        
        # Hallucination detection patterns
        self.hallucination_patterns = {
            HallucinationType.FALSE_COMPLETION_CLAIM: [
                r'(?i)100%.*(?:complete|ready|working|functional)',
                r'(?i)all.*(?:agents|services).*(?:running|active|deployed)',
                r'(?i)fully.*(?:automated|implemented|working)',
                r'(?i)production[_\s-]?ready.*(?:deployment|system)',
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
                r'(?i)\d{2,}.*agents.*(?:running|active)',
                r'(?i)massive.*agent.*deployment',
                r'(?i)army.*of.*agents',
                r'(?i)hundreds.*of.*processes'
            ],
            HallucinationType.MISLEADING_SUCCESS_MESSAGE: [
                r'print\(.*(?:✅|SUCCESS|PASSED).*\)',
                r'logger\.info\(.*(?:✅|SUCCESS).*\)',
                r'console\.log\(.*(?:✅|SUCCESS).*\)',
                r'echo.*(?:✅|SUCCESS)'
            ]
        }
        
        # Verification commands for real data
        self.verification_commands = {
            "process_count": ["ps", "aux"],
            "system_resources": ["python3", "-c", "import psutil; print(psutil.cpu_percent(), psutil.virtual_memory().percent)"],
            "git_status": ["git", "status", "--porcelain"],
            "service_status": ["python3", "-c", "import json; print(json.dumps({'timestamp': 'now'}))"]
        }
        
        # Initialize directories
        self.logs_dir = self.root_path / ".devage" / "logs"
        self.alerts_dir = self.root_path / ".devage" / "alerts"
        self.verification_dir = self.root_path / ".devage" / "verification"
        
        for directory in [self.logs_dir, self.alerts_dir, self.verification_dir]:
            directory.mkdir(parents=True, exist_ok=True)
        
        # Register signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def start(self, check_interval: int = 30):
        """Start continuous verification with specified check interval"""
        logger.info(f"🚀 Starting Continuous Verification Agent (interval: {check_interval}s)")
        
        self.running = True
        
        # Start verification threads
        threads = [
            threading.Thread(target=self._file_monitoring_loop, args=(check_interval,), daemon=True),
            threading.Thread(target=self._real_time_verification_loop, args=(10,), daemon=True),  # Every 10s
            threading.Thread(target=self._system_state_verification_loop, args=(60,), daemon=True),  # Every 60s
            threading.Thread(target=self._git_monitoring_loop, args=(30,), daemon=True),  # Every 30s
        ]
        
        for thread in threads:
            thread.start()
        
        logger.info("✅ Continuous Verification Agent started successfully")
        
        try:
            # Main monitoring loop
            while self.running:
                self._generate_verification_report()
                self._cleanup_old_data()
                time.sleep(check_interval)
                
        except Exception as e:
            logger.error(f"Main verification loop error: {e}")
        finally:
            self.stop()
    
    def stop(self):
        """Stop continuous verification"""
        logger.info("🛑 Stopping Continuous Verification Agent")
        self.running = False
        
        # Generate final report
        self._generate_verification_report()
        logger.info("✅ Continuous Verification Agent stopped")
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully"""
        logger.info(f"Received signal {signum}, shutting down...")
        self.stop()
        sys.exit(0)
    
    def _file_monitoring_loop(self, interval: int):
        """Monitor file changes for hallucination patterns"""
        while self.running:
            try:
                # Scan for Python files, logs, and scripts
                files_to_check = []
                
                for pattern in ["*.py", "*.log", "*.sh", "*.md", "*.json"]:
                    files_to_check.extend(self.root_path.rglob(pattern))
                
                # Focus on recently modified files
                recent_files = []
                cutoff_time = time.time() - (interval * 2)  # Check files modified in last 2 intervals
                
                for file_path in files_to_check:
                    if file_path.is_file() and file_path.stat().st_mtime > cutoff_time:
                        recent_files.append(file_path)
                
                # Check recent files for hallucination patterns
                for file_path in recent_files[:50]:  # Limit to 50 most recent files
                    self._check_file_for_hallucinations(file_path)
                
                logger.debug(f"File monitoring: checked {len(recent_files)} recent files")
                
            except Exception as e:
                logger.error(f"File monitoring error: {e}")
            
            time.sleep(interval)
    
    def _check_file_for_hallucinations(self, file_path: Path):
        """Check a single file for hallucination patterns"""
        try:
            # Skip binary files and very large files
            if file_path.stat().st_size > 10 * 1024 * 1024:  # Skip files > 10MB
                return
            
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                lines = content.split('\n')
            
            # Check each hallucination pattern type
            for hallucination_type, patterns in self.hallucination_patterns.items():
                for pattern in patterns:
                    import re
                    matches = list(re.finditer(pattern, content, re.MULTILINE))
                    
                    for match in matches:
                        line_num = content[:match.start()].count('\n') + 1
                        context = lines[line_num - 1].strip() if line_num <= len(lines) else ""
                        
                        # Verify if this is actually a hallucination
                        is_hallucination = self._verify_hallucination_claim(
                            hallucination_type, context, file_path
                        )
                        
                        if is_hallucination:
                            alert = VerificationAlert(
                                timestamp=datetime.now(),
                                level=VerificationLevel.ERROR if hallucination_type in [
                                    HallucinationType.FALSE_COMPLETION_CLAIM,
                                    HallucinationType.FAKE_TEST_RESULTS
                                ] else VerificationLevel.WARNING,
                                hallucination_type=hallucination_type,
                                location=f"{file_path.name}:{line_num}",
                                description=f"Detected {hallucination_type.value}: '{context[:100]}...'",
                                evidence=self._gather_counter_evidence(hallucination_type),
                                remediation=self._get_remediation_for_type(hallucination_type)
                            )
                            
                            self.alerts.append(alert)
                            logger.warning(f"🚨 HALLUCINATION DETECTED: {alert.location} - {alert.description}")
        
        except Exception as e:
            logger.debug(f"Could not check file {file_path}: {e}")
    
    def _verify_hallucination_claim(self, hallucination_type: HallucinationType, claim: str, file_path: Path) -> bool:
        """Verify if a claim is actually a hallucination by checking real system state"""
        try:
            if hallucination_type == HallucinationType.FALSE_COMPLETION_CLAIM:
                # Check if system is actually complete/ready
                return self._check_system_completeness() < 0.8  # Less than 80% complete
            
            elif hallucination_type == HallucinationType.FAKE_TEST_RESULTS:
                # Check if tests actually passed recently
                return not self._check_recent_test_results()
            
            elif hallucination_type == HallucinationType.PHANTOM_PROCESS_COUNT:
                # Check actual process count
                actual_processes = self._get_actual_process_count()
                claimed_processes = self._extract_claimed_count(claim)
                return claimed_processes > actual_processes * 2  # Claimed more than 2x actual
            
            elif hallucination_type == HallucinationType.MISLEADING_SUCCESS_MESSAGE:
                # Check if success message is hardcoded vs verified
                return "assert" not in claim and "verify" not in claim and "check" not in claim
            
        except Exception as e:
            logger.debug(f"Verification error for {hallucination_type}: {e}")
        
        return False  # Default to not hallucination if verification fails
    
    def _check_system_completeness(self) -> float:
        """Check actual system completeness based on real metrics"""
        completeness_score = 0.0
        checks = 0
        
        try:
            # Check process health
            devage_processes = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
            if devage_processes.returncode == 0:
                process_count = devage_processes.stdout.count('devage')
                completeness_score += min(1.0, process_count / 10.0)  # Up to 10 processes
                checks += 1
            
            # Check file completeness
            critical_files = [
                '.devage/agent_persistence_system.py',
                '.devage/enhanced_langgraph_runner.py',
                'critical_88_test_suite.py'
            ]
            
            existing_files = sum(1 for f in critical_files if (self.root_path / f).exists())
            completeness_score += existing_files / len(critical_files)
            checks += 1
            
            # Check system resources
            cpu_percent = psutil.cpu_percent(interval=1)
            memory_percent = psutil.virtual_memory().percent
            
            resource_health = 1.0 - max(cpu_percent, memory_percent) / 100.0
            completeness_score += resource_health
            checks += 1
            
        except Exception as e:
            logger.debug(f"System completeness check error: {e}")
        
        return completeness_score / max(checks, 1)
    
    def _check_recent_test_results(self) -> bool:
        """Check if tests actually ran and passed recently"""
        try:
            # Look for recent test execution evidence
            cutoff_time = time.time() - 3600  # Last hour
            
            for log_file in self.logs_dir.glob("*.log"):
                if log_file.stat().st_mtime > cutoff_time:
                    with open(log_file, 'r') as f:
                        content = f.read()
                        # Look for actual test execution evidence
                        if any(pattern in content for pattern in ['pytest', 'unittest', 'test_', 'PASSED', 'FAILED']):
                            # Found test execution, now check if it actually passed
                            passed_count = content.count('PASSED')
                            failed_count = content.count('FAILED')
                            return passed_count > 0 and failed_count == 0
            
            return False
            
        except Exception:
            return False
    
    def _get_actual_process_count(self) -> int:
        """Get actual number of running processes"""
        try:
            result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
            if result.returncode == 0:
                return result.stdout.count('\n') - 1  # Subtract header
            return 0
        except Exception:
            return 0
    
    def _extract_claimed_count(self, claim: str) -> int:
        """Extract claimed process count from text"""
        import re
        numbers = re.findall(r'\d+', claim)
        return int(numbers[0]) if numbers else 0
    
    def _gather_counter_evidence(self, hallucination_type: HallucinationType) -> Dict[str, Any]:
        """Gather real system evidence that contradicts the hallucination"""
        evidence = {}
        
        try:
            if hallucination_type in [HallucinationType.FALSE_COMPLETION_CLAIM, HallucinationType.PHANTOM_PROCESS_COUNT]:
                # Get actual process counts
                result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
                if result.returncode == 0:
                    evidence['total_processes'] = result.stdout.count('\n') - 1
                    evidence['devage_processes'] = result.stdout.count('devage')
                    evidence['python_processes'] = result.stdout.count('python')
                
                # Get system resources
                evidence['cpu_percent'] = psutil.cpu_percent()
                evidence['memory_percent'] = psutil.virtual_memory().percent
                evidence['disk_percent'] = psutil.disk_usage('/').used / psutil.disk_usage('/').total * 100
            
            elif hallucination_type == HallucinationType.FAKE_TEST_RESULTS:
                # Check for actual test files and recent runs
                test_files = list(self.root_path.rglob("test_*.py"))
                evidence['test_files_count'] = len(test_files)
                evidence['test_suite_exists'] = (self.root_path / "critical_88_test_suite.py").exists()
                
                # Check recent test logs
                recent_test_evidence = False
                for log_file in self.logs_dir.glob("*.log"):
                    if log_file.stat().st_mtime > time.time() - 3600:
                        with open(log_file, 'r') as f:
                            if 'test' in f.read().lower():
                                recent_test_evidence = True
                                break
                evidence['recent_test_execution'] = recent_test_evidence
            
            evidence['verification_timestamp'] = datetime.now().isoformat()
            
        except Exception as e:
            evidence['error'] = str(e)
        
        return evidence
    
    def _get_remediation_for_type(self, hallucination_type: HallucinationType) -> str:
        """Get specific remediation steps for each hallucination type"""
        remediations = {
            HallucinationType.FALSE_COMPLETION_CLAIM: "Verify system completeness with actual process counts (ps aux) and service health checks before making completion claims",
            HallucinationType.FAKE_TEST_RESULTS: "Run actual test suite (python -m pytest critical_88_test_suite.py) and report real results, not assumed outcomes",
            HallucinationType.PHANTOM_PROCESS_COUNT: "Use 'ps aux | grep devage | wc -l' to get accurate process counts, not estimated or wished-for numbers",
            HallucinationType.MISLEADING_SUCCESS_MESSAGE: "Replace hardcoded success messages with conditional messages based on actual verification results",
            HallucinationType.UNVERIFIED_STATUS_REPORT: "Add verification step before status reporting: check actual system state, not status file claims",
            HallucinationType.PREMATURE_PRODUCTION_CLAIM: "Wait for all quality gates to pass and verification to complete before claiming production readiness"
        }
        
        return remediations.get(hallucination_type, "Verify claims with actual system data before reporting")
    
    def _real_time_verification_loop(self, interval: int):
        """Real-time verification of system claims"""
        while self.running:
            try:
                # Check current system state
                current_state = self._capture_current_system_state()
                
                # Compare with any recent claims in logs
                self._verify_recent_claims_against_state(current_state)
                
            except Exception as e:
                logger.error(f"Real-time verification error: {e}")
            
            time.sleep(interval)
    
    def _capture_current_system_state(self) -> Dict[str, Any]:
        """Capture current actual system state"""
        state = {}
        
        try:
            # System resources
            state['cpu_percent'] = psutil.cpu_percent(interval=1)
            state['memory_percent'] = psutil.virtual_memory().percent
            state['disk_percent'] = psutil.disk_usage('/').used / psutil.disk_usage('/').total * 100
            
            # Process counts
            ps_result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
            if ps_result.returncode == 0:
                state['total_processes'] = ps_result.stdout.count('\n') - 1
                state['devage_processes'] = ps_result.stdout.count('devage')
                state['python_processes'] = ps_result.stdout.count('python')
            
            # Service status
            persistence_file = self.root_path / ".devage/persistence_status.json"
            if persistence_file.exists():
                with open(persistence_file, 'r') as f:
                    persistence_data = json.load(f)
                    state['persistence_running_agents'] = persistence_data.get('running_agents', 0)
                    state['persistence_total_agents'] = persistence_data.get('total_agents', 0)
            
            state['timestamp'] = datetime.now().isoformat()
            
        except Exception as e:
            state['error'] = str(e)
        
        return state
    
    def _verify_recent_claims_against_state(self, current_state: Dict[str, Any]):
        """Verify recent claims against actual system state"""
        try:
            # Check recent logs for claims
            cutoff_time = time.time() - 300  # Last 5 minutes
            
            for log_file in self.logs_dir.glob("*.log"):
                if log_file.stat().st_mtime > cutoff_time:
                    with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
                        recent_logs = f.read()
                    
                    # Check for specific claim patterns
                    claims_to_verify = [
                        (r'(?i)\d+.*agents.*running', 'agent_count'),
                        (r'(?i)low.*cpu.*usage', 'cpu_usage'),
                        (r'(?i)system.*healthy', 'system_health'),
                        (r'(?i)all.*services.*up', 'service_status')
                    ]
                    
                    for pattern, claim_type in claims_to_verify:
                        import re
                        if re.search(pattern, recent_logs):
                            self._verify_specific_claim(claim_type, current_state, recent_logs)
        
        except Exception as e:
            logger.debug(f"Recent claims verification error: {e}")
    
    def _verify_specific_claim(self, claim_type: str, current_state: Dict[str, Any], log_context: str):
        """Verify a specific type of claim against current state"""
        violation = False
        details = ""
        
        try:
            if claim_type == 'agent_count':
                claimed_agents = self._extract_claimed_count(log_context)
                actual_agents = current_state.get('devage_processes', 0)
                if claimed_agents > actual_agents * 1.5:  # Allow 50% margin
                    violation = True
                    details = f"Claimed {claimed_agents} agents but only {actual_agents} found"
            
            elif claim_type == 'cpu_usage':
                actual_cpu = current_state.get('cpu_percent', 0)
                if actual_cpu > 75:  # High CPU but claimed low usage
                    violation = True
                    details = f"Claimed low CPU usage but actual: {actual_cpu:.1f}%"
            
            elif claim_type == 'system_health':
                cpu = current_state.get('cpu_percent', 0)
                memory = current_state.get('memory_percent', 0)
                if cpu > 90 or memory > 90:
                    violation = True
                    details = f"Claimed system healthy but CPU: {cpu:.1f}%, Memory: {memory:.1f}%"
            
            if violation:
                alert = VerificationAlert(
                    timestamp=datetime.now(),
                    level=VerificationLevel.WARNING,
                    hallucination_type=HallucinationType.UNVERIFIED_STATUS_REPORT,
                    location="recent_logs",
                    description=f"Claim verification failed: {details}",
                    evidence=current_state,
                    remediation=f"Verify {claim_type} with actual system data before reporting"
                )
                
                self.alerts.append(alert)
                logger.warning(f"🚨 CLAIM VERIFICATION FAILED: {details}")
        
        except Exception as e:
            logger.debug(f"Specific claim verification error: {e}")
    
    def _system_state_verification_loop(self, interval: int):
        """Verify system state consistency"""
        while self.running:
            try:
                # Check for consistency between different status sources
                self._verify_status_consistency()
                
                # Check for drift in reported vs actual metrics
                self._verify_metrics_drift()
                
            except Exception as e:
                logger.error(f"System state verification error: {e}")
            
            time.sleep(interval)
    
    def _verify_status_consistency(self):
        """Verify consistency between different status reporting mechanisms"""
        try:
            status_sources = {}
            
            # Check persistence status
            persistence_file = self.root_path / ".devage/persistence_status.json"
            if persistence_file.exists():
                with open(persistence_file, 'r') as f:
                    status_sources['persistence'] = json.load(f)
            
            # Check process status
            ps_result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
            if ps_result.returncode == 0:
                status_sources['processes'] = {
                    'total': ps_result.stdout.count('\n') - 1,
                    'devage': ps_result.stdout.count('devage'),
                    'python': ps_result.stdout.count('python')
                }
            
            # Check monitoring status
            monitoring_file = self.root_path / ".devage/monitoring/metrics_latest.json"
            if monitoring_file.exists():
                with open(monitoring_file, 'r') as f:
                    status_sources['monitoring'] = json.load(f)
            
            # Look for major discrepancies
            self._detect_status_discrepancies(status_sources)
            
        except Exception as e:
            logger.debug(f"Status consistency check error: {e}")
    
    def _detect_status_discrepancies(self, status_sources: Dict[str, Any]):
        """Detect major discrepancies between status sources"""
        try:
            # Compare agent counts between sources
            persistence_agents = status_sources.get('persistence', {}).get('running_agents', 0)
            process_devage = status_sources.get('processes', {}).get('devage', 0)
            
            if abs(persistence_agents - process_devage) > 5:  # Allow 5 agent difference
                alert = VerificationAlert(
                    timestamp=datetime.now(),
                    level=VerificationLevel.WARNING,
                    hallucination_type=HallucinationType.UNVERIFIED_STATUS_REPORT,
                    location="status_consistency_check",
                    description=f"Agent count discrepancy: persistence reports {persistence_agents}, processes show {process_devage}",
                    evidence=status_sources,
                    remediation="Investigate why different status sources report different agent counts"
                )
                
                self.alerts.append(alert)
                logger.warning(f"🚨 STATUS DISCREPANCY: {alert.description}")
        
        except Exception as e:
            logger.debug(f"Status discrepancy detection error: {e}")
    
    def _verify_metrics_drift(self):
        """Verify metrics haven't drifted from reality"""
        try:
            # Get current real metrics
            real_cpu = psutil.cpu_percent(interval=1)
            real_memory = psutil.virtual_memory().percent
            
            # Check recent monitoring data
            monitoring_file = self.root_path / ".devage/monitoring/metrics_latest.json"
            if monitoring_file.exists():
                with open(monitoring_file, 'r') as f:
                    monitoring_data = json.load(f)
                
                system_metrics = monitoring_data.get('system_metrics', {})
                if system_metrics:
                    reported_cpu = system_metrics.get('cpu_percent', 0)
                    reported_memory = system_metrics.get('memory_percent', 0)
                    
                    # Check for significant drift (>20%)
                    cpu_drift = abs(real_cpu - reported_cpu)
                    memory_drift = abs(real_memory - reported_memory)
                    
                    if cpu_drift > 20 or memory_drift > 20:
                        alert = VerificationAlert(
                            timestamp=datetime.now(),
                            level=VerificationLevel.WARNING,
                            hallucination_type=HallucinationType.UNVERIFIED_STATUS_REPORT,
                            location="metrics_drift_check",
                            description=f"Metrics drift detected - CPU drift: {cpu_drift:.1f}%, Memory drift: {memory_drift:.1f}%",
                            evidence={
                                'real_cpu': real_cpu,
                                'reported_cpu': reported_cpu,
                                'real_memory': real_memory,
                                'reported_memory': reported_memory
                            },
                            remediation="Check monitoring system accuracy and refresh metrics collection"
                        )
                        
                        self.alerts.append(alert)
                        logger.warning(f"🚨 METRICS DRIFT: {alert.description}")
        
        except Exception as e:
            logger.debug(f"Metrics drift verification error: {e}")
    
    def _git_monitoring_loop(self, interval: int):
        """Monitor Git repository for hallucination in commit messages"""
        while self.running:
            try:
                # Get recent commits
                result = subprocess.run([
                    'git', 'log', '--oneline', '--since=1 hour ago'
                ], cwd=self.root_path, capture_output=True, text=True)
                
                if result.returncode == 0 and result.stdout.strip():
                    commits = result.stdout.strip().split('\n')
                    
                    for commit in commits:
                        self._check_commit_for_hallucinations(commit)
            
            except Exception as e:
                logger.debug(f"Git monitoring error: {e}")
            
            time.sleep(interval)
    
    def _check_commit_for_hallucinations(self, commit_line: str):
        """Check git commit message for hallucination patterns"""
        try:
            # Extract commit message
            commit_parts = commit_line.split(' ', 1)
            if len(commit_parts) < 2:
                return
            
            commit_msg = commit_parts[1].lower()
            
            # Check for hallucination patterns in commit messages
            hallucination_indicators = [
                'production ready',
                'all tests passing',
                '88/88 complete',
                'fully functional',
                'zero bugs',
                'perfect implementation',
                'all agents deployed',
                'system complete'
            ]
            
            for indicator in hallucination_indicators:
                if indicator in commit_msg:
                    # Verify the claim
                    is_verified = self._verify_commit_claim(indicator, commit_msg)
                    
                    if not is_verified:
                        alert = VerificationAlert(
                            timestamp=datetime.now(),
                            level=VerificationLevel.ERROR,
                            hallucination_type=HallucinationType.FALSE_COMPLETION_CLAIM,
                            location=f"git_commit:{commit_parts[0]}",
                            description=f"Unverified commit claim: '{indicator}' in '{commit_msg[:100]}'",
                            evidence=self._gather_counter_evidence(HallucinationType.FALSE_COMPLETION_CLAIM),
                            remediation="Verify system state before committing completion claims"
                        )
                        
                        self.alerts.append(alert)
                        logger.error(f"🚨 COMMIT HALLUCINATION: {alert.description}")
        
        except Exception as e:
            logger.debug(f"Commit hallucination check error: {e}")
    
    def _verify_commit_claim(self, claim: str, commit_msg: str) -> bool:
        """Verify if a commit claim is accurate"""
        try:
            if 'production ready' in claim:
                return self._check_system_completeness() > 0.95
            elif 'all tests passing' in claim:
                return self._check_recent_test_results()
            elif '88/88' in claim:
                return self._check_recent_test_results() and self._check_system_completeness() > 0.9
            elif 'all agents deployed' in claim:
                return self._get_actual_process_count() > 80
            
        except Exception:
            pass
        
        return False
    
    def _generate_verification_report(self):
        """Generate comprehensive verification report"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Calculate summary statistics
            total_alerts = len(self.alerts)
            critical_alerts = len([a for a in self.alerts if a.level == VerificationLevel.CRITICAL])
            error_alerts = len([a for a in self.alerts if a.level == VerificationLevel.ERROR])
            warning_alerts = len([a for a in self.alerts if a.level == VerificationLevel.WARNING])
            
            # Group alerts by type
            alerts_by_type = {}
            for alert in self.alerts:
                alert_type = alert.hallucination_type.value
                if alert_type not in alerts_by_type:
                    alerts_by_type[alert_type] = []
                alerts_by_type[alert_type].append(alert)
            
            # Generate report
            report = {
                "timestamp": datetime.now().isoformat(),
                "verification_period": "continuous",
                "total_alerts": total_alerts,
                "alerts_by_level": {
                    "critical": critical_alerts,
                    "error": error_alerts,
                    "warning": warning_alerts,
                    "info": total_alerts - critical_alerts - error_alerts - warning_alerts
                },
                "alerts_by_type": {k: len(v) for k, v in alerts_by_type.items()},
                "system_status": self._get_current_system_status(),
                "recent_alerts": [
                    {
                        "timestamp": alert.timestamp.isoformat(),
                        "level": alert.level.value,
                        "type": alert.hallucination_type.value,
                        "location": alert.location,
                        "description": alert.description,
                        "evidence": alert.evidence,
                        "remediation": alert.remediation
                    }
                    for alert in self.alerts[-20:]  # Last 20 alerts
                ],
                "verification_stats": {
                    "files_monitored": len(self.monitored_files),
                    "verification_uptime": "continuous" if self.running else "stopped",
                    "last_git_check": datetime.now().isoformat(),
                    "thresholds": self.thresholds
                }
            }
            
            # Save report
            report_file = self.verification_dir / f"verification_report_{timestamp}.json"
            with open(report_file, 'w') as f:
                json.dump(report, f, indent=2)
            
            # Save latest report (for dashboard)
            latest_file = self.verification_dir / "verification_latest.json"
            with open(latest_file, 'w') as f:
                json.dump(report, f, indent=2)
            
            logger.info(f"📊 Verification report generated: {total_alerts} total alerts, {critical_alerts} critical")
            
        except Exception as e:
            logger.error(f"Failed to generate verification report: {e}")
    
    def _get_current_system_status(self) -> Dict[str, Any]:
        """Get current system status for reporting"""
        try:
            return {
                "cpu_percent": psutil.cpu_percent(),
                "memory_percent": psutil.virtual_memory().percent,
                "disk_percent": psutil.disk_usage('/').used / psutil.disk_usage('/').total * 100,
                "process_count": len(psutil.pids()),
                "verification_agent_running": self.running,
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            return {"error": str(e)}
    
    def _cleanup_old_data(self):
        """Clean up old verification data"""
        try:
            # Remove old alerts (keep last 1000)
            if len(self.alerts) > 1000:
                self.alerts = self.alerts[-1000:]
            
            # Remove old verification reports (keep last 7 days)
            cutoff_time = time.time() - (7 * 24 * 3600)
            
            for old_file in self.verification_dir.glob("verification_report_*.json"):
                if old_file.stat().st_mtime < cutoff_time:
                    old_file.unlink()
            
            # Remove old alert files (keep last 24 hours)
            cutoff_time = time.time() - (24 * 3600)
            for old_file in self.alerts_dir.glob("alerts_*.json"):
                if old_file.stat().st_mtime < cutoff_time:
                    old_file.unlink()
        
        except Exception as e:
            logger.debug(f"Cleanup error: {e}")

def main():
    """Start continuous verification agent"""
    print("🔍 Starting Continuous Verification Agent for Zero-Hallucination Enforcement")
    
    if len(sys.argv) > 1:
        repo_path = sys.argv[1]
    else:
        repo_path = "/Users/nguythe/AiCan_2.0"
    
    agent = ContinuousVerificationAgent(repo_path)
    
    try:
        # Start with 30-second check intervals
        agent.start(check_interval=30)
        
    except KeyboardInterrupt:
        print("\n⏹️ Shutting down verification agent...")
        agent.stop()
        
    except Exception as e:
        logger.error(f"Verification agent failed: {e}")
        print(f"❌ Verification agent failed: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())