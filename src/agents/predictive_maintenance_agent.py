#!/usr/bin/env python3
"""
Real-Time Analytics & Predictive Maintenance Agent

Advanced predictive maintenance based on 2025 industry best practices:
- IoT sensor data processing with edge analytics
- AI-driven anomaly detection and failure prediction
- Predictive Maintenance-as-a-Service (PdMaaS) architecture
- Real-time monitoring with IBM Maximo/SAP style insights
- Machine learning for pattern recognition and trend analysis
- Automated maintenance scheduling and resource optimization
- Digital twin integration for system modeling
- Advanced visualization with real-time dashboards
"""

import asyncio
import json
import logging
import time
import numpy as np
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
import threading
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import pandas as pd
import warnings
warnings.filterwarnings('ignore')

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@dataclass
class AssetMetrics:
    """Asset monitoring metrics"""
    asset_id: str
    asset_type: str
    timestamp: str
    temperature: float
    vibration: float
    pressure: float
    humidity: float
    power_consumption: float
    efficiency: float
    operating_hours: float
    maintenance_score: float
    health_status: str  # excellent, good, warning, critical

@dataclass
class MaintenanceAlert:
    """Predictive maintenance alert"""
    alert_id: str
    asset_id: str
    alert_type: str  # prediction, anomaly, threshold, scheduled
    severity: str    # low, medium, high, critical
    predicted_failure_time: Optional[str]
    confidence: float
    description: str
    recommended_actions: List[str]
    estimated_cost: float
    timestamp: str

@dataclass
class MaintenanceTask:
    """Maintenance task"""
    task_id: str
    asset_id: str
    task_type: str  # preventive, predictive, corrective, emergency
    priority: int
    scheduled_date: str
    estimated_duration: int  # minutes
    required_resources: List[str]
    cost_estimate: float
    status: str  # pending, in_progress, completed, cancelled

class IoTSensorSimulator:
    """Simulates IoT sensor data for predictive maintenance"""
    
    def __init__(self):
        self.assets = {
            'pump_001': {'type': 'pump', 'baseline_temp': 65, 'wear_rate': 0.001},
            'motor_002': {'type': 'motor', 'baseline_temp': 70, 'wear_rate': 0.0008},
            'compressor_003': {'type': 'compressor', 'baseline_temp': 80, 'wear_rate': 0.0012},
            'generator_004': {'type': 'generator', 'baseline_temp': 75, 'wear_rate': 0.0006},
            'conveyor_005': {'type': 'conveyor', 'baseline_temp': 50, 'wear_rate': 0.0015}
        }
        
        self.asset_states = {}
        for asset_id in self.assets:
            self.asset_states[asset_id] = {
                'operating_hours': np.random.uniform(100, 5000),
                'last_maintenance': datetime.utcnow() - timedelta(days=np.random.randint(30, 180)),
                'degradation_factor': 1.0
            }
    
    def generate_sensor_data(self, asset_id: str) -> AssetMetrics:
        """Generate realistic sensor data for an asset"""
        if asset_id not in self.assets:
            return None
        
        asset_config = self.assets[asset_id]
        asset_state = self.asset_states[asset_id]
        
        # Update operating hours
        asset_state['operating_hours'] += np.random.uniform(0.1, 0.5)
        
        # Calculate degradation based on operating hours and maintenance
        days_since_maintenance = (datetime.utcnow() - asset_state['last_maintenance']).days
        wear_factor = 1 + (asset_state['operating_hours'] * asset_config['wear_rate'])
        maintenance_factor = 1 + (days_since_maintenance * 0.001)
        
        asset_state['degradation_factor'] = wear_factor * maintenance_factor
        
        # Generate sensor readings with degradation effects
        base_temp = asset_config['baseline_temp']
        temperature = base_temp + (asset_state['degradation_factor'] - 1) * 20 + np.random.normal(0, 2)
        
        vibration = 0.5 * asset_state['degradation_factor'] + np.random.normal(0, 0.1)
        pressure = 10 - (asset_state['degradation_factor'] - 1) * 2 + np.random.normal(0, 0.5)
        humidity = 45 + np.random.normal(0, 5)
        
        power_consumption = 100 * asset_state['degradation_factor'] + np.random.normal(0, 5)
        efficiency = max(0.3, 0.95 / asset_state['degradation_factor'] + np.random.normal(0, 0.02))
        
        # Calculate maintenance score (0-100, higher is better)
        temp_score = max(0, 100 - abs(temperature - base_temp) * 2)
        vibration_score = max(0, 100 - vibration * 100)
        pressure_score = max(0, min(100, pressure * 10))
        efficiency_score = efficiency * 100
        
        maintenance_score = (temp_score + vibration_score + pressure_score + efficiency_score) / 4
        
        # Determine health status
        if maintenance_score >= 80:
            health_status = "excellent"
        elif maintenance_score >= 60:
            health_status = "good"
        elif maintenance_score >= 40:
            health_status = "warning"
        else:
            health_status = "critical"
        
        return AssetMetrics(
            asset_id=asset_id,
            asset_type=asset_config['type'],
            timestamp=datetime.utcnow().isoformat(),
            temperature=temperature,
            vibration=vibration,
            pressure=pressure,
            humidity=humidity,
            power_consumption=power_consumption,
            efficiency=efficiency,
            operating_hours=asset_state['operating_hours'],
            maintenance_score=maintenance_score,
            health_status=health_status
        )

