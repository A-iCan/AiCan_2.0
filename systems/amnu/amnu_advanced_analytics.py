#!/usr/bin/env python3
"""
AMNU Advanced Analytics & Intelligence System

Provides deep insights, predictive analytics, and AI-powered optimization
for the AMNU workflow orchestration platform.
"""

import asyncio
import json
import sqlite3
import statistics
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
import math

from amnu_unified_orchestrator import AmmuUnifiedOrchestrator, AmmuExecutionResult


@dataclass
class AnalyticsInsight:
    """Analytics insight with actionable recommendations"""
    category: str
    priority: str  # critical, high, medium, low
    title: str
    description: str
    impact: str
    recommendation: str
    confidence: float
    data_points: int
    timestamp: datetime


@dataclass
class PredictiveModel:
    """Predictive model results"""
    model_type: str
    accuracy: float
    predictions: Dict[str, float]
    confidence_intervals: Dict[str, Tuple[float, float]]
    last_trained: datetime
    data_quality: str


class AmmuAdvancedAnalytics:
    """Advanced analytics and intelligence system for AMNU"""
    
    def __init__(self, data_path: Optional[str] = None):
        self.data_path = Path(data_path or "/Users/nguythe/AiCan_2.0/data/amnu/analytics")
        self.data_path.mkdir(parents=True, exist_ok=True)
        
        # Initialize analytics database
        self.db_path = self.data_path / "analytics.db"
        self._initialize_database()
        
        # Analytics configuration
        self.config = {
            "analysis_window_days": 30,
            "trend_sensitivity": 0.1,
            "anomaly_threshold": 2.0,
            "prediction_horizon_hours": 24,
            "min_data_points": 10
        }
        
        # Model cache
        self.models = {}
        self.insights_cache = []
        
    def _initialize_database(self):
        """Initialize analytics database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS workflow_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME,
                    workflow_id TEXT,
                    execution_time REAL,
                    success BOOLEAN,
                    components_used TEXT,
                    error_type TEXT,
                    resource_usage TEXT
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS system_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME,
                    cpu_usage REAL,
                    memory_usage REAL,
                    disk_usage REAL,
                    network_io REAL,
                    active_workflows INTEGER,
                    queue_size INTEGER
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS insights (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME,
                    category TEXT,
                    priority TEXT,
                    title TEXT,
                    description TEXT,
                    recommendation TEXT,
                    confidence REAL,
                    status TEXT
                )
            """)
    
    async def record_workflow_execution(self, result: AmmuExecutionResult):
        """Record workflow execution for analytics"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO workflow_metrics 
                (timestamp, workflow_id, execution_time, success, components_used, error_type)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                datetime.now(),
                result.workflow_id,
                result.execution_time,
                result.success,
                json.dumps(result.components_used),
                json.dumps(result.errors) if result.errors else None
            ))
    
    async def record_system_metrics(self, metrics: Dict[str, Any]):
        """Record system metrics for analytics"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO system_metrics 
                (timestamp, cpu_usage, memory_usage, disk_usage, network_io, active_workflows, queue_size)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                datetime.now(),
                metrics.get("cpu_usage", 0),
                metrics.get("memory_usage", 0),
                metrics.get("disk_usage", 0),
                metrics.get("network_io", 0),
                metrics.get("active_workflows", 0),
                metrics.get("queue_size", 0)
            ))
    
    async def generate_performance_insights(self) -> List[AnalyticsInsight]:
        """Generate performance insights from historical data"""
        insights = []
        
        # Analyze execution time trends
        execution_trends = await self._analyze_execution_trends()
        insights.extend(execution_trends)
        
        # Analyze error patterns
        error_patterns = await self._analyze_error_patterns()
        insights.extend(error_patterns)
        
        # Analyze resource utilization
        resource_insights = await self._analyze_resource_utilization()
        insights.extend(resource_insights)
        
        # Analyze component performance
        component_insights = await self._analyze_component_performance()
        insights.extend(component_insights)
        
        # Cache insights
        self.insights_cache = insights
        
        # Store insights in database
        await self._store_insights(insights)
        
        return insights
    
    async def _analyze_execution_trends(self) -> List[AnalyticsInsight]:
        """Analyze workflow execution time trends"""
        insights = []
        
        with sqlite3.connect(self.db_path) as conn:
            # Get recent execution times
            cursor = conn.execute("""
                SELECT execution_time, timestamp 
                FROM workflow_metrics 
                WHERE timestamp > datetime('now', '-30 days')
                ORDER BY timestamp
            """)
            
            executions = cursor.fetchall()
            
            if len(executions) < self.config["min_data_points"]:
                return insights
            
            execution_times = [row[0] for row in executions]
            
            # Calculate trend metrics
            avg_time = statistics.mean(execution_times)
            median_time = statistics.median(execution_times)
            std_dev = statistics.stdev(execution_times) if len(execution_times) > 1 else 0
            
            # Recent vs historical comparison
            recent_times = execution_times[-10:] if len(execution_times) >= 10 else execution_times
            recent_avg = statistics.mean(recent_times)
            
            # Performance trend analysis
            if recent_avg > avg_time * 1.2:
                insights.append(AnalyticsInsight(
                    category="performance",
                    priority="high",
                    title="Performance Degradation Detected",
                    description=f"Recent workflow execution times ({recent_avg:.2f}s) are 20% higher than historical average ({avg_time:.2f}s)",
                    impact="Reduced system throughput and user experience",
                    recommendation="Investigate resource constraints, optimize workflow components, or scale infrastructure",
                    confidence=0.85,
                    data_points=len(executions),
                    timestamp=datetime.now()
                ))
            elif recent_avg < avg_time * 0.8:
                insights.append(AnalyticsInsight(
                    category="performance",
                    priority="medium",
                    title="Performance Improvement Observed",
                    description=f"Recent execution times ({recent_avg:.2f}s) show 20% improvement over historical average ({avg_time:.2f}s)",
                    impact="Improved system efficiency and user experience",
                    recommendation="Document optimization changes for replication across other workflows",
                    confidence=0.80,
                    data_points=len(executions),
                    timestamp=datetime.now()
                ))
            
            # Variability analysis
            if std_dev > avg_time * 0.5:
                insights.append(AnalyticsInsight(
                    category="reliability",
                    priority="medium",
                    title="High Execution Time Variability",
                    description=f"Execution times show high variability (std dev: {std_dev:.2f}s vs avg: {avg_time:.2f}s)",
                    impact="Inconsistent performance and unpredictable resource usage",
                    recommendation="Implement workflow optimization and resource allocation strategies",
                    confidence=0.75,
                    data_points=len(executions),
                    timestamp=datetime.now()
                ))
        
        return insights
    
    async def _analyze_error_patterns(self) -> List[AnalyticsInsight]:
        """Analyze workflow error patterns"""
        insights = []
        
        with sqlite3.connect(self.db_path) as conn:
            # Get error statistics
            cursor = conn.execute("""
                SELECT 
                    COUNT(*) as total_executions,
                    SUM(CASE WHEN success = 0 THEN 1 ELSE 0 END) as failed_executions,
                    error_type
                FROM workflow_metrics 
                WHERE timestamp > datetime('now', '-30 days')
                GROUP BY error_type
            """)
            
            error_stats = cursor.fetchall()
            
            total_executions = sum(row[0] for row in error_stats)
            failed_executions = sum(row[1] for row in error_stats if row[1] > 0)
            
            if total_executions > 0:
                error_rate = failed_executions / total_executions
                
                if error_rate > 0.1:  # 10% error rate threshold
                    insights.append(AnalyticsInsight(
                        category="reliability",
                        priority="critical",
                        title="High Error Rate Detected",
                        description=f"System error rate is {error_rate:.1%}, exceeding acceptable threshold of 10%",
                        impact="Reduced system reliability and potential data loss",
                        recommendation="Implement enhanced error handling, increase monitoring, and review workflow logic",
                        confidence=0.90,
                        data_points=total_executions,
                        timestamp=datetime.now()
                    ))
                
                # Analyze specific error patterns
                for _, failed_count, error_type in error_stats:
                    if error_type and failed_count > 5:
                        error_data = json.loads(error_type) if error_type else []
                        if error_data:
                            common_errors = {}
                            for error in error_data:
                                error_key = error.split(':')[0] if ':' in error else error
                                common_errors[error_key] = common_errors.get(error_key, 0) + 1
                            
                            most_common = max(common_errors.items(), key=lambda x: x[1])
                            
                            insights.append(AnalyticsInsight(
                                category="reliability",
                                priority="high",
                                title=f"Recurring Error Pattern: {most_common[0]}",
                                description=f"Error '{most_common[0]}' occurred {most_common[1]} times recently",
                                impact="Workflow failures and reduced automation effectiveness",
                                recommendation=f"Investigate and fix root cause of {most_common[0]} errors",
                                confidence=0.85,
                                data_points=failed_count,
                                timestamp=datetime.now()
                            ))
        
        return insights
    
    async def _analyze_resource_utilization(self) -> List[AnalyticsInsight]:
        """Analyze system resource utilization patterns"""
        insights = []
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT cpu_usage, memory_usage, active_workflows, timestamp
                FROM system_metrics 
                WHERE timestamp > datetime('now', '-7 days')
                ORDER BY timestamp
            """)
            
            metrics = cursor.fetchall()
            
            if len(metrics) < self.config["min_data_points"]:
                return insights
            
            cpu_values = [row[0] for row in metrics if row[0] is not None]
            memory_values = [row[1] for row in metrics if row[1] is not None]
            workflow_counts = [row[2] for row in metrics if row[2] is not None]
            
            if cpu_values:
                avg_cpu = statistics.mean(cpu_values)
                max_cpu = max(cpu_values)
                
                if avg_cpu > 75:
                    insights.append(AnalyticsInsight(
                        category="resource",
                        priority="high",
                        title="High CPU Utilization",
                        description=f"Average CPU usage is {avg_cpu:.1f}% with peak at {max_cpu:.1f}%",
                        impact="Potential performance bottlenecks and system instability",
                        recommendation="Consider scaling up compute resources or optimizing workflow efficiency",
                        confidence=0.85,
                        data_points=len(cpu_values),
                        timestamp=datetime.now()
                    ))
            
            if memory_values:
                avg_memory = statistics.mean(memory_values)
                max_memory = max(memory_values)
                
                if avg_memory > 85:
                    insights.append(AnalyticsInsight(
                        category="resource",
                        priority="critical",
                        title="High Memory Utilization",
                        description=f"Average memory usage is {avg_memory:.1f}% with peak at {max_memory:.1f}%",
                        impact="Risk of out-of-memory errors and system crashes",
                        recommendation="Increase memory allocation or implement memory optimization strategies",
                        confidence=0.90,
                        data_points=len(memory_values),
                        timestamp=datetime.now()
                    ))
            
            # Analyze workflow capacity
            if workflow_counts:
                avg_workflows = statistics.mean(workflow_counts)
                max_workflows = max(workflow_counts)
                
                if max_workflows > avg_workflows * 2:
                    insights.append(AnalyticsInsight(
                        category="capacity",
                        priority="medium",
                        title="Variable Workflow Load Detected",
                        description=f"Peak concurrent workflows ({max_workflows}) significantly exceed average ({avg_workflows:.1f})",
                        impact="Potential queue buildup during peak periods",
                        recommendation="Implement auto-scaling or load balancing for peak periods",
                        confidence=0.75,
                        data_points=len(workflow_counts),
                        timestamp=datetime.now()
                    ))
        
        return insights
    
    async def _analyze_component_performance(self) -> List[AnalyticsInsight]:
        """Analyze individual component performance"""
        insights = []
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT components_used, execution_time, success
                FROM workflow_metrics 
                WHERE timestamp > datetime('now', '-30 days')
                AND components_used IS NOT NULL
            """)
            
            executions = cursor.fetchall()
            
            if len(executions) < self.config["min_data_points"]:
                return insights
            
            # Analyze component performance
            component_stats = {}
            
            for components_json, exec_time, success in executions:
                try:
                    components = json.loads(components_json)
                    for component in components:
                        if component not in component_stats:
                            component_stats[component] = {
                                "times": [],
                                "successes": 0,
                                "total": 0
                            }
                        
                        component_stats[component]["times"].append(exec_time)
                        component_stats[component]["total"] += 1
                        if success:
                            component_stats[component]["successes"] += 1
                except (json.JSONDecodeError, TypeError):
                    continue
            
            # Generate component insights
            for component, stats in component_stats.items():
                if stats["total"] >= 5:  # Minimum executions for analysis
                    success_rate = stats["successes"] / stats["total"]
                    avg_time = statistics.mean(stats["times"])
                    
                    if success_rate < 0.9:  # 90% success rate threshold
                        insights.append(AnalyticsInsight(
                            category="component",
                            priority="high",
                            title=f"Low Success Rate: {component}",
                            description=f"Component '{component}' has {success_rate:.1%} success rate over {stats['total']} executions",
                            impact="Reduced workflow reliability and potential cascade failures",
                            recommendation=f"Investigate and improve reliability of {component} component",
                            confidence=0.85,
                            data_points=stats["total"],
                            timestamp=datetime.now()
                        ))
                    
                    # Compare component performance
                    all_times = [t for comp_stats in component_stats.values() for t in comp_stats["times"]]
                    overall_avg = statistics.mean(all_times)
                    
                    if avg_time > overall_avg * 1.5:
                        insights.append(AnalyticsInsight(
                            category="component",
                            priority="medium",
                            title=f"Slow Component: {component}",
                            description=f"Component '{component}' averages {avg_time:.2f}s, 50% slower than system average",
                            impact="Increased workflow execution times",
                            recommendation=f"Optimize performance of {component} component",
                            confidence=0.80,
                            data_points=stats["total"],
                            timestamp=datetime.now()
                        ))
        
        return insights
    
    async def _store_insights(self, insights: List[AnalyticsInsight]):
        """Store insights in database"""
        with sqlite3.connect(self.db_path) as conn:
            for insight in insights:
                conn.execute("""
                    INSERT INTO insights 
                    (timestamp, category, priority, title, description, recommendation, confidence, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    insight.timestamp,
                    insight.category,
                    insight.priority,
                    insight.title,
                    insight.description,
                    insight.recommendation,
                    insight.confidence,
                    "active"
                ))
    
    async def generate_predictive_models(self) -> Dict[str, PredictiveModel]:
        """Generate predictive models for workflow performance"""
        models = {}
        
        # Predict execution time
        execution_model = await self._build_execution_time_model()
        if execution_model:
            models["execution_time"] = execution_model
        
        # Predict failure probability
        failure_model = await self._build_failure_prediction_model()
        if failure_model:
            models["failure_probability"] = failure_model
        
        # Predict resource needs
        resource_model = await self._build_resource_prediction_model()
        if resource_model:
            models["resource_usage"] = resource_model
        
        self.models = models
        return models
    
    async def _build_execution_time_model(self) -> Optional[PredictiveModel]:
        """Build execution time prediction model"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT execution_time, components_used, timestamp
                FROM workflow_metrics 
                WHERE timestamp > datetime('now', '-30 days')
                AND success = 1
                ORDER BY timestamp
            """)
            
            data = cursor.fetchall()
            
            if len(data) < 20:
                return None
            
            # Simple time-based prediction (in a real system, use ML libraries)
            execution_times = [row[0] for row in data]
            recent_times = execution_times[-10:]
            
            # Simple moving average prediction
            predicted_time = statistics.mean(recent_times)
            confidence_interval = (
                predicted_time * 0.8,
                predicted_time * 1.2
            )
            
            # Calculate model accuracy (simplified)
            actual_recent = execution_times[-5:]
            predicted_recent = [statistics.mean(execution_times[i-5:i]) for i in range(len(execution_times)-5, len(execution_times))]
            
            if len(actual_recent) == len(predicted_recent):
                errors = [abs(a - p) / a for a, p in zip(actual_recent, predicted_recent) if a > 0]
                accuracy = 1.0 - statistics.mean(errors) if errors else 0.5
            else:
                accuracy = 0.5
            
            return PredictiveModel(
                model_type="execution_time_moving_average",
                accuracy=min(max(accuracy, 0.0), 1.0),
                predictions={"next_execution_time": predicted_time},
                confidence_intervals={"next_execution_time": confidence_interval},
                last_trained=datetime.now(),
                data_quality="good" if len(data) > 50 else "limited"
            )
    
    async def _build_failure_prediction_model(self) -> Optional[PredictiveModel]:
        """Build workflow failure prediction model"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT success, components_used, execution_time
                FROM workflow_metrics 
                WHERE timestamp > datetime('now', '-30 days')
            """)
            
            data = cursor.fetchall()
            
            if len(data) < 20:
                return None
            
            # Simple failure rate calculation
            total_executions = len(data)
            failed_executions = sum(1 for row in data if not row[0])
            failure_rate = failed_executions / total_executions
            
            # Predict failure probability
            recent_failures = sum(1 for row in data[-10:] if not row[0])
            recent_failure_rate = recent_failures / min(10, len(data))
            
            return PredictiveModel(
                model_type="failure_rate_trend",
                accuracy=0.7,  # Simplified accuracy estimate
                predictions={
                    "failure_probability": recent_failure_rate,
                    "expected_failures_per_hour": recent_failure_rate * 4  # Assuming 4 workflows/hour
                },
                confidence_intervals={
                    "failure_probability": (max(0, recent_failure_rate - 0.1), min(1, recent_failure_rate + 0.1))
                },
                last_trained=datetime.now(),
                data_quality="good" if total_executions > 50 else "limited"
            )
    
    async def _build_resource_prediction_model(self) -> Optional[PredictiveModel]:
        """Build resource usage prediction model"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT cpu_usage, memory_usage, active_workflows
                FROM system_metrics 
                WHERE timestamp > datetime('now', '-7 days')
                ORDER BY timestamp
            """)
            
            data = cursor.fetchall()
            
            if len(data) < 10:
                return None
            
            # Simple resource prediction
            cpu_values = [row[0] for row in data if row[0] is not None]
            memory_values = [row[1] for row in data if row[1] is not None]
            workflow_counts = [row[2] for row in data if row[2] is not None]
            
            predictions = {}
            confidence_intervals = {}
            
            if cpu_values:
                avg_cpu = statistics.mean(cpu_values[-10:])
                predictions["cpu_usage"] = avg_cpu
                confidence_intervals["cpu_usage"] = (avg_cpu * 0.9, avg_cpu * 1.1)
            
            if memory_values:
                avg_memory = statistics.mean(memory_values[-10:])
                predictions["memory_usage"] = avg_memory
                confidence_intervals["memory_usage"] = (avg_memory * 0.9, avg_memory * 1.1)
            
            if workflow_counts:
                avg_workflows = statistics.mean(workflow_counts[-10:])
                predictions["active_workflows"] = avg_workflows
                confidence_intervals["active_workflows"] = (max(0, avg_workflows - 2), avg_workflows + 2)
            
            return PredictiveModel(
                model_type="resource_usage_trend",
                accuracy=0.65,
                predictions=predictions,
                confidence_intervals=confidence_intervals,
                last_trained=datetime.now(),
                data_quality="good" if len(data) > 100 else "limited"
            )
    
    async def generate_comprehensive_report(self) -> Dict[str, Any]:
        """Generate comprehensive analytics report"""
        # Generate insights
        insights = await self.generate_performance_insights()
        
        # Generate predictive models
        models = await self.generate_predictive_models()
        
        # Calculate summary statistics
        with sqlite3.connect(self.db_path) as conn:
            # Workflow statistics
            cursor = conn.execute("""
                SELECT 
                    COUNT(*) as total_workflows,
                    AVG(execution_time) as avg_execution_time,
                    SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as successful_workflows,
                    MAX(execution_time) as max_execution_time,
                    MIN(execution_time) as min_execution_time
                FROM workflow_metrics 
                WHERE timestamp > datetime('now', '-30 days')
            """)
            
            workflow_stats = cursor.fetchone()
            
            # System statistics
            cursor = conn.execute("""
                SELECT 
                    AVG(cpu_usage) as avg_cpu,
                    AVG(memory_usage) as avg_memory,
                    MAX(active_workflows) as peak_workflows,
                    AVG(active_workflows) as avg_workflows
                FROM system_metrics 
                WHERE timestamp > datetime('now', '-7 days')
            """)
            
            system_stats = cursor.fetchone()
        
        # Generate report
        report = {
            "timestamp": datetime.now().isoformat(),
            "analysis_period": "30 days",
            "summary": {
                "total_workflows": workflow_stats[0] if workflow_stats[0] else 0,
                "success_rate": (workflow_stats[2] / workflow_stats[0]) if workflow_stats[0] else 0,
                "avg_execution_time": workflow_stats[1] if workflow_stats[1] else 0,
                "performance_range": {
                    "min": workflow_stats[4] if workflow_stats[4] else 0,
                    "max": workflow_stats[3] if workflow_stats[3] else 0
                },
                "system_health": {
                    "avg_cpu_usage": system_stats[0] if system_stats[0] else 0,
                    "avg_memory_usage": system_stats[1] if system_stats[1] else 0,
                    "peak_concurrent_workflows": system_stats[2] if system_stats[2] else 0
                }
            },
            "insights": {
                "total_insights": len(insights),
                "critical_insights": len([i for i in insights if i.priority == "critical"]),
                "high_priority_insights": len([i for i in insights if i.priority == "high"]),
                "insights_by_category": {
                    category: len([i for i in insights if i.category == category])
                    for category in set(i.category for i in insights)
                },
                "top_insights": [
                    {
                        "title": insight.title,
                        "priority": insight.priority,
                        "category": insight.category,
                        "confidence": insight.confidence,
                        "recommendation": insight.recommendation
                    }
                    for insight in sorted(insights, key=lambda x: (
                        {"critical": 4, "high": 3, "medium": 2, "low": 1}[x.priority],
                        x.confidence
                    ), reverse=True)[:5]
                ]
            },
            "predictions": {
                "models_available": len(models),
                "model_accuracy": {
                    name: model.accuracy for name, model in models.items()
                },
                "key_predictions": {
                    name: model.predictions for name, model in models.items()
                }
            },
            "recommendations": {
                "immediate_actions": [
                    insight.recommendation for insight in insights 
                    if insight.priority in ["critical", "high"]
                ][:5],
                "optimization_opportunities": [
                    insight.recommendation for insight in insights 
                    if insight.category == "performance"
                ][:3]
            }
        }
        
        # Save report
        report_file = self.data_path / f"analytics_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        return report


async def demo_advanced_analytics():
    """Demo advanced analytics system"""
    print("📊 AMNU Advanced Analytics & Intelligence Demo")
    print("=" * 60)
    
    # Initialize analytics system
    analytics = AmmuAdvancedAnalytics()
    
    # Simulate some historical data
    print("🔄 Simulating historical workflow data...")
    
    # Generate sample workflow execution data
    import random
    for i in range(50):
        result = AmmuExecutionResult(
            workflow_id=f"demo_workflow_{i % 5}",
            success=random.random() > 0.1,  # 90% success rate
            execution_time=random.uniform(0.5, 10.0),
            components_used=random.sample(["workflow_engine", "n8n", "langgraph", "self_healing"], k=random.randint(1, 3)),
            results_summary={"demo": True},
            errors=["Demo error"] if random.random() < 0.1 else None
        )
        await analytics.record_workflow_execution(result)
    
    # Generate sample system metrics
    for i in range(100):
        metrics = {
            "cpu_usage": random.uniform(30, 90),
            "memory_usage": random.uniform(40, 85),
            "disk_usage": random.uniform(20, 70),
            "network_io": random.uniform(10, 50),
            "active_workflows": random.randint(0, 8),
            "queue_size": random.randint(0, 5)
        }
        await analytics.record_system_metrics(metrics)
    
    print("✅ Historical data simulation complete")
    
    # Generate insights
    print("\n🔍 Generating performance insights...")
    insights = await analytics.generate_performance_insights()
    
    print(f"📋 Found {len(insights)} insights:")
    for insight in insights:
        priority_icon = "🔴" if insight.priority == "critical" else "🟡" if insight.priority == "high" else "🟢"
        print(f"   {priority_icon} [{insight.category.upper()}] {insight.title}")
        print(f"      • {insight.description}")
        print(f"      • Recommendation: {insight.recommendation}")
        print(f"      • Confidence: {insight.confidence:.0%}")
    
    # Generate predictive models
    print(f"\n🔮 Generating predictive models...")
    models = await analytics.generate_predictive_models()
    
    print(f"🤖 Built {len(models)} predictive models:")
    for name, model in models.items():
        print(f"   📈 {name.replace('_', ' ').title()}")
        print(f"      • Accuracy: {model.accuracy:.1%}")
        print(f"      • Data Quality: {model.data_quality}")
        print(f"      • Predictions: {model.predictions}")
    
    # Generate comprehensive report
    print(f"\n📊 Generating comprehensive analytics report...")
    report = await analytics.generate_comprehensive_report()
    
    print(f"\n🎯 Analytics Summary:")
    print(f"   • Total Workflows Analyzed: {report['summary']['total_workflows']}")
    print(f"   • Success Rate: {report['summary']['success_rate']:.1%}")
    print(f"   • Avg Execution Time: {report['summary']['avg_execution_time']:.2f}s")
    print(f"   • Critical Insights: {report['insights']['critical_insights']}")
    print(f"   • High Priority Insights: {report['insights']['high_priority_insights']}")
    
    print(f"\n🏆 Top Insights:")
    for insight in report['insights']['top_insights'][:3]:
        priority_icon = "🔴" if insight['priority'] == "critical" else "🟡" if insight['priority'] == "high" else "🟢"
        print(f"   {priority_icon} {insight['title']}")
        print(f"      → {insight['recommendation']}")
    
    print(f"\n🔮 Key Predictions:")
    for model_name, predictions in report['predictions']['key_predictions'].items():
        print(f"   📈 {model_name.replace('_', ' ').title()}:")
        for pred_name, value in predictions.items():
            if isinstance(value, (int, float)):
                unit = "s" if "time" in pred_name else "%" if "rate" in pred_name or "usage" in pred_name else ""
                print(f"      • {pred_name.replace('_', ' ').title()}: {value:.2f}{unit}")
    
    print(f"\n💾 Analytics data saved to: {analytics.data_path}")
    print(f"✨ AMNU Advanced Analytics Demo Complete!")


if __name__ == "__main__":
    asyncio.run(demo_advanced_analytics())