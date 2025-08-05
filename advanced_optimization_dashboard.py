#!/usr/bin/env python3
"""
Advanced Optimization Dashboard

Real-time monitoring dashboard for all specialized optimization agents:
- System-wide performance metrics and health monitoring
- Agent-specific status and performance tracking
- Resource utilization visualization
- Optimization efficiency analytics
- Alert and notification system
"""

import asyncio
import json
import time
import psutil
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AdvancedOptimizationDashboard:
    """Real-time dashboard for monitoring optimization agents"""
    
    def __init__(self):
        self.data_dir = Path("/Users/nguythe/AiCan_2.0/data/optimization_dashboard")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # Data sources
        self.optimization_deployment_dir = Path("/Users/nguythe/AiCan_2.0/data/optimization_deployment")
        self.aiml_data_dir = Path("/Users/nguythe/AiCan_2.0/data/aiml_optimization")
        self.distributed_data_dir = Path("/Users/nguythe/AiCan_2.0/data/distributed_computing")
        self.edge_data_dir = Path("/Users/nguythe/AiCan_2.0/data/edge_computing")
        self.quantum_data_dir = Path("/Users/nguythe/AiCan_2.0/data/quantum_optimization")
        self.self_healing_data_dir = Path("/Users/nguythe/AiCan_2.0/data/self_healing")
        self.predictive_maintenance_dir = Path("/Users/nguythe/AiCan_2.0/data/predictive_maintenance")
        
        # Dashboard state
        self.is_running = False
        self.dashboard_data = {}
        self.performance_history = []
        
        # Agent configurations
        self.monitored_agents = {
            "aiml_optimizer": {
                "name": "AI/ML Workflow Optimizer",
                "data_dir": self.aiml_data_dir,
                "priority": "critical",
                "expected_files": ["optimization_metrics.json", "status.json"]
            },
            "distributed_computing": {
                "name": "Distributed Computing Agent",
                "data_dir": self.distributed_data_dir,
                "priority": "high",
                "expected_files": ["cluster_metrics.json", "status.json"]
            },
            "edge_computing": {
                "name": "Edge Computing Agent",
                "data_dir": self.edge_data_dir,
                "priority": "high",
                "expected_files": ["edge_metrics.json", "status.json"]
            },
            "quantum_optimization": {
                "name": "Quantum Optimization Agent",
                "data_dir": self.quantum_data_dir,
                "priority": "medium",
                "expected_files": ["optimization_results.json", "status.json"]
            },
            "self_healing": {
                "name": "Self-Healing Systems Agent",
                "data_dir": self.self_healing_data_dir,
                "priority": "critical",
                "expected_files": ["service_health.json", "status.json"]
            },
            "predictive_maintenance": {
                "name": "Predictive Maintenance Agent",
                "data_dir": self.predictive_maintenance_dir,
                "priority": "high",
                "expected_files": ["sensor_metrics.json", "status.json"]
            }
        }
        
        # Files
        self.dashboard_summary_file = self.data_dir / "dashboard_summary.json"
        self.alert_log_file = self.data_dir / "alerts.json"
        self.performance_report_file = self.data_dir / "performance_report.json"
    
    async def start_monitoring(self):
        """Start the dashboard monitoring"""
        if self.is_running:
            logger.warning("Dashboard monitoring is already running")
            return
        
        self.is_running = True
        logger.info("🚀 Starting Advanced Optimization Dashboard")
        
        # Start monitoring loop
        await self._monitoring_loop()
    
    async def _monitoring_loop(self):
        """Main monitoring loop"""
        monitor_count = 0
        
        while self.is_running and monitor_count < 10:  # Run for 10 cycles (5 minutes)
            try:
                # Collect comprehensive system data
                dashboard_data = await self._collect_dashboard_data()
                
                # Generate performance report
                performance_report = await self._generate_performance_report(dashboard_data)
                
                # Check for alerts
                alerts = await self._check_system_alerts(dashboard_data)
                
                # Display dashboard
                await self._display_dashboard(dashboard_data, performance_report, alerts)
                
                # Save data
                await self._save_dashboard_data(dashboard_data, performance_report, alerts)
                
                monitor_count += 1
                await asyncio.sleep(30)  # Update every 30 seconds
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(10)
        
        logger.info("🏁 Dashboard monitoring session completed")
    
    async def _collect_dashboard_data(self) -> Dict:
        """Collect comprehensive dashboard data"""
        current_time = datetime.utcnow()
        
        # System metrics
        memory = psutil.virtual_memory()
        cpu_percent = psutil.cpu_percent(interval=1)
        disk = psutil.disk_usage('/')
        
        system_metrics = {
            "timestamp": current_time.isoformat(),
            "memory_percent": memory.percent,
            "memory_available_gb": memory.available / (1024**3),
            "memory_used_gb": memory.used / (1024**3),
            "cpu_percent": cpu_percent,
            "disk_percent": disk.percent,
            "disk_free_gb": disk.free / (1024**3)
        }
        
        # Agent status
        agent_status = {}
        for agent_id, config in self.monitored_agents.items():
            agent_status[agent_id] = await self._get_agent_status(agent_id, config)
        
        # Deployment status
        deployment_status = await self._get_deployment_status()
        
        # Overall system health
        system_health = await self._calculate_system_health(system_metrics, agent_status)
        
        dashboard_data = {
            "timestamp": current_time.isoformat(),
            "system_metrics": system_metrics,
            "agent_status": agent_status,
            "deployment_status": deployment_status,
            "system_health": system_health,
            "optimization_summary": await self._generate_optimization_summary(agent_status)
        }
        
        # Store in history
        self.performance_history.append(dashboard_data)
        if len(self.performance_history) > 100:
            self.performance_history = self.performance_history[-100:]
        
        return dashboard_data
    
    async def _get_agent_status(self, agent_id: str, config: Dict) -> Dict:
        """Get status for a specific agent"""
        status = {
            "agent_id": agent_id,
            "name": config["name"],
            "priority": config["priority"],
            "status": "unknown",
            "health_score": 0,
            "data_available": False,
            "last_update": None,
            "metrics": {}
        }
        
        try:
            data_dir = config["data_dir"]
            
            # Check if data directory exists
            if not data_dir.exists():
                status["status"] = "not_deployed"
                return status
            
            # Check for status file
            status_file = data_dir / "status.json"
            if status_file.exists():
                try:
                    with open(status_file, 'r') as f:
                        agent_status_data = json.load(f)
                        status["status"] = agent_status_data.get("status", "unknown")
                        status["last_update"] = agent_status_data.get("timestamp")
                        status["data_available"] = True
                except Exception as e:
                    logger.warning(f"Error reading status for {agent_id}: {e}")
            
            # Collect agent-specific metrics
            status["metrics"] = await self._collect_agent_metrics(agent_id, data_dir)
            
            # Calculate health score
            status["health_score"] = await self._calculate_agent_health_score(agent_id, status)
            
        except Exception as e:
            logger.error(f"Error getting status for {agent_id}: {e}")
            status["status"] = "error"
            status["error"] = str(e)
        
        return status
    
    async def _collect_agent_metrics(self, agent_id: str, data_dir: Path) -> Dict:
        """Collect agent-specific metrics"""
        metrics = {}
        
        try:
            # Agent-specific metric collection
            if agent_id == "aiml_optimizer":
                metrics_file = data_dir / "optimization_metrics.json"
                if metrics_file.exists():
                    with open(metrics_file, 'r') as f:
                        data = json.load(f)
                        if isinstance(data, list) and data:
                            latest = data[-1]
                            metrics = {
                                "optimization_score": latest.get("optimization_score", 0),
                                "cpu_utilization": latest.get("cpu_utilization", 0),
                                "memory_usage": latest.get("memory_usage", 0)
                            }
            
            elif agent_id == "distributed_computing":
                metrics_file = data_dir / "cluster_metrics.json"
                if metrics_file.exists():
                    with open(metrics_file, 'r') as f:
                        data = json.load(f)
                        if isinstance(data, list) and data:
                            latest = data[-1]
                            metrics = {
                                "cluster_efficiency": latest.get("cluster_efficiency", 0),
                                "active_nodes": latest.get("active_nodes", 0),
                                "completed_tasks": latest.get("completed_tasks", 0)
                            }
            
            elif agent_id == "edge_computing":
                metrics_file = data_dir / "edge_metrics.json"
                if metrics_file.exists():
                    with open(metrics_file, 'r') as f:
                        data = json.load(f)
                        if isinstance(data, list) and data:
                            latest = data[-1]
                            metrics = {
                                "average_latency_ms": latest.get("average_latency_ms", 0),
                                "active_nodes": latest.get("active_nodes", 0),
                                "optimization_efficiency": latest.get("optimization_efficiency", 0)
                            }
            
            elif agent_id == "quantum_optimization":
                results_file = data_dir / "optimization_results.json"
                if results_file.exists():
                    with open(results_file, 'r') as f:
                        data = json.load(f)
                        if isinstance(data, list) and data:
                            latest = data[-1]
                            metrics = {
                                "optimization_efficiency": latest.get("optimization_efficiency", 0),
                                "total_optimizations": len(data)
                            }
            
            elif agent_id == "self_healing":
                health_file = data_dir / "service_health.json"
                if health_file.exists():
                    with open(health_file, 'r') as f:
                        data = json.load(f)
                        if isinstance(data, list) and data:
                            latest = data[-1]
                            services = latest.get("services", {})
                            healthy_count = sum(1 for s in services.values() 
                                              if s.get("health_status") == "excellent")
                            metrics = {
                                "system_health_score": (healthy_count / max(len(services), 1)) * 100,
                                "total_services": len(services),
                                "healthy_services": healthy_count
                            }
            
            elif agent_id == "predictive_maintenance":
                sensor_file = data_dir / "sensor_metrics.json"
                if sensor_file.exists():
                    with open(sensor_file, 'r') as f:
                        data = json.load(f)
                        if isinstance(data, dict):
                            total_score = sum(asset.get("maintenance_score", 0) 
                                            for asset in data.values())
                            metrics = {
                                "average_maintenance_score": total_score / max(len(data), 1),
                                "monitored_assets": len(data)
                            }
            
        except Exception as e:
            logger.warning(f"Error collecting metrics for {agent_id}: {e}")
        
        return metrics
    
    async def _calculate_agent_health_score(self, agent_id: str, status: Dict) -> float:
        """Calculate health score for an agent (0-100)"""
        try:
            if status["status"] == "active":
                base_score = 70
            elif status["status"] == "running":
                base_score = 60
            elif status["status"] == "degraded":
                base_score = 40
            elif status["status"] == "error":
                base_score = 20
            else:
                base_score = 0
            
            # Adjust based on metrics
            metrics = status.get("metrics", {})
            
            if agent_id == "aiml_optimizer":
                optimization_score = metrics.get("optimization_score", 0)
                base_score += min(30, optimization_score * 0.3)
            
            elif agent_id == "distributed_computing":
                cluster_efficiency = metrics.get("cluster_efficiency", 0)
                base_score += min(30, cluster_efficiency * 0.3)
            
            elif agent_id == "self_healing":
                system_health = metrics.get("system_health_score", 0)
                base_score += min(30, system_health * 0.3)
            
            # Data freshness bonus
            if status.get("last_update"):
                try:
                    last_update = datetime.fromisoformat(status["last_update"].replace('Z', '+00:00'))
                    minutes_ago = (datetime.utcnow() - last_update.replace(tzinfo=None)).total_seconds() / 60
                    if minutes_ago < 2:
                        base_score += 10  # Fresh data bonus
                    elif minutes_ago > 10:
                        base_score -= 20  # Stale data penalty
                except:
                    pass
            
            return min(100, max(0, base_score))
            
        except Exception as e:
            logger.error(f"Error calculating health score for {agent_id}: {e}")
            return 0
    
    async def _get_deployment_status(self) -> Dict:
        """Get deployment status from deployment logs"""
        deployment_status = {
            "total_agents": len(self.monitored_agents),
            "deployed_agents": 0,
            "running_agents": 0,
            "failed_agents": 0,
            "deployment_success_rate": 0
        }
        
        try:
            summary_file = self.optimization_deployment_dir / "deployment_summary.json"
            if summary_file.exists():
                with open(summary_file, 'r') as f:
                    data = json.load(f)
                    deployment_status.update({
                        "successful_deployments": data.get("successful_deployments", 0),
                        "failed_deployments": data.get("failed_deployments", 0),
                        "deployment_time_seconds": data.get("deployment_time_seconds", 0),
                        "success_rate": data.get("success_rate", 0)
                    })
        except Exception as e:
            logger.warning(f"Error reading deployment status: {e}")
        
        return deployment_status
    
    async def _calculate_system_health(self, system_metrics: Dict, agent_status: Dict) -> Dict:
        """Calculate overall system health"""
        try:
            # Resource health (0-100)
            memory_health = max(0, 100 - system_metrics["memory_percent"])
            cpu_health = max(0, 100 - system_metrics["cpu_percent"])
            disk_health = max(0, 100 - system_metrics["disk_percent"])
            
            resource_health = (memory_health + cpu_health + disk_health) / 3
            
            # Agent health (0-100)
            agent_health_scores = [agent["health_score"] for agent in agent_status.values()]
            avg_agent_health = sum(agent_health_scores) / max(len(agent_health_scores), 1)
            
            # Overall system health (weighted average)
            overall_health = (resource_health * 0.4 + avg_agent_health * 0.6)
            
            # Determine status
            if overall_health >= 80:
                status = "excellent"
            elif overall_health >= 60:
                status = "good"
            elif overall_health >= 40:
                status = "warning"
            elif overall_health >= 20:
                status = "critical"
            else:
                status = "emergency"
            
            return {
                "overall_health_score": round(overall_health, 1),
                "status": status,
                "resource_health": round(resource_health, 1),
                "agent_health": round(avg_agent_health, 1),
                "active_agents": len([a for a in agent_status.values() if a["status"] in ["active", "running"]]),
                "total_agents": len(agent_status)
            }
            
        except Exception as e:
            logger.error(f"Error calculating system health: {e}")
            return {
                "overall_health_score": 0,
                "status": "error",
                "error": str(e)
            }
    
    async def _generate_optimization_summary(self, agent_status: Dict) -> Dict:
        """Generate optimization performance summary"""
        summary = {
            "total_optimization_score": 0,
            "active_optimizations": 0,
            "performance_improvements": {},
            "efficiency_metrics": {}
        }
        
        try:
            optimization_scores = []
            
            for agent_id, status in agent_status.items():
                metrics = status.get("metrics", {})
                
                if agent_id == "aiml_optimizer":
                    score = metrics.get("optimization_score", 0)
                    optimization_scores.append(score)
                    summary["performance_improvements"]["aiml_workflow"] = f"{score:.1f}%"
                
                elif agent_id == "distributed_computing":
                    efficiency = metrics.get("cluster_efficiency", 0)
                    optimization_scores.append(efficiency)
                    summary["performance_improvements"]["distributed_processing"] = f"{efficiency:.1f}%"
                
                elif agent_id == "edge_computing":
                    efficiency = metrics.get("optimization_efficiency", 0)
                    optimization_scores.append(efficiency)
                    summary["performance_improvements"]["edge_optimization"] = f"{efficiency:.1f}%"
                
                elif agent_id == "quantum_optimization":
                    efficiency = metrics.get("optimization_efficiency", 0)
                    optimization_scores.append(efficiency)
                    summary["performance_improvements"]["quantum_algorithms"] = f"{efficiency:.1f}%"
                
                if status["status"] in ["active", "running"]:
                    summary["active_optimizations"] += 1
            
            if optimization_scores:
                summary["total_optimization_score"] = sum(optimization_scores) / len(optimization_scores)
            
        except Exception as e:
            logger.error(f"Error generating optimization summary: {e}")
        
        return summary
    
    async def _check_system_alerts(self, dashboard_data: Dict) -> List[Dict]:
        """Check for system alerts and issues"""
        alerts = []
        current_time = datetime.utcnow()
        
        try:
            system_metrics = dashboard_data["system_metrics"]
            agent_status = dashboard_data["agent_status"]
            system_health = dashboard_data["system_health"]
            
            # Memory alerts
            if system_metrics["memory_percent"] > 90:
                alerts.append({
                    "type": "critical",
                    "category": "resource",
                    "message": f"Critical memory usage: {system_metrics['memory_percent']:.1f}%",
                    "timestamp": current_time.isoformat()
                })
            elif system_metrics["memory_percent"] > 80:
                alerts.append({
                    "type": "warning",
                    "category": "resource", 
                    "message": f"High memory usage: {system_metrics['memory_percent']:.1f}%",
                    "timestamp": current_time.isoformat()
                })
            
            # CPU alerts
            if system_metrics["cpu_percent"] > 95:
                alerts.append({
                    "type": "critical",
                    "category": "resource",
                    "message": f"Critical CPU usage: {system_metrics['cpu_percent']:.1f}%",
                    "timestamp": current_time.isoformat()
                })
            
            # Agent alerts
            for agent_id, status in agent_status.items():
                if status["health_score"] < 30:
                    alerts.append({
                        "type": "critical",
                        "category": "agent",
                        "message": f"Agent {status['name']} critically unhealthy (score: {status['health_score']:.1f})",
                        "timestamp": current_time.isoformat()
                    })
                elif status["status"] == "error":
                    alerts.append({
                        "type": "error",
                        "category": "agent",
                        "message": f"Agent {status['name']} in error state",
                        "timestamp": current_time.isoformat()
                    })
            
            # System health alerts
            if system_health["overall_health_score"] < 40:
                alerts.append({
                    "type": "critical",
                    "category": "system",
                    "message": f"System health critical: {system_health['overall_health_score']:.1f}%",
                    "timestamp": current_time.isoformat()
                })
            
        except Exception as e:
            logger.error(f"Error checking alerts: {e}")
            alerts.append({
                "type": "error",
                "category": "system",
                "message": f"Error checking system alerts: {e}",
                "timestamp": current_time.isoformat()
            })
        
        return alerts
    
    async def _generate_performance_report(self, dashboard_data: Dict) -> Dict:
        """Generate comprehensive performance report"""
        report = {
            "report_timestamp": dashboard_data["timestamp"],
            "system_overview": {},
            "agent_performance": {},
            "optimization_efficiency": {},
            "recommendations": []
        }
        
        try:
            system_health = dashboard_data["system_health"]
            system_metrics = dashboard_data["system_metrics"]
            agent_status = dashboard_data["agent_status"]
            optimization_summary = dashboard_data["optimization_summary"]
            
            # System overview
            report["system_overview"] = {
                "overall_health": f"{system_health['overall_health_score']:.1f}%",
                "status": system_health["status"],
                "active_agents": f"{system_health['active_agents']}/{system_health['total_agents']}",
                "memory_usage": f"{system_metrics['memory_percent']:.1f}%",
                "cpu_usage": f"{system_metrics['cpu_percent']:.1f}%",
                "available_memory": f"{system_metrics['memory_available_gb']:.1f}GB"
            }
            
            # Agent performance
            for agent_id, status in agent_status.items():
                report["agent_performance"][agent_id] = {
                    "name": status["name"],
                    "health_score": f"{status['health_score']:.1f}%",
                    "status": status["status"],
                    "priority": status["priority"],
                    "metrics": status.get("metrics", {})
                }
            
            # Optimization efficiency
            report["optimization_efficiency"] = {
                "total_score": f"{optimization_summary['total_optimization_score']:.1f}%",
                "active_optimizations": optimization_summary["active_optimizations"],
                "performance_improvements": optimization_summary["performance_improvements"]
            }
            
            # Recommendations
            if system_metrics["memory_percent"] > 85:
                report["recommendations"].append("Consider increasing system memory or optimizing memory usage")
            
            if system_metrics["cpu_percent"] > 90:
                report["recommendations"].append("CPU usage is high - consider load balancing or scaling")
            
            unhealthy_agents = [agent_id for agent_id, status in agent_status.items() 
                              if status["health_score"] < 50]
            if unhealthy_agents:
                report["recommendations"].append(f"Review and restart unhealthy agents: {', '.join(unhealthy_agents)}")
            
            if optimization_summary["total_optimization_score"] < 60:
                report["recommendations"].append("Optimization performance is below target - review agent configurations")
            
        except Exception as e:
            logger.error(f"Error generating performance report: {e}")
            report["error"] = str(e)
        
        return report
    
    async def _display_dashboard(self, dashboard_data: Dict, performance_report: Dict, alerts: List[Dict]):
        """Display dashboard information"""
        try:
            print("\n" + "="*80)
            print("🚀 ADVANCED OPTIMIZATION DASHBOARD")
            print("="*80)
            
            # System Overview
            system_overview = performance_report.get("system_overview", {})
            print(f"📊 SYSTEM OVERVIEW")
            print(f"   Overall Health: {system_overview.get('overall_health', 'N/A')} ({system_overview.get('status', 'unknown')})")
            print(f"   Active Agents: {system_overview.get('active_agents', 'N/A')}")
            print(f"   Memory Usage: {system_overview.get('memory_usage', 'N/A')}")
            print(f"   CPU Usage: {system_overview.get('cpu_usage', 'N/A')}")
            print(f"   Available Memory: {system_overview.get('available_memory', 'N/A')}")
            
            # Agent Status
            print(f"\n🤖 OPTIMIZATION AGENTS")
            agent_performance = performance_report.get("agent_performance", {})
            for agent_id, perf in agent_performance.items():
                status_icon = "✅" if perf["status"] in ["active", "running"] else "❌"
                print(f"   {status_icon} {perf['name']}: {perf['health_score']} ({perf['status']})")
            
            # Optimization Performance
            optimization_efficiency = performance_report.get("optimization_efficiency", {})
            print(f"\n⚡ OPTIMIZATION PERFORMANCE")
            print(f"   Total Score: {optimization_efficiency.get('total_score', 'N/A')}")
            print(f"   Active Optimizations: {optimization_efficiency.get('active_optimizations', 0)}")
            
            performance_improvements = optimization_efficiency.get("performance_improvements", {})
            for category, improvement in performance_improvements.items():
                print(f"   {category.replace('_', ' ').title()}: {improvement}")
            
            # Alerts
            if alerts:
                print(f"\n🚨 ALERTS ({len(alerts)})")
                for alert in alerts[-5:]:  # Show last 5 alerts
                    alert_type = alert["type"].upper()
                    category = alert["category"].upper()
                    message = alert["message"]
                    print(f"   [{alert_type}] {category}: {message}")
            else:
                print(f"\n✅ NO ACTIVE ALERTS")
            
            # Recommendations
            recommendations = performance_report.get("recommendations", [])
            if recommendations:
                print(f"\n💡 RECOMMENDATIONS")
                for i, rec in enumerate(recommendations[:3], 1):  # Show top 3
                    print(f"   {i}. {rec}")
            
            print("="*80)
            
        except Exception as e:
            logger.error(f"Error displaying dashboard: {e}")
    
    async def _save_dashboard_data(self, dashboard_data: Dict, performance_report: Dict, alerts: List[Dict]):
        """Save dashboard data to files"""
        try:
            # Save dashboard summary
            summary_data = {
                "dashboard_data": dashboard_data,
                "performance_report": performance_report,
                "alerts": alerts,
                "generated_at": datetime.utcnow().isoformat()
            }
            
            with open(self.dashboard_summary_file, 'w') as f:
                json.dump(summary_data, f, indent=2)
            
            # Save performance report
            with open(self.performance_report_file, 'w') as f:
                json.dump(performance_report, f, indent=2)
            
            # Append alerts to log
            if alerts:
                alert_entries = []
                if self.alert_log_file.exists():
                    try:
                        with open(self.alert_log_file, 'r') as f:
                            alert_entries = json.load(f)
                    except:
                        alert_entries = []
                
                alert_entries.extend(alerts)
                # Keep last 100 alerts
                alert_entries = alert_entries[-100:]
                
                with open(self.alert_log_file, 'w') as f:
                    json.dump(alert_entries, f, indent=2)
            
        except Exception as e:
            logger.error(f"Error saving dashboard data: {e}")
    
    def stop_monitoring(self):
        """Stop dashboard monitoring"""
        self.is_running = False
        logger.info("🛑 Dashboard monitoring stopped")

async def main():
    """Main dashboard function"""
    dashboard = AdvancedOptimizationDashboard()
    
    try:
        logger.info("🚀 Starting Advanced Optimization Dashboard")
        await dashboard.start_monitoring()
        
    except KeyboardInterrupt:
        logger.info("🛑 Dashboard interrupted by user")
    except Exception as e:
        logger.error(f"💥 Dashboard error: {e}")
    finally:
        dashboard.stop_monitoring()
        logger.info("🏁 Dashboard session complete")

if __name__ == "__main__":
    asyncio.run(main())