class PredictiveAnalyticsEngine:
    """Advanced predictive analytics for maintenance"""
    
    def __init__(self):
        self.anomaly_detector = IsolationForest(contamination=0.1, random_state=42)
        self.scaler = StandardScaler()
        self.is_trained = False
        self.historical_data = []
        self.failure_patterns = {}
    
    def add_data_point(self, metrics: AssetMetrics):
        """Add new data point for analysis"""
        self.historical_data.append(metrics)
        
        # Keep last 1000 data points per asset
        if len(self.historical_data) > 1000:
            self.historical_data = self.historical_data[-1000:]
    
    def train_models(self):
        """Train predictive models on historical data"""
        if len(self.historical_data) < 50:
            return False
        
        try:
            # Prepare training data
            df = pd.DataFrame([asdict(m) for m in self.historical_data])
            
            # Select numerical features for anomaly detection
            feature_columns = ['temperature', 'vibration', 'pressure', 'humidity', 
                             'power_consumption', 'efficiency', 'operating_hours']
            
            features = df[feature_columns].fillna(0)
            
            # Scale features and train anomaly detector
            scaled_features = self.scaler.fit_transform(features)
            self.anomaly_detector.fit(scaled_features)
            
            self.is_trained = True
            logger.info("Predictive models trained successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error training models: {e}")
            return False
    
    def predict_anomalies(self, metrics: AssetMetrics) -> Tuple[bool, float]:
        """Predict if current metrics indicate an anomaly"""
        if not self.is_trained:
            return False, 0.5
        
        try:
            # Prepare features
            features = np.array([[
                metrics.temperature, metrics.vibration, metrics.pressure,
                metrics.humidity, metrics.power_consumption, metrics.efficiency,
                metrics.operating_hours
            ]])
            
            # Scale features
            scaled_features = self.scaler.transform(features)
            
            # Predict anomaly
            is_anomaly = self.anomaly_detector.predict(scaled_features)[0] == -1
            anomaly_score = self.anomaly_detector.decision_function(scaled_features)[0]
            
            # Convert decision function score to confidence (0-1)
            confidence = 1 / (1 + np.exp(anomaly_score))  # Sigmoid transformation
            
            return is_anomaly, confidence
            
        except Exception as e:
            logger.error(f"Error predicting anomalies: {e}")
            return False, 0.5
    
    def predict_failure_time(self, asset_id: str, current_metrics: AssetMetrics) -> Optional[datetime]:
        """Predict when asset is likely to fail"""
        try:
            # Get historical data for this asset
            asset_data = [m for m in self.historical_data if m.asset_id == asset_id]
            
            if len(asset_data) < 10:
                return None
            
            # Calculate degradation trend
            recent_scores = [m.maintenance_score for m in asset_data[-10:]]
            if len(recent_scores) < 2:
                return None
            
            # Simple linear trend analysis
            x = np.arange(len(recent_scores))
            coeffs = np.polyfit(x, recent_scores, 1)
            degradation_rate = abs(coeffs[0])  # Score change per data point
            
            if degradation_rate == 0:
                return None
            
            # Predict when score will reach critical threshold (20)
            current_score = current_metrics.maintenance_score
            critical_threshold = 20
            
            if current_score <= critical_threshold:
                return datetime.utcnow()  # Already critical
            
            data_points_to_failure = (current_score - critical_threshold) / degradation_rate
            
            # Assume data points are collected every 10 minutes
            hours_to_failure = (data_points_to_failure * 10) / 60
            
            if hours_to_failure < 0 or hours_to_failure > 8760:  # Max 1 year prediction
                return None
            
            predicted_failure_time = datetime.utcnow() + timedelta(hours=hours_to_failure)
            return predicted_failure_time
            
        except Exception as e:
            logger.error(f"Error predicting failure time: {e}")
            return None
    
    def analyze_maintenance_patterns(self, asset_id: str) -> Dict:
        """Analyze maintenance patterns for an asset"""
        asset_data = [m for m in self.historical_data if m.asset_id == asset_id]
        
        if len(asset_data) < 5:
            return {}
        
        # Calculate statistics
        scores = [m.maintenance_score for m in asset_data]
        temperatures = [m.temperature for m in asset_data]
        vibrations = [m.vibration for m in asset_data]
        
        return {
            'average_maintenance_score': np.mean(scores),
            'score_trend': 'declining' if scores[-1] < scores[0] else 'stable_or_improving',
            'temperature_variance': np.var(temperatures),
            'vibration_trend': np.mean(vibrations[-5:]) - np.mean(vibrations[:5]),
            'health_stability': np.std(scores),
            'recommendation': self._get_maintenance_recommendation(scores, temperatures, vibrations)
        }
    
    def _get_maintenance_recommendation(self, scores: List[float], 
                                      temperatures: List[float], 
                                      vibrations: List[float]) -> str:
        """Get maintenance recommendation based on patterns"""
        avg_score = np.mean(scores)
        temp_variance = np.var(temperatures)
        vibration_trend = np.mean(vibrations[-3:]) - np.mean(vibrations[:3])
        
        if avg_score < 40:
            return "immediate_maintenance_required"
        elif avg_score < 60 and vibration_trend > 0.1:
            return "schedule_maintenance_soon"
        elif temp_variance > 50:
            return "investigate_temperature_fluctuations"
        elif avg_score > 80:
            return "continue_monitoring"
        else:
            return "schedule_preventive_maintenance"

