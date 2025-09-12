#!/usr/bin/env python3
"""
Google-style SRE Monitoring and Observability for DevAge
Implements Google SRE best practices:
- SLI/SLO monitoring
- Error budget tracking
- Alerting based on burn rates
- Golden signals (Latency, Traffic, Errors, Saturation)
- Comprehensive observability stack
"""

import asyncio
import logging
import time
import json
import statistics
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Any
from pathlib import Path
import aiohttp
import psutil
from datetime import datetime, timedelta

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

@dataclass
class SLI:
    """Service Level Indicator"""
    name: str
    value: float
    timestamp: float
    threshold: float
    status: str  # 'good' or 'bad'

@dataclass
class SLO:
    """Service Level Objective"""
    name: str
    target: float  # e.g., 99.9 for 99.9% availability
    measurement_window: int  # seconds
    current_achievement: float
    error_budget_remaining: float

@dataclass
class ErrorBudget:
    """Error Budget tracking"""
    service: str
    budget_percentage: float  # e.g., 0.1 for 99.9% availability
    consumed_percentage: float
    remaining_percentage: float
    burn_rate: float  # current burn rate
    time_to_exhaustion: Optional[float]  # seconds until budget exhausted

@dataclass
class GoldenSignals:
    """Google SRE Golden Signals"""
    latency_p50: float
    latency_p95: float
    latency_p99: float
    traffic_rps: float  # requests per second
    error_rate: float   # percentage
    saturation: Dict[str, float]  # CPU, memory, disk, etc.

