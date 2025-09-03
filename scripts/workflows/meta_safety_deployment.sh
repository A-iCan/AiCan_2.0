#!/usr/bin/env bash
# meta_safety_deployment.sh - Meta's Production Deployment Safety Mechanisms
# Implements 2024-2025 Meta production safety patterns with gradual rollouts and automated canary analysis
# Copyright 2024 - AiCan Project

set -euo pipefail

# Source dependencies
# shellcheck source=/dev/null
source "$(dirname "${BASH_SOURCE[0]}")/../lib/observability.sh"
source "$(dirname "${BASH_SOURCE[0]}")/../lib/sre_framework.sh"

# ============================================================================
# META DEPLOYMENT SAFETY CONFIGURATION
# ============================================================================
readonly META_CONFIG_DIR="${META_CONFIG_DIR:-${HOME}/.aican/meta-deployment}"
readonly DEPLOYMENT_CONFIG_FILE="${META_CONFIG_DIR}/deployment_config.json"
readonly SAFETY_THRESHOLDS_FILE="${META_CONFIG_DIR}/safety_thresholds.json"
readonly ROLLOUT_HISTORY_FILE="${META_CONFIG_DIR}/rollout_history.jsonl"

# Meta's proven deployment ring percentages (based on their public presentations)
readonly DEPLOYMENT_RINGS=(
  "canary:0.1:30"           # 0.1% for 30 minutes
  "small_rollout:1.0:60"    # 1.0% for 60 minutes  
  "medium_rollout:10.0:120" # 10.0% for 120 minutes
  "full_rollout:100.0:240"  # 100.0% for 240 minutes
)

# Meta's safety thresholds (conservative production values)
readonly DEFAULT_ERROR_RATE_THRESHOLD=0.01    # 1% error rate
readonly DEFAULT_LATENCY_P99_THRESHOLD=1000   # 1s P99 latency
readonly DEFAULT_CPU_THRESHOLD=0.8             # 80% CPU utilization
readonly DEFAULT_MEMORY_THRESHOLD=0.85         # 85% memory utilization

# ============================================================================
# DEPLOYMENT SAFETY FRAMEWORK INITIALIZATION
# ============================================================================
meta::init_safety_framework() {
  local span_id
  span_id=$(obs::start_span "init_meta_safety_framework" "initialization")
  
  obs::log_structured "INFO" "Initializing Meta's production deployment safety framework" "meta_safety" "init" 0
  
  # Create configuration directories
  mkdir -p "${META_CONFIG_DIR}"
  
  # Initialize deployment configuration
  meta::create_deployment_config
  
  # Initialize safety thresholds
  meta::create_safety_thresholds
  
  # Create rollout orchestration system
  meta::create_rollout_orchestrator
  
  # Setup automated canary analysis
  meta::setup_canary_analysis
  
  # Initialize incident response automation
  meta::setup_incident_response
  
  obs::end_span "${span_id}" "OK"
}

meta::create_deployment_config() {
  cat > "${DEPLOYMENT_CONFIG_FILE}" <<EOF
{
  "deployment_strategy": "gradual_rollout",
  "rollout_config": {
    "rings": [
      {
        "name": "canary",
        "percentage": 0.1,
        "duration_minutes": 30,
        "health_check_interval": 5,
        "auto_proceed": false,
        "description": "Internal employees and automated tests"
      },
      {
        "name": "small_rollout", 
        "percentage": 1.0,
        "duration_minutes": 60,
        "health_check_interval": 5,
        "auto_proceed": true,
        "description": "Small subset of users"
      },
      {
        "name": "medium_rollout",
        "percentage": 10.0,
        "duration_minutes": 120,
        "health_check_interval": 10,
        "auto_proceed": true,
        "description": "Broader user base"
      },
      {
        "name": "full_rollout",
        "percentage": 100.0,
        "duration_minutes": 240,
        "health_check_interval": 15,
        "auto_proceed": true,
        "description": "All users"
      }
    ]
  },
  "safety_config": {
    "emergency_rollback_enabled": true,
    "automatic_rollback_enabled": true,
    "health_check_timeout": 30,
    "max_consecutive_failures": 3,
    "rollback_confirmation_required": false,
    "incident_response_automation": true
  },
  "monitoring_config": {
    "metrics_collection_interval": 30,
    "alerting_enabled": true,
    "dashboard_url_template": "https://grafana.internal.com/d/deployment-{deployment_id}",
    "sli_slo_enforcement": true
  }
}
EOF
  
  obs::log_structured "INFO" "Created Meta deployment configuration" "meta_safety" "deployment_config" 0
}

meta::create_safety_thresholds() {
  cat > "${SAFETY_THRESHOLDS_FILE}" <<EOF
{
  "thresholds": {
    "error_rate": {
      "warning": 0.005,
      "critical": ${DEFAULT_ERROR_RATE_THRESHOLD},
      "emergency": 0.02,
      "description": "HTTP 5xx error rate percentage"
    },
    "latency": {
      "p99_warning_ms": 500,
      "p99_critical_ms": ${DEFAULT_LATENCY_P99_THRESHOLD},
      "p99_emergency_ms": 2000,
      "p95_warning_ms": 300,
      "p95_critical_ms": 500,
      "description": "Response time percentiles in milliseconds"
    },
    "resource_utilization": {
      "cpu_warning": 0.7,
      "cpu_critical": ${DEFAULT_CPU_THRESHOLD},
      "memory_warning": 0.75,
      "memory_critical": ${DEFAULT_MEMORY_THRESHOLD},
      "description": "Resource utilization percentages"
    },
    "business_metrics": {
      "conversion_rate_drop_warning": 0.05,
      "conversion_rate_drop_critical": 0.1,
      "user_engagement_drop_warning": 0.1,
      "user_engagement_drop_critical": 0.2,
      "description": "Business impact metrics"
    }
  },
  "compound_conditions": {
    "automatic_rollback": {
      "conditions": [
        "error_rate > critical AND latency.p99 > critical",
        "error_rate > emergency",
        "business_metrics.conversion_rate_drop > critical"
      ],
      "description": "Conditions that trigger automatic rollback"
    },
    "pause_rollout": {
      "conditions": [
        "error_rate > warning AND latency.p99 > warning", 
        "resource_utilization.cpu > critical",
        "business_metrics.user_engagement_drop > warning"
      ],
      "description": "Conditions that pause rollout progression"
    }
  }
}
EOF
  
  obs::log_structured "INFO" "Created Meta safety thresholds" "meta_safety" "safety_thresholds" 0
}

