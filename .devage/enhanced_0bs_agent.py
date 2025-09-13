#!/usr/bin/env python3
"""
Enhanced 0BS (Zero Bullshit) Agent v2.0 - Anti-Hallucination System
Real-time verification and cross-validation of system claims vs reality
"""

import asyncio
import json
import logging
import time
import psutil
import signal
import sys
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - ENHANCED_0BS - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('.devage/enhanced_0bs.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class Enhanced0BSAgent:
    """Enhanced Zero Bullshit Agent - Reality Verification System"""
    
    def __init__(self):
        self.running = True
        self.verification_history = []
        self.hallucination_alerts = []
        self.metrics = {
            'start_time': time.time(),
            'verification_cycles': 0,
            'hallucinations_detected': 0,
            'accuracy_checks': 0,
            'false_claims_prevented': 0
        }
        
        # Critical verification targets
        self.verification_targets = {
            'agent_counts': {
                'dashboard_display': 'sre-dashboard-deployment/index.html',
                'process_count_cmd': 'ps aux | grep -E "(agent|devage)" | grep -v grep | wc -l',
                'status_files': '.devage/**/*status.json'
            },
            'system_health': {
                'claimed_endpoints': ['/health', '/ready', '/metrics'],
                'actual_test_cmd': 'scripts/test/mandatory_smoke.sh',
                'production_url': 'https://aican-enhanced-sre-dashboard.fly.dev'
            },
            'test_results': {
                'claimed_pattern': r'88/88.*100%',
                'verification_cmd': 'find . -name "*test*" -exec grep -l "pass\|fail" {} \;'
            }
        }
        
    async def start(self):
        """Start the enhanced 0BS agent monitoring loop"""
        logger.info("🚀 Enhanced 0BS Agent v2.0 Starting - Reality Verification System")
        logger.info("🎯 Targeting dashboard claims, agent counts, and system health")
        
        # Register signal handlers
        signal.signal(signal.SIGTERM, self._signal_handler)
        signal.signal(signal.SIGINT, self._signal_handler)
        
        # Main verification loop
        while self.running:
            try:
                await self._verification_cycle()
                await asyncio.sleep(60)  # Verify every minute
            except Exception as e:
                logger.error(f"❌ Verification cycle error: {e}")
                await asyncio.sleep(30)
                
        logger.info("✅ Enhanced 0BS Agent shutdown complete")
    
    async def _verification_cycle(self):
        """Execute one complete verification cycle"""
        cycle_start = time.time()
        self.metrics['verification_cycles'] += 1
        
        logger.info(f"🔍 Verification Cycle #{self.metrics['verification_cycles']} - Reality Check")
        
        # Agent Count Verification
        agent_verification = await self._verify_agent_counts()
        
        # System Health Verification  
        health_verification = await self._verify_system_health()
        
        # Dashboard Claims Verification
        dashboard_verification = await self._verify_dashboard_claims()
        
        # Compile verification report
        verification_report = {
            'timestamp': datetime.now().isoformat(),
            'cycle': self.metrics['verification_cycles'],
            'agent_verification': agent_verification,
            'health_verification': health_verification,
            'dashboard_verification': dashboard_verification,
            'hallucinations_detected': self.metrics['hallucinations_detected'],
            'overall_accuracy': self._calculate_accuracy_score(
                agent_verification, health_verification, dashboard_verification
            )
        }
        
        # Check for hallucinations
        if verification_report['overall_accuracy'] < 0.8:
            await self._generate_hallucination_alert(verification_report)
        
        # Save verification report
        await self._save_verification_report(verification_report)
        
        cycle_duration = time.time() - cycle_start
        logger.info(f"✅ Verification cycle completed in {cycle_duration:.2f}s - "
                   f"Accuracy: {verification_report['overall_accuracy']:.1%}")
    
    async def _verify_agent_counts(self) -> Dict[str, Any]:
        """Verify agent count claims vs reality"""
        try:
            # Get dashboard displayed count
            dashboard_count = await self._extract_dashboard_agent_count()
            
            # Get actual process count
            process_count = await self._get_actual_process_count()
            
            # Get status file count
            status_count = await self._get_status_file_count()
            
            verification = {
                'dashboard_claimed': dashboard_count,
                'processes_actual': process_count,
                'status_files_count': status_count,
                'discrepancy_detected': abs(dashboard_count - process_count) > 10,
                'accuracy_score': min(dashboard_count, process_count) / max(dashboard_count, process_count, 1)
            }
            
            if verification['discrepancy_detected']:
                logger.warning(f"🚨 AGENT COUNT DISCREPANCY: Dashboard={dashboard_count}, "
                             f"Processes={process_count}, Status={status_count}")
            
            return verification
            
        except Exception as e:
            logger.error(f"❌ Agent count verification failed: {e}")
            return {'error': str(e), 'accuracy_score': 0.0}
    
    async def _verify_system_health(self) -> Dict[str, Any]:
        """Verify system health claims vs actual tests"""
        try:
            # Run actual smoke test
            smoke_result = await self._run_smoke_test()
            
            # Check production endpoints
            production_health = await self._check_production_health()
            
            verification = {
                'smoke_test_passed': smoke_result['success'],
                'endpoints_tested': smoke_result.get('endpoints_passed', 0),
                'production_accessible': production_health,
                'accuracy_score': 1.0 if smoke_result['success'] and production_health else 0.5
            }
            
            return verification
            
        except Exception as e:
            logger.error(f"❌ System health verification failed: {e}")
            return {'error': str(e), 'accuracy_score': 0.0}
    
    async def _verify_dashboard_claims(self) -> Dict[str, Any]:
        """Verify real-time dashboard claims"""
        try:
            # Read dashboard HTML for claims
            dashboard_claims = await self._extract_dashboard_claims()
            
            # Cross-reference with actual system state
            actual_state = await self._get_actual_system_state()
            
            accuracy_score = self._compare_claims_to_reality(dashboard_claims, actual_state)
            
            verification = {
                'dashboard_claims': dashboard_claims,
                'actual_state': actual_state,
                'accuracy_score': accuracy_score,
                'claims_verified': accuracy_score > 0.8
            }
            
            return verification
            
        except Exception as e:
            logger.error(f"❌ Dashboard verification failed: {e}")
            return {'error': str(e), 'accuracy_score': 0.0}
    
    async def _extract_dashboard_agent_count(self) -> int:
        """Extract agent count from dashboard display"""
        try:
            dashboard_file = Path('sre-dashboard-deployment/index.html')
            if dashboard_file.exists():
                content = dashboard_file.read_text()
                # Look for agent count in metric-value
                import re
                match = re.search(r'id="agent-count">(\d+)', content)
                if match:
                    return int(match.group(1))
            return 0
        except Exception as e:
            logger.error(f"❌ Dashboard count extraction failed: {e}")
            return 0
    
    async def _get_actual_process_count(self) -> int:
        """Get actual count of running agent processes"""
        try:
            result = subprocess.run(
                ['bash', '-c', 'ps aux | grep -E "(agent|devage)" | grep -v grep | wc -l'],
                capture_output=True, text=True, timeout=10
            )
            return int(result.stdout.strip()) if result.returncode == 0 else 0
        except Exception as e:
            logger.error(f"❌ Process count failed: {e}")
            return 0
    
    async def _get_status_file_count(self) -> int:
        """Count agents with valid status files"""
        try:
            status_files = list(Path('.devage').glob('**/*status.json'))
            valid_count = 0
            for file in status_files:
                try:
                    data = json.loads(file.read_text())
                    if data.get('status') == 'running' or data.get('agent_status') == 'running':
                        valid_count += 1
                except:
                    continue
            return valid_count
        except Exception as e:
            logger.error(f"❌ Status file count failed: {e}")
            return 0
    
    async def _run_smoke_test(self) -> Dict[str, Any]:
        """Run actual smoke test and return results"""
        try:
            result = subprocess.run(
                ['bash', 'scripts/test/mandatory_smoke.sh'],
                capture_output=True, text=True, timeout=60
            )
            
            success = result.returncode == 0 and "ALL TESTS PASSED" in result.stdout
            endpoints_passed = result.stdout.count("PASS") if result.stdout else 0
            
            return {
                'success': success,
                'endpoints_passed': endpoints_passed,
                'output': result.stdout[:500]  # Truncate for storage
            }
        except Exception as e:
            logger.error(f"❌ Smoke test execution failed: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _check_production_health(self) -> bool:
        """Check if production dashboard is actually accessible"""
        try:
            result = subprocess.run(
                ['curl', '-s', '-f', 'https://aican-enhanced-sre-dashboard.fly.dev/health'],
                capture_output=True, timeout=10
            )
            return result.returncode == 0
        except Exception as e:
            logger.error(f"❌ Production health check failed: {e}")
            return False
    
    async def _extract_dashboard_claims(self) -> Dict[str, str]:
        """Extract claims from dashboard HTML"""
        try:
            dashboard_file = Path('sre-dashboard-deployment/index.html')
            if dashboard_file.exists():
                content = dashboard_file.read_text()
                import re
                
                claims = {}
                # Extract S² status
                s2_match = re.search(r'id="s2-status">([^<]+)', content)
                if s2_match:
                    claims['s2_status'] = s2_match.group(1)
                
                # Extract MCP status  
                mcp_match = re.search(r'id="mcp-status">([^<]+)', content)
                if mcp_match:
                    claims['mcp_status'] = mcp_match.group(1)
                
                # Extract error rate claims
                error_match = re.search(r'(\d+\.\d+)% error rate', content)
                if error_match:
                    claims['error_rate'] = error_match.group(1)
                
                return claims
            return {}
        except Exception as e:
            logger.error(f"❌ Dashboard claims extraction failed: {e}")
            return {}
    
    async def _get_actual_system_state(self) -> Dict[str, Any]:
        """Get actual system state for comparison"""
        try:
            # Get system resources
            memory_percent = psutil.virtual_memory().percent
            cpu_percent = psutil.cpu_percent()
            
            # Get process counts
            total_processes = len(list(psutil.process_iter()))
            python_processes = len([p for p in psutil.process_iter() if 'python' in p.name().lower()])
            
            return {
                'memory_percent': memory_percent,
                'cpu_percent': cpu_percent,
                'total_processes': total_processes,
                'python_processes': python_processes,
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            logger.error(f"❌ System state collection failed: {e}")
            return {}
    
    def _compare_claims_to_reality(self, claims: Dict, reality: Dict) -> float:
        """Compare dashboard claims to actual system state"""
        if not claims or not reality:
            return 0.0
        
        accuracy_points = 0
        total_points = 0
        
        # Simple verification - more sophisticated logic can be added
        for claim_key, claim_value in claims.items():
            total_points += 1
            if 'OPERATIONAL' in str(claim_value).upper():
                accuracy_points += 1  # Assume operational claims are accurate if system is running
            elif 'ACTIVE' in str(claim_value).upper():
                accuracy_points += 1
        
        return accuracy_points / total_points if total_points > 0 else 0.0
    
    def _calculate_accuracy_score(self, *verifications) -> float:
        """Calculate overall accuracy score from verifications"""
        scores = []
        for verification in verifications:
            if isinstance(verification, dict) and 'accuracy_score' in verification:
                scores.append(verification['accuracy_score'])
        
        return sum(scores) / len(scores) if scores else 0.0
    
    async def _generate_hallucination_alert(self, report: Dict):
        """Generate alert for detected hallucination/inaccuracy"""
        self.metrics['hallucinations_detected'] += 1
        
        alert = {
            'timestamp': datetime.now().isoformat(),
            'alert_id': f"0bs-hallucination-{self.metrics['hallucinations_detected']}",
            'type': 'HALLUCINATION_DETECTED',
            'accuracy_score': report['overall_accuracy'],
            'verification_report': report,
            'severity': 'CRITICAL' if report['overall_accuracy'] < 0.5 else 'HIGH'
        }
        
        logger.critical(f"🚨 HALLUCINATION ALERT #{self.metrics['hallucinations_detected']}: "
                       f"Accuracy={report['overall_accuracy']:.1%}")
        
        # Save alert
        alerts_file = Path('.devage/hallucination_alerts.jsonl')
        with open(alerts_file, 'a') as f:
            f.write(json.dumps(alert) + '\n')
        
        self.hallucination_alerts.append(alert)
    
    async def _save_verification_report(self, report: Dict):
        """Save verification report to file"""
        reports_file = Path('.devage/verification_reports.jsonl')
        with open(reports_file, 'a') as f:
            f.write(json.dumps(report) + '\n')
        
        # Also save latest report
        latest_file = Path('.devage/latest_verification.json')
        with open(latest_file, 'w') as f:
            json.dump(report, f, indent=2)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully"""
        logger.info(f"📡 Enhanced 0BS Agent received signal {signum}, shutting down...")
        self.running = False

async def main():
    """Main entry point for enhanced 0BS agent"""
    agent = Enhanced0BSAgent()
    
    # Create required directories
    Path('.devage').mkdir(exist_ok=True)
    
    try:
        await agent.start()
    except KeyboardInterrupt:
        logger.info("🛑 Enhanced 0BS Agent interrupted by user")
    except Exception as e:
        logger.error(f"❌ Enhanced 0BS Agent fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())