class GoogleSREMonitor:
    """
    Google-style SRE monitoring system implementing:
    - Four Golden Signals monitoring
    - SLI/SLO tracking with error budgets
    - Burn rate alerting
    - Comprehensive observability
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # SRE Configuration
        self.slos = {
            'availability': SLO('availability', 99.9, 3600, 0.0, 0.0),
            'latency_p95': SLO('latency_p95', 200.0, 3600, 0.0, 0.0),
            'error_rate': SLO('error_rate', 1.0, 3600, 0.0, 0.0)
        }
        
        # Error budgets
        self.error_budgets = {}
        
        # Golden signals history
        self.golden_signals_history: List[GoldenSignals] = []
        
        # SLI data
        self.sli_data: Dict[str, List[SLI]] = {
            'availability': [],
            'latency': [],
            'error_rate': [],
            'throughput': []
        }
        
        # Alert thresholds
        self.alert_thresholds = {
            'error_budget_burn_rate': 5.0,  # Alert if burning budget 5x faster
            'availability_threshold': 99.0,  # Alert if availability < 99%
            'latency_p95_threshold': 500.0,  # Alert if p95 latency > 500ms
            'error_rate_threshold': 5.0     # Alert if error rate > 5%
        }
        
        # Monitoring data
        self.metrics_data = {
            'request_count': 0,
            'error_count': 0,
            'latency_samples': [],
            'start_time': time.time()
        }
        
        self.monitoring_active = False
    
    async def start_monitoring(self):
        """Start comprehensive SRE monitoring"""
        self.logger.info("🔍 Starting Google SRE monitoring")
        self.monitoring_active = True
        
        # Initialize error budgets
        await self._initialize_error_budgets()
        
        # Start monitoring tasks
        tasks = [
            self._monitor_golden_signals(),
            self._track_sli_slo(),
            self._monitor_error_budgets(),
            self._generate_sre_reports(),
            self._check_alert_conditions()
        ]
        
        await asyncio.gather(*tasks)
    
    async def _initialize_error_budgets(self):
        """Initialize error budgets for all services"""
        for slo_name, slo in self.slos.items():
            if slo_name == 'availability':
                budget_percentage = (100 - slo.target) / 100
            elif slo_name == 'error_rate':
                budget_percentage = slo.target / 100
            else:
                budget_percentage = 0.05  # Default 5% budget
            
            self.error_budgets[slo_name] = ErrorBudget(
                service=slo_name,
                budget_percentage=budget_percentage,
                consumed_percentage=0.0,
                remaining_percentage=budget_percentage,
                burn_rate=0.0,
                time_to_exhaustion=None
            )
    
    async def _monitor_golden_signals(self):
        """Monitor the Four Golden Signals continuously"""
        while self.monitoring_active:
            try:
                # Collect system metrics
                cpu_percent = psutil.cpu_percent(interval=1)
                memory = psutil.virtual_memory()
                disk = psutil.disk_usage('/')
                
                # Calculate latency metrics (simulated for demo)
                latency_samples = self._generate_latency_samples()
                
                # Calculate traffic metrics
                current_time = time.time()
                time_window = 60  # 1 minute window
                traffic_rps = self._calculate_traffic_rps(time_window)
                
                # Calculate error rate
                error_rate = self._calculate_error_rate()
                
                # Create Golden Signals snapshot
                golden_signals = GoldenSignals(
                    latency_p50=statistics.median(latency_samples) if latency_samples else 0,
                    latency_p95=self._percentile(latency_samples, 95) if latency_samples else 0,
                    latency_p99=self._percentile(latency_samples, 99) if latency_samples else 0,
                    traffic_rps=traffic_rps,
                    error_rate=error_rate,
                    saturation={
                        'cpu': cpu_percent,
                        'memory': memory.percent,
                        'disk': disk.percent
                    }
                )
                
                self.golden_signals_history.append(golden_signals)
                
                # Keep only last 1000 samples
                if len(self.golden_signals_history) > 1000:
                    self.golden_signals_history = self.golden_signals_history[-1000:]
                
                # Log golden signals
                self.logger.info(f"📊 Golden Signals - Latency P95: {golden_signals.latency_p95:.1f}ms, "
                               f"Traffic: {golden_signals.traffic_rps:.1f} RPS, "
                               f"Error Rate: {golden_signals.error_rate:.2f}%, "
                               f"CPU: {golden_signals.saturation['cpu']:.1f}%")
                
                await asyncio.sleep(10)  # Monitor every 10 seconds
                
            except Exception as e:
                self.logger.error(f"Error monitoring golden signals: {e}")
                await asyncio.sleep(10)
    
    async def _track_sli_slo(self):
        """Track Service Level Indicators and Objectives"""
        while self.monitoring_active:
            try:
                current_time = time.time()
                
                # Calculate availability SLI
                total_requests = max(self.metrics_data['request_count'], 1)
                successful_requests = total_requests - self.metrics_data['error_count']
                availability_sli = (successful_requests / total_requests) * 100
                
                # Calculate latency SLI (P95)
                if self.golden_signals_history:
                    recent_signals = self.golden_signals_history[-60:]  # Last 10 minutes
                    latency_p95_values = [gs.latency_p95 for gs in recent_signals]
                    current_latency_p95 = statistics.mean(latency_p95_values)
                else:
                    current_latency_p95 = 0
                
                # Calculate error rate SLI
                error_rate_sli = self._calculate_error_rate()
                
                # Create SLI records
                slis = [
                    SLI('availability', availability_sli, current_time, 
                        self.slos['availability'].target, 
                        'good' if availability_sli >= self.slos['availability'].target else 'bad'),
                    SLI('latency_p95', current_latency_p95, current_time,
                        self.slos['latency_p95'].target,
                        'good' if current_latency_p95 <= self.slos['latency_p95'].target else 'bad'),
                    SLI('error_rate', error_rate_sli, current_time,
                        self.slos['error_rate'].target,
                        'good' if error_rate_sli <= self.slos['error_rate'].target else 'bad')
                ]
                
                # Update SLI data
                for sli in slis:
                    if sli.name in self.sli_data:
                        self.sli_data[sli.name].append(sli)
                        # Keep only last 1000 samples
                        if len(self.sli_data[sli.name]) > 1000:
                            self.sli_data[sli.name] = self.sli_data[sli.name][-1000:]
                
                # Update SLO achievements
                await self._update_slo_achievements()
                
                self.logger.info(f"📈 SLI/SLO - Availability: {availability_sli:.2f}%, "
                               f"Latency P95: {current_latency_p95:.1f}ms, "
                               f"Error Rate: {error_rate_sli:.2f}%")
                
                await asyncio.sleep(30)  # Update every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Error tracking SLI/SLO: {e}")
                await asyncio.sleep(30)
    
    async def _update_slo_achievements(self):
        """Update SLO achievement percentages"""
        for slo_name, slo in self.slos.items():
            if slo_name in self.sli_data and self.sli_data[slo_name]:
                recent_slis = self.sli_data[slo_name][-120:]  # Last hour of data
                good_slis = [sli for sli in recent_slis if sli.status == 'good']
                achievement = (len(good_slis) / len(recent_slis)) * 100 if recent_slis else 100
                slo.current_achievement = achievement
    
    async def _monitor_error_budgets(self):
        """Monitor error budget consumption and burn rates"""
        while self.monitoring_active:
            try:
                for budget_name, budget in self.error_budgets.items():
                    if budget_name in self.sli_data:
                        # Calculate error budget consumption
                        recent_slis = self.sli_data[budget_name][-60:]  # Last hour
                        if recent_slis:
                            bad_slis = [sli for sli in recent_slis if sli.status == 'bad']
                            consumed_ratio = len(bad_slis) / len(recent_slis)
                            
                            # Update budget
                            budget.consumed_percentage = consumed_ratio * 100
                            budget.remaining_percentage = max(0, 
                                budget.budget_percentage * 100 - budget.consumed_percentage)
                            
                            # Calculate burn rate
                            if len(recent_slis) >= 2:
                                recent_errors = len([sli for sli in recent_slis[-10:] if sli.status == 'bad'])
                                baseline_errors = len([sli for sli in recent_slis[:10] if sli.status == 'bad'])
                                budget.burn_rate = recent_errors / max(baseline_errors, 1)
                            
                            # Estimate time to exhaustion
                            if budget.burn_rate > 0:
                                remaining_budget = budget.remaining_percentage / 100
                                budget.time_to_exhaustion = (remaining_budget / budget.burn_rate) * 3600
                
                self.logger.info("💰 Error budgets updated")
                await asyncio.sleep(60)  # Update every minute
                
            except Exception as e:
                self.logger.error(f"Error monitoring error budgets: {e}")
                await asyncio.sleep(60)
    
    async def _generate_sre_reports(self):
        """Generate comprehensive SRE reports"""
        while self.monitoring_active:
            try:
                # Generate report every 5 minutes
                await asyncio.sleep(300)
                
                report = await self._create_sre_report()
                
                # Save report
                report_path = Path(f"/Users/nguythe/AiCan_2.0/.devage/sre_reports/")
                report_path.mkdir(exist_ok=True)
                
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                with open(report_path / f"sre_report_{timestamp}.json", 'w') as f:
                    json.dump(report, f, indent=2, default=str)
                
                self.logger.info(f"📋 SRE report generated: {timestamp}")
                
            except Exception as e:
                self.logger.error(f"Error generating SRE reports: {e}")
    
    async def _check_alert_conditions(self):
        """Check for alert conditions based on SRE best practices"""
        while self.monitoring_active:
            try:
                alerts = []
                
                # Check error budget burn rate
                for budget_name, budget in self.error_budgets.items():
                    if budget.burn_rate > self.alert_thresholds['error_budget_burn_rate']:
                        alerts.append({
                            'type': 'error_budget_burn_rate',
                            'service': budget_name,
                            'severity': 'critical',
                            'message': f"High error budget burn rate: {budget.burn_rate:.1f}x",
                            'time_to_exhaustion': budget.time_to_exhaustion
                        })
                
                # Check SLO violations
                for slo_name, slo in self.slos.items():
                    if slo.current_achievement < slo.target:
                        alerts.append({
                            'type': 'slo_violation',
                            'service': slo_name,
                            'severity': 'warning',
                            'message': f"SLO violation: {slo.current_achievement:.2f}% < {slo.target}%",
                            'achievement': slo.current_achievement
                        })
                
                # Check golden signals thresholds
                if self.golden_signals_history:
                    latest_signals = self.golden_signals_history[-1]
                    
                    if latest_signals.latency_p95 > self.alert_thresholds['latency_p95_threshold']:
                        alerts.append({
                            'type': 'high_latency',
                            'severity': 'warning',
                            'message': f"High P95 latency: {latest_signals.latency_p95:.1f}ms",
                            'value': latest_signals.latency_p95
                        })
                    
                    if latest_signals.error_rate > self.alert_thresholds['error_rate_threshold']:
                        alerts.append({
                            'type': 'high_error_rate',
                            'severity': 'critical',
                            'message': f"High error rate: {latest_signals.error_rate:.2f}%",
                            'value': latest_signals.error_rate
                        })
                
                # Process alerts
                if alerts:
                    await self._process_alerts(alerts)
                
                await asyncio.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Error checking alert conditions: {e}")
                await asyncio.sleep(30)
    
    async def _process_alerts(self, alerts: List[Dict]):
        """Process and log alerts"""
        for alert in alerts:
            severity_emoji = "🚨" if alert['severity'] == 'critical' else "⚠️"
            self.logger.warning(f"{severity_emoji} ALERT [{alert['type']}]: {alert['message']}")
            
            # Save alert to file
            alert_path = Path("/Users/nguythe/AiCan_2.0/.devage/sre_alerts/")
            alert_path.mkdir(exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            alert['timestamp'] = timestamp
            
            with open(alert_path / f"alert_{timestamp}_{alert['type']}.json", 'w') as f:
                json.dump(alert, f, indent=2, default=str)
    
    async def _create_sre_report(self) -> Dict[str, Any]:
        """Create comprehensive SRE report"""
        current_time = time.time()
        uptime = current_time - self.metrics_data['start_time']
        
        # Calculate golden signals summary
        golden_signals_summary = {}
        if self.golden_signals_history:
            recent_signals = self.golden_signals_history[-60:]  # Last 10 minutes
            golden_signals_summary = {
                'latency_p50_avg': statistics.mean([gs.latency_p50 for gs in recent_signals]),
                'latency_p95_avg': statistics.mean([gs.latency_p95 for gs in recent_signals]),
                'latency_p99_avg': statistics.mean([gs.latency_p99 for gs in recent_signals]),
                'traffic_rps_avg': statistics.mean([gs.traffic_rps for gs in recent_signals]),
                'error_rate_avg': statistics.mean([gs.error_rate for gs in recent_signals]),
                'cpu_avg': statistics.mean([gs.saturation['cpu'] for gs in recent_signals]),
                'memory_avg': statistics.mean([gs.saturation['memory'] for gs in recent_signals])
            }
        
        return {
            'timestamp': current_time,
            'uptime_seconds': uptime,
            'sre_status': 'monitoring_active',
            'slos': {name: asdict(slo) for name, slo in self.slos.items()},
            'error_budgets': {name: asdict(budget) for name, budget in self.error_budgets.items()},
            'golden_signals_summary': golden_signals_summary,
            'total_requests': self.metrics_data['request_count'],
            'total_errors': self.metrics_data['error_count'],
            'overall_availability': self._calculate_overall_availability(),
            'service_health_score': self._calculate_service_health_score()
        }
    
    def _generate_latency_samples(self) -> List[float]:
        """Generate realistic latency samples for demo"""
        import random
        samples = []
        for _ in range(20):
            # Simulate realistic latency distribution
            base_latency = random.normalvariate(50, 15)  # Base 50ms ± 15ms
            if random.random() < 0.05:  # 5% chance of high latency
                base_latency += random.exponential(200)  # Add tail latency
            samples.append(max(1, base_latency))
        return samples
    
    def _percentile(self, data: List[float], percentile: int) -> float:
        """Calculate percentile of data"""
        if not data:
            return 0.0
        sorted_data = sorted(data)
        k = (len(sorted_data) - 1) * (percentile / 100.0)
        f = int(k)
        c = k - f
        if f == len(sorted_data) - 1:
            return sorted_data[f]
        return sorted_data[f] * (1 - c) + sorted_data[f + 1] * c
    
    def _calculate_traffic_rps(self, window_seconds: int) -> float:
        """Calculate requests per second"""
        # Simulate traffic (in real implementation, this would be from actual metrics)
        import random
        return random.normalvariate(100, 20)  # ~100 RPS ± 20
    
    def _calculate_error_rate(self) -> float:
        """Calculate current error rate"""
        total_requests = max(self.metrics_data['request_count'], 1)
        return (self.metrics_data['error_count'] / total_requests) * 100
    
    def _calculate_overall_availability(self) -> float:
        """Calculate overall availability"""
        if 'availability' in self.sli_data and self.sli_data['availability']:
            recent_slis = self.sli_data['availability'][-60:]
            return statistics.mean([sli.value for sli in recent_slis])
        return 100.0
    
    def _calculate_service_health_score(self) -> float:
        """Calculate overall service health score"""
        scores = []
        
        # Availability score
        availability = self._calculate_overall_availability()
        scores.append(min(100, availability))
        
        # Latency score
        if self.golden_signals_history:
            recent_latency = statistics.mean([gs.latency_p95 for gs in self.golden_signals_history[-10:]])
            latency_score = max(0, 100 - (recent_latency / 5))  # Penalty for high latency
            scores.append(latency_score)
        
        # Error rate score
        error_rate = self._calculate_error_rate()
        error_score = max(0, 100 - (error_rate * 10))  # Penalty for errors
        scores.append(error_score)
        
        return statistics.mean(scores) if scores else 100.0

# Global SRE monitor instance
sre_monitor = GoogleSREMonitor()

async def start_sre_monitoring():
    """Start SRE monitoring"""
    await sre_monitor.start_monitoring()

if __name__ == "__main__":
    asyncio.run(start_sre_monitoring())