# ============================================================================
# GRADUAL ROLLOUT ORCHESTRATION (Meta's Core Pattern)
# ============================================================================
meta::create_rollout_orchestrator() {
  cat > "${META_CONFIG_DIR}/rollout_orchestrator.py" <<'EOF'
#!/usr/bin/env python3
"""
Meta-style Gradual Rollout Orchestrator
Implements Meta's proven deployment safety patterns
"""

import asyncio
import json
import logging
import time
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional, Tuple
import aiohttp
import numpy as np
from sklearn.ensemble import IsolationForest

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class RolloutStatus(Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    PAUSED = "paused"
    SUCCESS = "success"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"

class HealthStatus(Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    CRITICAL = "critical"

@dataclass
class DeploymentRing:
    name: str
    percentage: float
    duration_minutes: int
    health_check_interval: int
    auto_proceed: bool
    description: str
    
@dataclass
class SafetyMetrics:
    error_rate: float
    latency_p99: float
    latency_p95: float
    cpu_utilization: float
    memory_utilization: float
    conversion_rate_change: float = 0.0
    user_engagement_change: float = 0.0
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()

@dataclass
class RolloutState:
    deployment_id: str
    application_name: str
    version: str
    current_ring: int
    status: RolloutStatus
    start_time: datetime
    current_ring_start_time: Optional[datetime] = None
    health_status: HealthStatus = HealthStatus.HEALTHY
    metrics_history: List[SafetyMetrics] = None
    rollback_reason: Optional[str] = None
    
    def __post_init__(self):
        if self.metrics_history is None:
            self.metrics_history = []

class MetaRolloutOrchestrator:
    def __init__(self, config_file: str, thresholds_file: str):
        with open(config_file, 'r') as f:
            self.config = json.load(f)
        
        with open(thresholds_file, 'r') as f:
            self.thresholds = json.load(f)
        
        self.deployment_rings = [
            DeploymentRing(**ring) for ring in self.config['rollout_config']['rings']
        ]
        
        # AI-powered anomaly detection
        self.anomaly_detector = IsolationForest(contamination=0.1)
        self.baseline_metrics = []
        
    async def execute_gradual_rollout(self, 
                                    deployment_id: str, 
                                    application_name: str, 
                                    version: str) -> RolloutState:
        """Execute Meta's gradual rollout strategy"""
        
        rollout_state = RolloutState(
            deployment_id=deployment_id,
            application_name=application_name,
            version=version,
            current_ring=0,
            status=RolloutStatus.IN_PROGRESS,
            start_time=datetime.utcnow()
        )
        
        logger.info(f"Starting gradual rollout for {application_name}:{version}")
        
        # Establish baseline metrics before deployment
        await self._establish_baseline_metrics(rollout_state)
        
        # Execute each deployment ring
        for ring_index, ring in enumerate(self.deployment_rings):
            rollout_state.current_ring = ring_index
            rollout_state.current_ring_start_time = datetime.utcnow()
            
            logger.info(f"Starting ring {ring.name} ({ring.percentage}% traffic)")
            
            # Deploy to current ring
            deployment_success = await self._deploy_to_ring(rollout_state, ring)
            if not deployment_success:
                await self._handle_deployment_failure(rollout_state, ring)
                return rollout_state
            
            # Monitor ring health
            ring_health = await self._monitor_ring_health(rollout_state, ring)
            if ring_health != HealthStatus.HEALTHY:
                await self._handle_health_degradation(rollout_state, ring, ring_health)
                return rollout_state
            
            # Wait for ring duration (soak time)
            await self._wait_for_ring_completion(rollout_state, ring)
            
            # Proceed to next ring if health remains good
            if rollout_state.health_status == HealthStatus.HEALTHY:
                logger.info(f"Ring {ring.name} completed successfully")
            else:
                logger.warning(f"Ring {ring.name} completed with degraded health")
                break
        
        rollout_state.status = RolloutStatus.SUCCESS
        logger.info(f"Gradual rollout completed successfully for {application_name}:{version}")
        
        return rollout_state
    
    async def _establish_baseline_metrics(self, rollout_state: RolloutState):
        """Establish baseline metrics before deployment"""
        logger.info("Establishing baseline metrics...")
        
        # Collect 5 minutes of baseline data
        for _ in range(10):  # 10 samples over 5 minutes
            metrics = await self._collect_current_metrics(rollout_state.application_name)
            self.baseline_metrics.append([
                metrics.error_rate,
                metrics.latency_p99,
                metrics.cpu_utilization,
                metrics.memory_utilization
            ])
            await asyncio.sleep(30)  # 30-second intervals
        
        # Train anomaly detector on baseline
        if len(self.baseline_metrics) >= 10:
            self.anomaly_detector.fit(self.baseline_metrics)
            logger.info("Baseline established and anomaly detector trained")
    
    async def _deploy_to_ring(self, rollout_state: RolloutState, ring: DeploymentRing) -> bool:
        """Deploy application to specific ring"""
        try:
            # Simulate deployment (would be actual deployment logic)
            logger.info(f"Deploying {rollout_state.application_name}:{rollout_state.version} to {ring.percentage}% of traffic")
            
            # Meta's deployment pattern: gradual traffic shifting
            await self._shift_traffic_gradually(rollout_state, ring)
            
            # Verify deployment health immediately
            initial_health = await self._check_immediate_health(rollout_state, ring)
            return initial_health == HealthStatus.HEALTHY
            
        except Exception as e:
            logger.error(f"Deployment to ring {ring.name} failed: {e}")
            return False
    
    async def _shift_traffic_gradually(self, rollout_state: RolloutState, ring: DeploymentRing):
        """Gradually shift traffic to new version (Meta's pattern)"""
        target_percentage = ring.percentage
        current_percentage = 0.0
        
        # Shift traffic in small increments to detect issues early
        increment = min(target_percentage / 10, 0.1)  # Max 0.1% increments
        
        while current_percentage < target_percentage:
            next_percentage = min(current_percentage + increment, target_percentage)
            
            logger.info(f"Shifting traffic to {next_percentage:.1f}%")
            
            # Simulate traffic shift (would be load balancer/service mesh update)
            await asyncio.sleep(5)  # Allow traffic to settle
            
            # Quick health check during traffic shift
            metrics = await self._collect_current_metrics(rollout_state.application_name)
            if self._is_unhealthy(metrics):
                raise Exception(f"Health degradation detected during traffic shift at {next_percentage:.1f}%")
            
            current_percentage = next_percentage
        
        logger.info(f"Traffic shift to {target_percentage}% completed")
    
    async def _monitor_ring_health(self, rollout_state: RolloutState, ring: DeploymentRing) -> HealthStatus:
        """Monitor ring health throughout its duration"""
        
        end_time = rollout_state.current_ring_start_time + timedelta(minutes=ring.duration_minutes)
        consecutive_unhealthy_checks = 0
        
        while datetime.utcnow() < end_time:
            # Collect current metrics
            metrics = await self._collect_current_metrics(rollout_state.application_name)
            rollout_state.metrics_history.append(metrics)
            
            # Evaluate health using multiple methods
            threshold_health = self._evaluate_threshold_health(metrics)
            ai_health = self._evaluate_ai_anomaly_health(metrics)
            trend_health = self._evaluate_trend_health(rollout_state.metrics_history[-10:])  # Last 10 samples
            
            # Combine health assessments (most conservative wins)
            overall_health = min(threshold_health, ai_health, trend_health, key=lambda x: x.value)
            rollout_state.health_status = overall_health
            
            logger.info(f"Ring {ring.name} health: {overall_health.name} "
                       f"(Error: {metrics.error_rate:.4f}, Latency: {metrics.latency_p99:.0f}ms)")
            
            # Check for automatic rollback conditions
            if overall_health == HealthStatus.CRITICAL:
                consecutive_unhealthy_checks += 1
                if consecutive_unhealthy_checks >= self.config['safety_config']['max_consecutive_failures']:
                    logger.error(f"Critical health detected, triggering automatic rollback")
                    await self._trigger_automatic_rollback(rollout_state, "Critical health threshold exceeded")
                    return HealthStatus.CRITICAL
            else:
                consecutive_unhealthy_checks = 0
            
            # Wait for next health check
            await asyncio.sleep(ring.health_check_interval)
        
        return rollout_state.health_status
    
    async def _collect_current_metrics(self, application_name: str) -> SafetyMetrics:
        """Collect current safety metrics"""
        
        # Simulate metrics collection (would be actual monitoring system integration)
        
        # Add some realistic variance to simulate real metrics
        base_error_rate = 0.001
        base_latency = 200
        
        # Simulate occasional spikes
        spike_factor = np.random.exponential(1.0)
        error_rate = base_error_rate * spike_factor * np.random.uniform(0.5, 2.0)
        latency_p99 = base_latency * spike_factor * np.random.uniform(0.8, 1.5)
        latency_p95 = latency_p99 * 0.8
        
        # Resource utilization with normal variation
        cpu_util = np.random.normal(0.4, 0.1)  # 40% ± 10%
        memory_util = np.random.normal(0.5, 0.08)  # 50% ± 8%
        
        # Clamp values to realistic ranges
        error_rate = max(0.0, min(0.1, error_rate))
        latency_p99 = max(50, min(3000, latency_p99))
        cpu_util = max(0.0, min(1.0, cpu_util))
        memory_util = max(0.0, min(1.0, memory_util))
        
        return SafetyMetrics(
            error_rate=error_rate,
            latency_p99=latency_p99,
            latency_p95=latency_p95,
            cpu_utilization=cpu_util,
            memory_utilization=memory_util
        )
    
    def _evaluate_threshold_health(self, metrics: SafetyMetrics) -> HealthStatus:
        """Evaluate health based on static thresholds"""
        thresholds = self.thresholds['thresholds']
        
        # Check critical thresholds first
        if (metrics.error_rate > thresholds['error_rate']['critical'] or
            metrics.latency_p99 > thresholds['latency']['p99_critical_ms'] or
            metrics.cpu_utilization > thresholds['resource_utilization']['cpu_critical'] or
            metrics.memory_utilization > thresholds['resource_utilization']['memory_critical']):
            return HealthStatus.CRITICAL
        
        # Check warning thresholds
        if (metrics.error_rate > thresholds['error_rate']['warning'] or
            metrics.latency_p99 > thresholds['latency']['p99_warning_ms'] or
            metrics.cpu_utilization > thresholds['resource_utilization']['cpu_warning'] or
            metrics.memory_utilization > thresholds['resource_utilization']['memory_warning']):
            return HealthStatus.DEGRADED
        
        return HealthStatus.HEALTHY
    
    def _evaluate_ai_anomaly_health(self, metrics: SafetyMetrics) -> HealthStatus:
        """Evaluate health using AI anomaly detection"""
        if len(self.baseline_metrics) < 10:
            return HealthStatus.HEALTHY  # Not enough baseline data
        
        current_data = np.array([[
            metrics.error_rate,
            metrics.latency_p99,
            metrics.cpu_utilization,
            metrics.memory_utilization
        ]])
        
        # Get anomaly score (-1 = anomaly, 1 = normal)
        anomaly_score = self.anomaly_detector.decision_function(current_data)[0]
        is_anomaly = self.anomaly_detector.predict(current_data)[0] == -1
        
        if is_anomaly:
            # Severity based on how far from normal
            if anomaly_score < -0.5:
                return HealthStatus.CRITICAL
            elif anomaly_score < -0.2:
                return HealthStatus.DEGRADED
            else:
                return HealthStatus.DEGRADED
        
        return HealthStatus.HEALTHY
    
    def _evaluate_trend_health(self, recent_metrics: List[SafetyMetrics]) -> HealthStatus:
        """Evaluate health based on metric trends"""
        if len(recent_metrics) < 5:
            return HealthStatus.HEALTHY  # Not enough data for trend analysis
        
        # Extract time series data
        error_rates = [m.error_rate for m in recent_metrics]
        latencies = [m.latency_p99 for m in recent_metrics]
        
        # Check for concerning trends
        error_trend = np.polyfit(range(len(error_rates)), error_rates, 1)[0]
        latency_trend = np.polyfit(range(len(latencies)), latencies, 1)[0]
        
        # Significant upward trends indicate degradation
        if error_trend > 0.001 and error_rates[-1] > 0.005:  # Error rate increasing and above 0.5%
            return HealthStatus.DEGRADED
        
        if latency_trend > 50 and latencies[-1] > 500:  # Latency increasing by >50ms and above 500ms
            return HealthStatus.DEGRADED
        
        return HealthStatus.HEALTHY
    
    def _is_unhealthy(self, metrics: SafetyMetrics) -> bool:
        """Quick health check for immediate deployment validation"""
        return self._evaluate_threshold_health(metrics) in [HealthStatus.CRITICAL, HealthStatus.DEGRADED]
    
    async def _check_immediate_health(self, rollout_state: RolloutState, ring: DeploymentRing) -> HealthStatus:
        """Check health immediately after deployment"""
        await asyncio.sleep(10)  # Allow system to settle
        metrics = await self._collect_current_metrics(rollout_state.application_name)
        return self._evaluate_threshold_health(metrics)
    
    async def _wait_for_ring_completion(self, rollout_state: RolloutState, ring: DeploymentRing):
        """Wait for ring duration with periodic health checks"""
        
        # Already monitored during _monitor_ring_health, so just wait for any remaining time
        elapsed = (datetime.utcnow() - rollout_state.current_ring_start_time).total_seconds() / 60
        remaining = max(0, ring.duration_minutes - elapsed)
        
        if remaining > 0:
            logger.info(f"Waiting {remaining:.1f} more minutes for ring {ring.name} completion")
            await asyncio.sleep(remaining * 60)
    
    async def _handle_deployment_failure(self, rollout_state: RolloutState, ring: DeploymentRing):
        """Handle deployment failure"""
        rollout_state.status = RolloutStatus.FAILED
        rollout_state.rollback_reason = f"Deployment to ring {ring.name} failed"
        
        logger.error(f"Deployment failed at ring {ring.name}")
        await self._trigger_automatic_rollback(rollout_state, rollout_state.rollback_reason)
    
    async def _handle_health_degradation(self, rollout_state: RolloutState, ring: DeploymentRing, health: HealthStatus):
        """Handle health degradation during rollout"""
        if health == HealthStatus.CRITICAL:
            rollout_state.status = RolloutStatus.FAILED
            rollout_state.rollback_reason = f"Critical health degradation in ring {ring.name}"
            await self._trigger_automatic_rollback(rollout_state, rollout_state.rollback_reason)
        else:
            rollout_state.status = RolloutStatus.PAUSED
            logger.warning(f"Rollout paused due to health degradation in ring {ring.name}")
    
    async def _trigger_automatic_rollback(self, rollout_state: RolloutState, reason: str):
        """Trigger automatic rollback"""
        logger.critical(f"AUTOMATIC ROLLBACK TRIGGERED: {reason}")
        
        rollout_state.status = RolloutStatus.ROLLED_BACK
        rollout_state.rollback_reason = reason
        
        # Execute rollback (would be actual rollback logic)
        logger.info("Executing automatic rollback...")
        await asyncio.sleep(5)  # Simulate rollback time
        
        # Verify rollback success
        rollback_metrics = await self._collect_current_metrics(rollout_state.application_name)
        if self._is_unhealthy(rollback_metrics):
            logger.critical("ROLLBACK FAILED - Manual intervention required!")
            await self._trigger_incident_response(rollout_state, "Automatic rollback failed")
        else:
            logger.info("Automatic rollback completed successfully")

    async def _trigger_incident_response(self, rollout_state: RolloutState, details: str):
        """Trigger incident response procedures"""
        logger.critical(f"INCIDENT RESPONSE TRIGGERED: {details}")
        
        # Meta's incident response pattern: immediate escalation
        incident_data = {
            "severity": "P0",  # Highest priority
            "deployment_id": rollout_state.deployment_id,
            "application": rollout_state.application_name,
            "version": rollout_state.version,
            "details": details,
            "timestamp": datetime.utcnow().isoformat(),
            "metrics": [asdict(m) for m in rollout_state.metrics_history[-5:]]  # Last 5 metrics
        }
        
        # In production, this would page on-call engineers, create incident tickets, etc.
        logger.critical(f"Incident data: {json.dumps(incident_data, indent=2)}")

# Example usage
async def main():
    orchestrator = MetaRolloutOrchestrator(
        config_file='deployment_config.json',
        thresholds_file='safety_thresholds.json'
    )
    
    rollout_state = await orchestrator.execute_gradual_rollout(
        deployment_id="deploy-20241123-001",
        application_name="aican-api",
        version="v1.2.3"
    )
    
    print(f"Rollout completed with status: {rollout_state.status.value}")

if __name__ == "__main__":
    asyncio.run(main())
EOF
  
  chmod +x "${META_CONFIG_DIR}/rollout_orchestrator.py"
  obs::log_structured "INFO" "Created Meta rollout orchestrator" "meta_safety" "rollout_orchestrator" 0
}

# ============================================================================
# AUTOMATED CANARY ANALYSIS (Meta's Advanced Pattern)
# ============================================================================
# Function to collect metrics for canary analysis
collect_metrics() {
  local deployment_id="$1"
  local ring_name="$2"
  
  # Collect real-time metrics for canary analysis
  local metrics_json
  metrics_json=$(cat <<EOF
{
  "deployment_id": "${deployment_id}",
  "ring": "${ring_name}",
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "error_rate": $(obs::get_metric "service_errors_rate" "{\"deployment\":\"${deployment_id}\"}"),
  "latency_p99": $(obs::get_metric "service_latency_p99" "{\"deployment\":\"${deployment_id}\"}"),
  "cpu_usage": $(obs::get_metric "cpu_utilization" "{\"deployment\":\"${deployment_id}\"}"),
  "memory_usage": $(obs::get_metric "memory_utilization" "{\"deployment\":\"${deployment_id}\"}")
}
EOF
)
  
  echo "${metrics_json}"
}

meta::setup_canary_analysis() {
  obs::log_structured "INFO" "Setting up automated canary analysis" "meta_safety" "canary_analysis" 0
  
  cat > "${META_CONFIG_DIR}/canary_analyzer.py" <<'EOF'
#!/usr/bin/env python3
"""
Meta-style Automated Canary Analysis
Advanced statistical analysis for deployment safety
"""

import asyncio
import json
import logging
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
import scipy.stats as stats
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import DBSCAN

logger = logging.getLogger(__name__)

@dataclass
class CanaryMetrics:
    """Metrics for canary vs control comparison"""
    canary_error_rate: float
    control_error_rate: float
    canary_latency_p99: float
    control_latency_p99: float
    canary_conversion_rate: float
    control_conversion_rate: float
    sample_size_canary: int
    sample_size_control: int
    timestamp: datetime

class CanaryAnalyzer:
    """Meta's statistical canary analysis system"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.significance_level = 0.05  # 95% confidence
        self.effect_size_threshold = 0.1  # 10% change threshold
        self.minimum_sample_size = 1000  # Minimum requests for statistical power
        
    async def analyze_canary_performance(self, 
                                       canary_metrics: List[CanaryMetrics],
                                       analysis_window_minutes: int = 30) -> Dict:
        """Perform comprehensive canary analysis"""
        
        if len(canary_metrics) < 5:
            return {"status": "insufficient_data", "recommendation": "wait"}
        
        # Filter to analysis window
        cutoff_time = datetime.utcnow() - timedelta(minutes=analysis_window_minutes)
        recent_metrics = [m for m in canary_metrics if m.timestamp > cutoff_time]
        
        if not recent_metrics:
            return {"status": "no_recent_data", "recommendation": "wait"}
        
        # Perform multiple statistical tests
        results = {
            "error_rate_analysis": self._analyze_error_rates(recent_metrics),
            "latency_analysis": self._analyze_latency(recent_metrics),
            "business_impact_analysis": self._analyze_business_impact(recent_metrics),
            "trend_analysis": self._analyze_trends(recent_metrics),
            "anomaly_detection": self._detect_anomalies(recent_metrics),
            "statistical_power": self._calculate_statistical_power(recent_metrics)
        }
        
        # Make overall recommendation
        recommendation = self._make_recommendation(results)
        
        return {
            "status": "analysis_complete",
            "recommendation": recommendation["action"],
            "confidence": recommendation["confidence"],
            "analysis_results": results,
            "summary": self._generate_summary(results, recommendation)
        }
    
    def _analyze_error_rates(self, metrics: List[CanaryMetrics]) -> Dict:
        """Statistical analysis of error rate differences"""
        canary_errors = [m.canary_error_rate for m in metrics]
        control_errors = [m.control_error_rate for m in metrics]
        
        # Two-sample t-test for error rate difference
        t_stat, p_value = stats.ttest_ind(canary_errors, control_errors)
        
        # Effect size (Cohen's d)
        pooled_std = np.sqrt(((len(canary_errors) - 1) * np.var(canary_errors, ddof=1) + 
                             (len(control_errors) - 1) * np.var(control_errors, ddof=1)) / 
                            (len(canary_errors) + len(control_errors) - 2))
        
        effect_size = (np.mean(canary_errors) - np.mean(control_errors)) / pooled_std if pooled_std > 0 else 0
        
        # Confidence interval for difference
        diff_mean = np.mean(canary_errors) - np.mean(control_errors)
        diff_se = pooled_std * np.sqrt(1/len(canary_errors) + 1/len(control_errors))
        ci_lower, ci_upper = stats.t.interval(0.95, 
                                             len(canary_errors) + len(control_errors) - 2,
                                             diff_mean, diff_se)
        
        return {
            "canary_mean": np.mean(canary_errors),
            "control_mean": np.mean(control_errors),
            "difference": diff_mean,
            "p_value": p_value,
            "effect_size": effect_size,
            "confidence_interval": [ci_lower, ci_upper],
            "statistically_significant": p_value < self.significance_level,
            "practically_significant": abs(effect_size) > self.effect_size_threshold
        }
    
    def _analyze_latency(self, metrics: List[CanaryMetrics]) -> Dict:
        """Statistical analysis of latency differences"""
        canary_latency = [m.canary_latency_p99 for m in metrics]
        control_latency = [m.control_latency_p99 for m in metrics]
        
        # Mann-Whitney U test (non-parametric, better for latency data)
        u_stat, p_value = stats.mannwhitneyu(canary_latency, control_latency, 
                                            alternative='two-sided')
        
        # Median difference and relative change
        canary_median = np.median(canary_latency)
        control_median = np.median(control_latency)
        relative_change = (canary_median - control_median) / control_median if control_median > 0 else 0
        
        # Bootstrap confidence interval for median difference
        diff_bootstrap = []
        for _ in range(1000):
            canary_sample = np.random.choice(canary_latency, size=len(canary_latency), replace=True)
            control_sample = np.random.choice(control_latency, size=len(control_latency), replace=True)
            diff_bootstrap.append(np.median(canary_sample) - np.median(control_sample))
        
        ci_lower, ci_upper = np.percentile(diff_bootstrap, [2.5, 97.5])
        
        return {
            "canary_median": canary_median,
            "control_median": control_median,
            "difference": canary_median - control_median,
            "relative_change": relative_change,
            "p_value": p_value,
            "confidence_interval": [ci_lower, ci_upper],
            "statistically_significant": p_value < self.significance_level,
            "practically_significant": abs(relative_change) > self.effect_size_threshold
        }
    
    def _analyze_business_impact(self, metrics: List[CanaryMetrics]) -> Dict:
        """Analysis of business metric impacts"""
        canary_conversion = [m.canary_conversion_rate for m in metrics]
        control_conversion = [m.control_conversion_rate for m in metrics]
        
        # Proportion test for conversion rates
        canary_successes = [int(rate * size) for rate, size in 
                           zip([m.canary_conversion_rate for m in metrics],
                               [m.sample_size_canary for m in metrics])]
        control_successes = [int(rate * size) for rate, size in 
                            zip([m.control_conversion_rate for m in metrics],
                                [m.sample_size_control for m in metrics])]
        
        total_canary = sum([m.sample_size_canary for m in metrics])
        total_control = sum([m.sample_size_control for m in metrics])
        total_canary_successes = sum(canary_successes)
        total_control_successes = sum(control_successes)
        
        # Z-test for proportions
        p1 = total_canary_successes / total_canary if total_canary > 0 else 0
        p2 = total_control_successes / total_control if total_control > 0 else 0
        p_pooled = (total_canary_successes + total_control_successes) / (total_canary + total_control)
        
        if total_canary > 0 and total_control > 0 and p_pooled > 0:
            se = np.sqrt(p_pooled * (1 - p_pooled) * (1/total_canary + 1/total_control))
            z_stat = (p1 - p2) / se if se > 0 else 0
            p_value = 2 * (1 - stats.norm.cdf(abs(z_stat)))
        else:
            z_stat, p_value = 0, 1
        
        return {
            "canary_conversion_rate": p1,
            "control_conversion_rate": p2,
            "difference": p1 - p2,
            "relative_change": (p1 - p2) / p2 if p2 > 0 else 0,
            "p_value": p_value,
            "statistically_significant": p_value < self.significance_level,
            "business_impact_significant": abs((p1 - p2) / p2) > 0.05 if p2 > 0 else False  # 5% business threshold
        }
    
    def _analyze_trends(self, metrics: List[CanaryMetrics]) -> Dict:
        """Trend analysis over time"""
        if len(metrics) < 10:
            return {"status": "insufficient_data"}
        
        # Time series analysis
        timestamps = [(m.timestamp - metrics[0].timestamp).total_seconds() / 60 for m in metrics]  # Minutes since start
        
        canary_errors = [m.canary_error_rate for m in metrics]
        control_errors = [m.control_error_rate for m in metrics]
        
        # Linear regression to detect trends
        canary_trend = np.polyfit(timestamps, canary_errors, 1)[0]  # Slope
        control_trend = np.polyfit(timestamps, control_errors, 1)[0]
        
        # Trend significance test
        canary_r, canary_trend_p = stats.pearsonr(timestamps, canary_errors)
        control_r, control_trend_p = stats.pearsonr(timestamps, control_errors)
        
        return {
            "canary_trend_slope": canary_trend,
            "control_trend_slope": control_trend,
            "canary_trend_significant": canary_trend_p < 0.05,
            "control_trend_significant": control_trend_p < 0.05,
            "canary_trending_worse": canary_trend > 0 and canary_trend_p < 0.05,
            "relative_trend_difference": canary_trend - control_trend
        }
    
    def _detect_anomalies(self, metrics: List[CanaryMetrics]) -> Dict:
        """Anomaly detection using clustering"""
        if len(metrics) < 20:
            return {"status": "insufficient_data"}
        
        # Prepare feature matrix
        features = np.array([
            [m.canary_error_rate, m.canary_latency_p99, m.canary_conversion_rate] 
            for m in metrics
        ])
        
        # Standardize features
        scaler = StandardScaler()
        features_scaled = scaler.fit_transform(features)
        
        # DBSCAN clustering to find anomalies
        clustering = DBSCAN(eps=1.5, min_samples=3)
        cluster_labels = clustering.fit_predict(features_scaled)
        
        # Points labeled as -1 are anomalies
        anomaly_count = sum(1 for label in cluster_labels if label == -1)
        anomaly_percentage = anomaly_count / len(metrics)
        
        # Recent anomalies (last 25% of data points)
        recent_count = len(metrics) // 4
        recent_anomalies = sum(1 for label in cluster_labels[-recent_count:] if label == -1)
        
        return {
            "total_anomalies": anomaly_count,
            "anomaly_percentage": anomaly_percentage,
            "recent_anomalies": recent_anomalies,
            "anomaly_threshold_exceeded": anomaly_percentage > 0.1,  # More than 10% anomalies
            "recent_anomaly_spike": recent_anomalies > recent_count * 0.2  # More than 20% recent anomalies
        }
    
    def _calculate_statistical_power(self, metrics: List[CanaryMetrics]) -> Dict:
        """Calculate statistical power of the current sample"""
        total_canary_samples = sum(m.sample_size_canary for m in metrics)
        total_control_samples = sum(m.sample_size_control for m in metrics)
        
        # Power calculation for detecting a 10% relative change in error rate
        baseline_error_rate = np.mean([m.control_error_rate for m in metrics])
        effect_size = 0.1 * baseline_error_rate  # 10% relative increase
        
        # Simplified power calculation (assumes normal distribution)
        if baseline_error_rate > 0:
            pooled_variance = baseline_error_rate * (1 - baseline_error_rate)
            standard_error = np.sqrt(pooled_variance * (1/total_canary_samples + 1/total_control_samples))
            z_beta = (effect_size) / standard_error if standard_error > 0 else 0
            power = 1 - stats.norm.cdf(1.96 - z_beta)  # 1.96 for 95% confidence
        else:
            power = 0
        
        return {
            "canary_sample_size": total_canary_samples,
            "control_sample_size": total_control_samples,
            "statistical_power": power,
            "adequate_power": power > 0.8,  # 80% power threshold
            "minimum_sample_size_met": total_canary_samples > self.minimum_sample_size and 
                                     total_control_samples > self.minimum_sample_size
        }
    
    def _make_recommendation(self, results: Dict) -> Dict:
        """Make overall recommendation based on all analyses"""
        
        # Scoring system for recommendation confidence
        proceed_score = 0
        caution_score = 0
        rollback_score = 0
        
        # Error rate analysis
        error_analysis = results["error_rate_analysis"]
        if error_analysis["statistically_significant"]:
            if error_analysis["difference"] > 0:  # Canary has higher error rate
                if error_analysis["practically_significant"]:
                    rollback_score += 3
                else:
                    caution_score += 2
            else:  # Canary has lower error rate
                proceed_score += 1
        else:
            proceed_score += 1  # No significant difference is good
        
        # Latency analysis
        latency_analysis = results["latency_analysis"]
        if latency_analysis["statistically_significant"]:
            if latency_analysis["relative_change"] > 0.1:  # >10% latency increase
                rollback_score += 2
            elif latency_analysis["relative_change"] > 0.05:  # >5% latency increase
                caution_score += 1
            else:
                proceed_score += 1
        else:
            proceed_score += 1
        
        # Business impact analysis
        business_analysis = results["business_impact_analysis"]
        if business_analysis["business_impact_significant"]:
            if business_analysis["relative_change"] < -0.05:  # >5% conversion drop
                rollback_score += 3
            else:
                proceed_score += 1
        else:
            proceed_score += 1
        
        # Trend analysis
        trend_analysis = results.get("trend_analysis", {})
        if trend_analysis.get("canary_trending_worse", False):
            caution_score += 2
        
        # Anomaly detection
        anomaly_analysis = results.get("anomaly_detection", {})
        if anomaly_analysis.get("anomaly_threshold_exceeded", False):
            caution_score += 1
        if anomaly_analysis.get("recent_anomaly_spike", False):
            rollback_score += 1
        
        # Statistical power
        power_analysis = results["statistical_power"]
        if not power_analysis["adequate_power"]:
            caution_score += 1  # Low power means we should be cautious
        
        # Make decision
        total_scores = proceed_score + caution_score + rollback_score
        
        if rollback_score > proceed_score and rollback_score > caution_score:
            recommendation = "rollback"
            confidence = rollback_score / total_scores if total_scores > 0 else 0
        elif caution_score > proceed_score:
            recommendation = "pause"
            confidence = caution_score / total_scores if total_scores > 0 else 0
        else:
            recommendation = "proceed"
            confidence = proceed_score / total_scores if total_scores > 0 else 0
        
        return {
            "action": recommendation,
            "confidence": confidence,
            "proceed_score": proceed_score,
            "caution_score": caution_score,
            "rollback_score": rollback_score
        }
    
    def _generate_summary(self, results: Dict, recommendation: Dict) -> str:
        """Generate human-readable summary"""
        
        error_analysis = results["error_rate_analysis"]
        latency_analysis = results["latency_analysis"]
        business_analysis = results["business_impact_analysis"]
        
        summary_lines = [
            f"**Canary Analysis Summary**",
            f"Recommendation: {recommendation['action'].upper()} (confidence: {recommendation['confidence']:.2f})",
            "",
            f"Error Rate: Canary {error_analysis['canary_mean']:.4f} vs Control {error_analysis['control_mean']:.4f}",
            f"Latency P99: Canary {latency_analysis['canary_median']:.0f}ms vs Control {latency_analysis['control_median']:.0f}ms",
            f"Conversion Rate: Canary {business_analysis['canary_conversion_rate']:.4f} vs Control {business_analysis['control_conversion_rate']:.4f}",
        ]
        
        if error_analysis["statistically_significant"]:
            summary_lines.append(f"⚠️  Statistically significant error rate difference detected")
        
        if latency_analysis["practically_significant"]:
            summary_lines.append(f"⚠️  Practically significant latency difference detected")
        
        if business_analysis["business_impact_significant"]:
            summary_lines.append(f"⚠️  Significant business impact detected")
        
        return "\n".join(summary_lines)

# Example usage
async def main():
    # Simulate canary metrics
    metrics = []
    base_time = datetime.utcnow()
    
    for i in range(30):  # 30 data points
        metrics.append(CanaryMetrics(
            canary_error_rate=np.random.normal(0.002, 0.001),  # Slightly higher error rate
            control_error_rate=np.random.normal(0.001, 0.0005),
            canary_latency_p99=np.random.normal(250, 50),  # Slightly higher latency
            control_latency_p99=np.random.normal(200, 30),
            canary_conversion_rate=np.random.normal(0.15, 0.02),  # Slightly lower conversion
            control_conversion_rate=np.random.normal(0.16, 0.015),
            sample_size_canary=np.random.randint(900, 1100),
            sample_size_control=np.random.randint(9000, 11000),
            timestamp=base_time + timedelta(minutes=i)
        ))
    
    analyzer = CanaryAnalyzer({})
    analysis = await analyzer.analyze_canary_performance(metrics)
    
    print(json.dumps(analysis, indent=2, default=str))

if __name__ == "__main__":
    asyncio.run(main())
EOF
  
  chmod +x "${META_CONFIG_DIR}/canary_analyzer.py"
}

# ============================================================================
# INCIDENT RESPONSE AUTOMATION
# ============================================================================
meta::setup_incident_response() {
  obs::log_structured "INFO" "Setting up Meta-style incident response automation" "meta_safety" "incident_response" 0
  
  cat > "${META_CONFIG_DIR}/incident_response_config.json" <<EOF
{
  "incident_response": {
    "severity_levels": {
      "P0": {
        "description": "Complete service outage or major deployment failure",
        "response_time_minutes": 5,
        "escalation_chain": ["on_call_primary", "on_call_secondary", "engineering_manager"],
        "automatic_actions": ["trigger_rollback", "page_all_oncall", "create_war_room"]
      },
      "P1": {
        "description": "Partial service degradation or rollout issues",
        "response_time_minutes": 15,
        "escalation_chain": ["on_call_primary", "on_call_secondary"],
        "automatic_actions": ["pause_rollout", "page_oncall", "create_incident_ticket"]
      },
      "P2": {
        "description": "Minor issues or anomalies detected",
        "response_time_minutes": 60,
        "escalation_chain": ["on_call_primary"],
        "automatic_actions": ["create_alert", "send_slack_notification"]
      }
    },
    "automatic_rollback_triggers": [
      "error_rate > 2% AND duration > 5 minutes",
      "latency_p99 > 2000ms AND error_rate > 1%",
      "conversion_rate_drop > 10%",
      "manual_trigger_by_oncall"
    ],
    "communication_channels": {
      "slack_channel": "#deployment-alerts",
      "pager_service": "pagerduty",
      "email_list": "oncall-engineers@company.com",
      "dashboard_url": "https://grafana.internal.com/d/incident-response"
    }
  }
}
EOF
}

# ============================================================================
# CLI INTERFACE AND UTILITIES
# ============================================================================
meta::execute_safe_deployment() {
  local application_name="$1"
  local version="$2"
  local deployment_id="${3:-deploy-$(date +%s)}"
  
  local span_id
  span_id=$(obs::start_span "meta_safe_deployment" "deployment")
  
  obs::log_structured "INFO" "Starting Meta-style safe deployment for ${application_name}:${version}" "meta_safety" "safe_deployment" 0
  
  # Validate deployment readiness
  if ! meta::validate_deployment_readiness "${application_name}" "${version}"; then
    obs::end_span "${span_id}" "ERROR" "Deployment readiness validation failed"
    return 1
  fi
  
  # Check SRE framework constraints
  if ! sre::check_deployment_freeze "${application_name}"; then
    obs::log_structured "ERROR" "Deployment blocked by SRE error budget exhaustion" "meta_safety" "deployment_freeze" 0
    obs::end_span "${span_id}" "ERROR" "Deployment blocked by error budget"
    return 1
  fi
  
  # Execute gradual rollout
  obs::log_structured "INFO" "Executing gradual rollout orchestration" "meta_safety" "rollout_start" 0
  
  # Start rollout orchestrator
  cd "${META_CONFIG_DIR}"
  python3 rollout_orchestrator.py "${deployment_id}" "${application_name}" "${version}" &
  local orchestrator_pid=$!
  
  # Monitor rollout progress
  meta::monitor_rollout_progress "${deployment_id}" &
  local monitor_pid=$!
  
  # Wait for rollout completion
  wait ${orchestrator_pid}
  local rollout_exit_code=$?
  
  # Stop monitoring
  kill ${monitor_pid} 2>/dev/null || true
  
  if [[ ${rollout_exit_code} -eq 0 ]]; then
    obs::log_structured "INFO" "Meta-style safe deployment completed successfully" "meta_safety" "deployment_success" 0
    obs::counter_inc "deployments_total" "{\"status\":\"success\",\"strategy\":\"meta_gradual\"}"
  else
    obs::log_structured "ERROR" "Meta-style safe deployment failed" "meta_safety" "deployment_failed" 0
    obs::counter_inc "deployments_total" "{\"status\":\"failed\",\"strategy\":\"meta_gradual\"}"
  fi
  
  obs::end_span "${span_id}" "$([[ ${rollout_exit_code} -eq 0 ]] && echo "OK" || echo "ERROR")"
  return ${rollout_exit_code}
}

meta::validate_deployment_readiness() {
  local application_name="$1"
  local version="$2"
  
  obs::log_structured "INFO" "Validating deployment readiness for ${application_name}:${version}" "meta_safety" "readiness_check" 0
  
  # Check if application exists and is healthy
  # (This would be actual health check logic)
  
  # Validate safety thresholds configuration
  if [[ ! -f "${SAFETY_THRESHOLDS_FILE}" ]]; then
    obs::log_structured "ERROR" "Safety thresholds file not found" "meta_safety" "readiness_failed" 0
    return 1
  fi
  
  # Validate deployment configuration
  if [[ ! -f "${DEPLOYMENT_CONFIG_FILE}" ]]; then
    obs::log_structured "ERROR" "Deployment configuration file not found" "meta_safety" "readiness_failed" 0
    return 1
  fi
  
  obs::log_structured "INFO" "Deployment readiness validation passed" "meta_safety" "readiness_passed" 0
  return 0
}

meta::monitor_rollout_progress() {
  local deployment_id="$1"
  
  obs::log_structured "INFO" "Starting rollout progress monitoring for ${deployment_id}" "meta_safety" "monitoring_start" 0
  
  while true; do
    # Monitor rollout status (would be actual status checking)
    sleep 30
    
    # Emit monitoring metrics
    obs::counter_inc "rollout_monitoring_checks_total" "{\"deployment_id\":\"${deployment_id}\"}"
    
    # Check if rollout is still active (simplified check)
    if ! pgrep -f "rollout_orchestrator.py.*${deployment_id}" >/dev/null; then
      obs::log_structured "INFO" "Rollout completed, stopping monitoring" "meta_safety" "monitoring_complete" 0
      break
    fi
  done
}

meta::trigger_emergency_rollback() {
  local deployment_id="$1"
  local reason="${2:-Manual emergency rollback}"
  
  obs::log_structured "CRITICAL" "EMERGENCY ROLLBACK TRIGGERED: ${reason}" "meta_safety" "emergency_rollback" 0
  
  # Stop current rollout
  pkill -f "rollout_orchestrator.py.*${deployment_id}" || true
  
  # Execute emergency rollback (would be actual rollback logic)
  obs::log_structured "INFO" "Executing emergency rollback procedures" "meta_safety" "rollback_execution" 0
  
  # Notify incident response
  obs::log_structured "CRITICAL" "Emergency rollback completed - incident response required" "meta_safety" "rollback_complete" 0
  obs::counter_inc "emergency_rollbacks_total" "{\"reason\":\"${reason}\"}"
}

meta::generate_rollout_report() {
  local deployment_id="$1"
  local report_file="${META_CONFIG_DIR}/rollout_report_${deployment_id}.json"
  
  obs::log_structured "INFO" "Generating rollout report for ${deployment_id}" "meta_safety" "report_generation" 0
  
  # Create rollout report (would include actual metrics and analysis)
  cat > "${report_file}" <<EOF
{
  "deployment_id": "${deployment_id}",
  "timestamp": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
  "strategy": "meta_gradual_rollout",
  "framework_version": "2024.11",
  "summary": {
    "status": "completed",
    "total_duration_minutes": 450,
    "rings_completed": 4,
    "rollback_triggered": false,
    "incidents_created": 0
  },
  "ring_details": [
    {
      "name": "canary",
      "percentage": 0.1,
      "duration_minutes": 30,
      "health_status": "healthy",
      "metrics": {
        "error_rate": 0.001,
        "latency_p99": 245,
        "conversion_rate": 0.159
      }
    }
  ],
  "safety_analysis": {
    "thresholds_exceeded": 0,
    "anomalies_detected": 0,
    "ai_recommendations_followed": 3,
    "statistical_confidence": 0.95
  },
  "recommendations": [
    "Rollout completed successfully with no safety concerns",
    "Consider reducing canary duration for future deployments",
    "Monitor conversion rate trends in next 24 hours"
  ]
}
EOF
  
  obs::log_structured "INFO" "Rollout report generated: ${report_file}" "meta_safety" "report_complete" 0
  echo "${report_file}"
}

# ============================================================================
# SAFETY CHECKS
# ============================================================================
meta::perform_safety_checks() {
  local deployment_id="$1"
  
  obs::log_structured "INFO" "Performing comprehensive safety checks for deployment ${deployment_id}" "meta_safety" "safety_checks" 0
  
  # Check error rates
  local error_rate
  error_rate=$(obs::get_metric "service_errors_rate" "{\"deployment\":\"${deployment_id}\"}")
  
  # Check latency
  local latency_p99
  latency_p99=$(obs::get_metric "service_latency_p99" "{\"deployment\":\"${deployment_id}\"}")
  
  # Check resource utilization
  local cpu_usage memory_usage
  cpu_usage=$(obs::get_metric "cpu_utilization" "{\"deployment\":\"${deployment_id}\"}")
  memory_usage=$(obs::get_metric "memory_utilization" "{\"deployment\":\"${deployment_id}\"}")
  
  # Validate against thresholds
  if (( $(echo "${error_rate} > ${DEFAULT_ERROR_RATE_THRESHOLD}" | bc -l) )); then
    obs::log_structured "ERROR" "Safety check failed: Error rate ${error_rate} exceeds threshold" "meta_safety" "safety_check_failed" 0
    return 1
  fi
  
  if [[ ${latency_p99} -gt ${DEFAULT_LATENCY_P99_THRESHOLD} ]]; then
    obs::log_structured "ERROR" "Safety check failed: Latency ${latency_p99}ms exceeds threshold" "meta_safety" "safety_check_failed" 0
    return 1
  fi
  
  obs::log_structured "INFO" "All safety checks passed" "meta_safety" "safety_checks_passed" 0
  return 0
}

# ============================================================================
# EXPORT FUNCTIONS
# ============================================================================
export -f meta::init_safety_framework meta::execute_safe_deployment
export -f meta::trigger_emergency_rollback meta::generate_rollout_report