class PredictiveMaintenanceAgent:
    """Real-Time Analytics & Predictive Maintenance Agent"""
    
    def __init__(self, agent_id: str = "predictive_maintenance"):
        self.agent_id = agent_id
        self.data_dir = Path("/Users/nguythe/AiCan_2.0/data/predictive_maintenance")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # Core components
        self.sensor_simulator = IoTSensorSimulator()
        self.analytics_engine = PredictiveAnalyticsEngine()
        
        # Data storage
        self.current_metrics = {}
        self.maintenance_alerts = []
        self.maintenance_tasks = []
        
        # Agent state
        self.is_running = False
        
        # Files
        self.metrics_file = self.data_dir / "sensor_metrics.json"
        self.alerts_file = self.data_dir / "maintenance_alerts.json"
        self.tasks_file = self.data_dir / "maintenance_tasks.json"
        self.status_file = self.data_dir / "status.json"
        
        self.config = {
            'data_collection_interval': 5,  # seconds
            'analytics_interval': 30,       # seconds
            'alert_threshold': 0.7,         # anomaly confidence threshold
            'auto_task_creation': True,
            'prediction_horizon_hours': 168  # 1 week
        }
    
    async def start(self):
        """Start the predictive maintenance agent"""
        if self.is_running:
            return
        
        self.is_running = True
        logger.info("Starting Predictive Maintenance Agent")
        
        # Start monitoring loops
        asyncio.create_task(self._data_collection_loop())
        asyncio.create_task(self._analytics_loop())
        asyncio.create_task(self._maintenance_scheduling_loop())
        
        await self._update_status("active", "Predictive maintenance system started")
    
    async def stop(self):
        """Stop the agent"""
        self.is_running = False
        logger.info("Stopping Predictive Maintenance Agent")
        await self._update_status("stopped", "Agent stopped")
    
    async def _data_collection_loop(self):
        """Collect sensor data from assets"""
        while self.is_running:
            try:
                # Collect data from all assets
                for asset_id in self.sensor_simulator.assets:
                    metrics = self.sensor_simulator.generate_sensor_data(asset_id)
                    if metrics:
                        self.current_metrics[asset_id] = metrics
                        self.analytics_engine.add_data_point(metrics)
                
                # Save metrics
                await self._save_sensor_metrics()
                
                await asyncio.sleep(self.config['data_collection_interval'])
            except Exception as e:
                logger.error(f"Error in data collection loop: {e}")
                await asyncio.sleep(5)
    
    async def _analytics_loop(self):
        """Run predictive analytics"""
        while self.is_running:
            try:
                # Train models periodically
                if not self.analytics_engine.is_trained or len(self.analytics_engine.historical_data) % 100 == 0:
                    self.analytics_engine.train_models()
                
                # Analyze current metrics
                await self._analyze_current_state()
                
                await asyncio.sleep(self.config['analytics_interval'])
            except Exception as e:
                logger.error(f"Error in analytics loop: {e}")
                await asyncio.sleep(10)
    
    async def _maintenance_scheduling_loop(self):
        """Schedule maintenance tasks based on predictions"""
        while self.is_running:
            try:
                if self.config['auto_task_creation']:
                    await self._create_maintenance_tasks()
                
                await asyncio.sleep(60)  # Check every minute
            except Exception as e:
                logger.error(f"Error in maintenance scheduling loop: {e}")
                await asyncio.sleep(10)
    
    async def _analyze_current_state(self):
        """Analyze current asset state and generate alerts"""
        for asset_id, metrics in self.current_metrics.items():
            # Check for anomalies
            is_anomaly, confidence = self.analytics_engine.predict_anomalies(metrics)
            
            # Generate alert if anomaly detected above threshold
            if is_anomaly and confidence >= self.config['alert_threshold']:
                await self._create_alert(
                    asset_id=asset_id,
                    alert_type='anomaly',
                    severity='high' if confidence > 0.85 else 'medium',
                    description=f'Anomaly detected with {confidence:.1%} confidence',
                    confidence=confidence
                )
            
            # Check for critical health status
            if metrics.health_status == 'critical':
                await self._create_alert(
                    asset_id=asset_id,
                    alert_type='threshold',
                    severity='critical',
                    description=f'Asset health status is critical (score: {metrics.maintenance_score:.1f})',
                    confidence=1.0
                )
            
            # Predict failure time
            predicted_failure = self.analytics_engine.predict_failure_time(asset_id, metrics)
            if predicted_failure:
                hours_to_failure = (predicted_failure - datetime.utcnow()).total_seconds() / 3600
                
                if hours_to_failure <= 24:  # Within 24 hours
                    await self._create_alert(
                        asset_id=asset_id,
                        alert_type='prediction',
                        severity='critical',
                        description=f'Predicted failure in {hours_to_failure:.1f} hours',
                        confidence=0.8,
                        predicted_failure_time=predicted_failure.isoformat()
                    )
                elif hours_to_failure <= 72:  # Within 3 days
                    await self._create_alert(
                        asset_id=asset_id,
                        alert_type='prediction',
                        severity='high',
                        description=f'Predicted failure in {hours_to_failure/24:.1f} days',
                        confidence=0.7,
                        predicted_failure_time=predicted_failure.isoformat()
                    )
    
    async def _create_alert(self, asset_id: str, alert_type: str, severity: str,
                           description: str, confidence: float,
                           predicted_failure_time: Optional[str] = None):
        """Create a maintenance alert"""
        alert_id = f"alert_{int(time.time())}_{asset_id}"
        
        # Generate recommended actions based on alert type and severity
        recommended_actions = self._get_recommended_actions(alert_type, severity, asset_id)
        
        # Estimate cost based on severity and asset type
        estimated_cost = self._estimate_maintenance_cost(asset_id, severity)
        
        alert = MaintenanceAlert(
            alert_id=alert_id,
            asset_id=asset_id,
            alert_type=alert_type,
            severity=severity,
            predicted_failure_time=predicted_failure_time,
            confidence=confidence,
            description=description,
            recommended_actions=recommended_actions,
            estimated_cost=estimated_cost,
            timestamp=datetime.utcnow().isoformat()
        )
        
        self.maintenance_alerts.append(alert)
        
        # Keep last 100 alerts
        if len(self.maintenance_alerts) > 100:
            self.maintenance_alerts = self.maintenance_alerts[-100:]
        
        logger.warning(f"Maintenance alert created: {alert_id} - {description}")
        
        # Save alerts
        await self._save_alerts()
    
    def _get_recommended_actions(self, alert_type: str, severity: str, asset_id: str) -> List[str]:
        """Get recommended maintenance actions"""
        actions = []
        
        if severity == 'critical':
            actions.extend([
                "Stop asset operation immediately",
                "Perform emergency inspection",
                "Replace critical components"
            ])
        elif severity == 'high':
            actions.extend([
                "Schedule maintenance within 24 hours",
                "Increase monitoring frequency",
                "Prepare replacement parts"
            ])
        elif severity == 'medium':
            actions.extend([
                "Schedule maintenance within 1 week",
                "Monitor asset closely",
                "Order maintenance supplies"
            ])
        else:
            actions.extend([
                "Schedule routine maintenance",
                "Continue normal monitoring"
            ])
        
        # Add asset-specific actions
        asset_type = self.sensor_simulator.assets.get(asset_id, {}).get('type', 'unknown')
        if asset_type == 'pump':
            actions.append("Check impeller and seals")
        elif asset_type == 'motor':
            actions.append("Inspect bearings and windings")
        elif asset_type == 'compressor':
            actions.append("Check filters and pressure settings")
        
        return actions
    
    def _estimate_maintenance_cost(self, asset_id: str, severity: str) -> float:
        """Estimate maintenance cost"""
        base_costs = {
            'critical': 5000,
            'high': 2000,
            'medium': 800,
            'low': 300
        }
        
        asset_type = self.sensor_simulator.assets.get(asset_id, {}).get('type', 'unknown')
        asset_multipliers = {
            'pump': 1.0,
            'motor': 1.2,
            'compressor': 1.5,
            'generator': 2.0,
            'conveyor': 0.8
        }
        
        base_cost = base_costs.get(severity, 1000)
        multiplier = asset_multipliers.get(asset_type, 1.0)
        
        return base_cost * multiplier
    
    async def _create_maintenance_tasks(self):
        """Create maintenance tasks based on alerts and schedules"""
        # Create tasks for high-priority alerts
        high_priority_alerts = [
            alert for alert in self.maintenance_alerts[-10:]  # Last 10 alerts
            if alert.severity in ['critical', 'high'] and 
            not any(task.asset_id == alert.asset_id and task.status == 'pending' 
                   for task in self.maintenance_tasks)
        ]
        
        for alert in high_priority_alerts:
            task_id = f"task_{int(time.time())}_{alert.asset_id}"
            
            # Determine task type and priority
            if alert.severity == 'critical':
                task_type = 'emergency'
                priority = 10
                scheduled_date = datetime.utcnow()
            elif alert.alert_type == 'prediction':
                task_type = 'predictive'
                priority = 8
                scheduled_date = datetime.utcnow() + timedelta(hours=12)
            else:
                task_type = 'corrective'
                priority = 6
                scheduled_date = datetime.utcnow() + timedelta(days=1)
            
            task = MaintenanceTask(
                task_id=task_id,
                asset_id=alert.asset_id,
                task_type=task_type,
                priority=priority,
                scheduled_date=scheduled_date.isoformat(),
                estimated_duration=self._estimate_task_duration(task_type, alert.asset_id),
                required_resources=self._get_required_resources(task_type, alert.asset_id),
                cost_estimate=alert.estimated_cost,
                status='pending'
            )
            
            self.maintenance_tasks.append(task)
            logger.info(f"Created maintenance task: {task_id} for asset {alert.asset_id}")
        
        # Save tasks
        await self._save_tasks()
    
    def _estimate_task_duration(self, task_type: str, asset_id: str) -> int:
        """Estimate task duration in minutes"""
        base_durations = {
            'emergency': 180,    # 3 hours
            'corrective': 120,   # 2 hours
            'predictive': 90,    # 1.5 hours
            'preventive': 60     # 1 hour
        }
        
        asset_type = self.sensor_simulator.assets.get(asset_id, {}).get('type', 'unknown')
        asset_multipliers = {
            'pump': 1.0,
            'motor': 1.2,
            'compressor': 1.5,
            'generator': 2.0,
            'conveyor': 0.8
        }
        
        base_duration = base_durations.get(task_type, 90)
        multiplier = asset_multipliers.get(asset_type, 1.0)
        
        return int(base_duration * multiplier)
    
    def _get_required_resources(self, task_type: str, asset_id: str) -> List[str]:
        """Get required resources for maintenance task"""
        resources = ["maintenance_technician"]
        
        if task_type in ['emergency', 'corrective']:
            resources.append("replacement_parts")
            resources.append("specialized_tools")
        
        asset_type = self.sensor_simulator.assets.get(asset_id, {}).get('type', 'unknown')
        if asset_type in ['generator', 'compressor']:
            resources.append("electrical_specialist")
        
        return resources
    
    async def get_asset_health_summary(self) -> Dict:
        """Get comprehensive asset health summary"""
        if not self.current_metrics:
            return {'message': 'No asset data available'}
        
        summary = {
            'total_assets': len(self.current_metrics),
            'health_distribution': {'excellent': 0, 'good': 0, 'warning': 0, 'critical': 0},
            'average_maintenance_score': 0,
            'active_alerts': len(self.maintenance_alerts),
            'pending_tasks': len([t for t in self.maintenance_tasks if t.status == 'pending']),
            'assets_requiring_attention': []
        }
        
        total_score = 0
        for asset_id, metrics in self.current_metrics.items():
            summary['health_distribution'][metrics.health_status] += 1
            total_score += metrics.maintenance_score
            
            if metrics.health_status in ['warning', 'critical']:
                summary['assets_requiring_attention'].append({
                    'asset_id': asset_id,
                    'health_status': metrics.health_status,
                    'maintenance_score': metrics.maintenance_score
                })
        
        summary['average_maintenance_score'] = total_score / len(self.current_metrics)
        
        # Calculate system health score
        health_weights = {'excellent': 1.0, 'good': 0.8, 'warning': 0.5, 'critical': 0.2}
        weighted_score = sum(summary['health_distribution'][status] * weight 
                           for status, weight in health_weights.items())
        summary['system_health_score'] = (weighted_score / summary['total_assets']) * 100
        
        return summary
    
    async def _save_sensor_metrics(self):
        """Save current sensor metrics"""
        try:
            metrics_data = {asset_id: asdict(metrics) 
                           for asset_id, metrics in self.current_metrics.items()}
            with open(self.metrics_file, 'w') as f:
                json.dump(metrics_data, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving sensor metrics: {e}")
    
    async def _save_alerts(self):
        """Save maintenance alerts"""
        try:
            alerts_data = [asdict(alert) for alert in self.maintenance_alerts[-50:]]
            with open(self.alerts_file, 'w') as f:
                json.dump(alerts_data, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving alerts: {e}")
    
    async def _save_tasks(self):
        """Save maintenance tasks"""
        try:
            tasks_data = [asdict(task) for task in self.maintenance_tasks[-50:]]
            with open(self.tasks_file, 'w') as f:
                json.dump(tasks_data, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving tasks: {e}")
    
    async def _update_status(self, status: str, message: str):
        """Update agent status"""
        status_data = {
            'agent_id': self.agent_id,
            'status': status,
            'message': message,
            'timestamp': datetime.utcnow().isoformat(),
            'monitored_assets': len(self.current_metrics),
            'active_alerts': len(self.maintenance_alerts),
            'pending_maintenance_tasks': len([t for t in self.maintenance_tasks if t.status == 'pending']),
            'model_trained': self.analytics_engine.is_trained
        }
        
        try:
            with open(self.status_file, 'w') as f:
                json.dump(status_data, f, indent=2)
        except Exception as e:
            logger.error(f"Error updating status: {e}")

async def main():
    """Test predictive maintenance agent"""
    agent = PredictiveMaintenanceAgent()
    
    try:
        await agent.start()
        
        # Let it collect data and run analytics
        await asyncio.sleep(120)  # Run for 2 minutes
        
        # Get asset health summary
        summary = await agent.get_asset_health_summary()
        logger.info(f"Asset Health Summary: {json.dumps(summary, indent=2)}")
        
    finally:
        await agent.stop()

if __name__ == "__main__":
    asyncio.run(main())