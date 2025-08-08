#!/usr/bin/env python3
"""
Automated Alert System for Production Issues
Monitors system health and sends alerts when issues are detected
"""

import asyncio
import json
import logging
import smtplib
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class AlertSystem:
    """Production alert system for monitoring and notifications"""
    
    def __init__(self):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.alert_history = []
        self.alert_thresholds = {
            "health_score_critical": 50,
            "health_score_warning": 75,
            "circuit_open_duration": 300,  # 5 minutes
            "confidence_low": 0.3,
            "no_events_duration": 1800,  # 30 minutes
        }
    
    def get_current_system_state(self) -> Dict[str, Any]:
        """Get current system state for monitoring"""
        state = {
            "timestamp": datetime.utcnow().isoformat(),
            "health_score": 0,
            "circuit_state": "unknown",
            "confidence_score": 0,
            "recent_events_count": 0,
            "agents_paused": True
        }
        
        # Get health data
        health_file = self.base_path / "health_reports/latest_health_report.json"
        if health_file.exists():
            try:
                with open(health_file) as f:
                    health = json.load(f)
                    state["health_score"] = health.get("health_score", 0)
            except Exception as e:
                logger.warning(f"Could not read health report: {e}")
        
        # Get monitor state
        monitor_file = self.base_path / "data/enhanced_monitor/current_state.json"
        if monitor_file.exists():
            try:
                with open(monitor_file) as f:
                    monitor = json.load(f)
                    state["circuit_state"] = monitor.get("circuit_state", "unknown")
                    state["confidence_score"] = monitor.get("confidence_score", 0)
                    state["agents_paused"] = monitor.get("agents_paused", True)
            except Exception as e:
                logger.warning(f"Could not read monitor state: {e}")
        
        # Count recent events
        events_file = self.base_path / "data/enhanced_monitor/events.jsonl"
        if events_file.exists():
            try:
                with open(events_file) as f:
                    lines = f.readlines()
                    recent_cutoff = datetime.utcnow() - timedelta(hours=1)
                    
                    recent_count = 0
                    for line in reversed(lines[-50:]):  # Check last 50 events
                        if line.strip():
                            event = json.loads(line.strip())
                            event_time = datetime.fromisoformat(event.get("timestamp", "1970-01-01"))
                            if event_time > recent_cutoff:
                                recent_count += 1
                    
                    state["recent_events_count"] = recent_count
            except Exception as e:
                logger.warning(f"Could not count recent events: {e}")
        
        return state
    
    def analyze_alerts(self, system_state: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Analyze system state and generate alerts"""
        alerts = []
        
        # Health Score Alerts
        health_score = system_state.get("health_score", 0)
        if health_score < self.alert_thresholds["health_score_critical"]:
            alerts.append({
                "level": "CRITICAL",
                "type": "HEALTH_CRITICAL",
                "message": f"System health critically low: {health_score:.1f}%",
                "details": {"health_score": health_score, "threshold": self.alert_thresholds["health_score_critical"]}
            })
        elif health_score < self.alert_thresholds["health_score_warning"]:
            alerts.append({
                "level": "WARNING",
                "type": "HEALTH_LOW", 
                "message": f"System health below normal: {health_score:.1f}%",
                "details": {"health_score": health_score, "threshold": self.alert_thresholds["health_score_warning"]}
            })
        
        # Circuit Breaker Alerts
        circuit_state = system_state.get("circuit_state", "unknown")
        if circuit_state == "open":
            alerts.append({
                "level": "CRITICAL",
                "type": "CIRCUIT_OPEN",
                "message": "Circuit breaker is OPEN - system protection activated",
                "details": {"circuit_state": circuit_state}
            })
        
        # Confidence Score Alerts
        confidence = system_state.get("confidence_score", 0)
        if confidence < self.alert_thresholds["confidence_low"]:
            alerts.append({
                "level": "WARNING",
                "type": "CONFIDENCE_LOW",
                "message": f"System confidence low: {confidence:.3f}",
                "details": {"confidence_score": confidence, "threshold": self.alert_thresholds["confidence_low"]}
            })
        
        # Activity Alerts
        recent_events = system_state.get("recent_events_count", 0)
        if recent_events == 0:
            alerts.append({
                "level": "WARNING",
                "type": "NO_ACTIVITY",
                "message": "No system activity detected in the last hour",
                "details": {"recent_events_count": recent_events}
            })
        
        # Agent Status Alerts
        agents_paused = system_state.get("agents_paused", True)
        if agents_paused:
            alerts.append({
                "level": "INFO",
                "type": "AGENTS_PAUSED",
                "message": "Agents are currently paused",
                "details": {"agents_paused": agents_paused}
            })
        
        return alerts
    
    def should_send_alert(self, alert: Dict[str, Any]) -> bool:
        """Determine if alert should be sent (avoid spam)"""
        alert_key = f"{alert['type']}_{alert['level']}"
        current_time = datetime.utcnow()
        
        # Check if we've sent this alert recently
        for historical_alert in reversed(self.alert_history[-10:]):  # Check last 10 alerts
            if (historical_alert.get("key") == alert_key and 
                current_time - datetime.fromisoformat(historical_alert.get("timestamp", "1970-01-01")) < timedelta(hours=1)):
                return False  # Don't spam same alert within 1 hour
        
        return True
    
    def log_alert(self, alert: Dict[str, Any], system_state: Dict[str, Any]):
        """Log alert to file and history"""
        alert_record = {
            "timestamp": datetime.utcnow().isoformat(),
            "key": f"{alert['type']}_{alert['level']}",
            "alert": alert,
            "system_state": system_state
        }
        
        self.alert_history.append(alert_record)
        
        # Save to file
        alerts_file = self.base_path / "logs/production/alerts.jsonl"
        alerts_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(alerts_file, 'a') as f:
            f.write(json.dumps(alert_record) + '\n')
        
        # Log to console
        level_icon = {"CRITICAL": "🚨", "WARNING": "⚠️", "INFO": "ℹ️"}.get(alert["level"], "📢")
        logger.info(f"{level_icon} {alert['level']}: {alert['message']}")
    
    def send_notification(self, alert: Dict[str, Any]):
        """Send notification (console for now, email in production)"""
        level_icon = {"CRITICAL": "🚨", "WARNING": "⚠️", "INFO": "ℹ️"}.get(alert["level"], "📢")
        
        notification = f"""
{level_icon} PRODUCTION ALERT {level_icon}
Level: {alert['level']}
Type: {alert['type']}
Message: {alert['message']}
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Details: {json.dumps(alert.get('details', {}), indent=2)}

-- AiCan 2.0 Alert System
        """
        
        print(notification)
        
        # In production, you would send email/SMS/Slack here
        # For now, just create a notification file
        notifications_dir = self.base_path / "notifications"
        notifications_dir.mkdir(exist_ok=True)
        
        notification_file = notifications_dir / f"alert_{int(time.time())}.txt"
        with open(notification_file, 'w') as f:
            f.write(notification)
    
    async def monitor_system(self, duration_minutes: int = 60):
        """Monitor system for specified duration"""
        logger.info(f"🚀 Starting alert system monitoring for {duration_minutes} minutes")
        
        start_time = datetime.utcnow()
        end_time = start_time + timedelta(minutes=duration_minutes)
        
        alert_count = 0
        check_interval = 30  # seconds
        
        while datetime.utcnow() < end_time:
            try:
                # Get current system state
                system_state = self.get_current_system_state()
                
                # Analyze for alerts
                alerts = self.analyze_alerts(system_state)
                
                # Process each alert
                for alert in alerts:
                    if self.should_send_alert(alert):
                        self.log_alert(alert, system_state)
                        
                        # Send notification for critical and warning alerts
                        if alert["level"] in ["CRITICAL", "WARNING"]:
                            self.send_notification(alert)
                            alert_count += 1
                
                # Status update
                elapsed = (datetime.utcnow() - start_time).total_seconds() / 60
                logger.info(f"📊 Monitoring active - {elapsed:.1f}min elapsed, {alert_count} alerts sent")
                
                await asyncio.sleep(check_interval)
                
            except KeyboardInterrupt:
                logger.info("🛑 Monitoring stopped by user")
                break
            except Exception as e:
                logger.error(f"❌ Monitoring error: {e}")
                await asyncio.sleep(check_interval)
        
        logger.info(f"✅ Alert monitoring completed - {alert_count} total alerts sent")
        return alert_count
    
    def generate_alert_report(self) -> Dict[str, Any]:
        """Generate comprehensive alert report"""
        alerts_file = self.base_path / "logs/production/alerts.jsonl"
        
        if not alerts_file.exists():
            return {"total_alerts": 0, "alerts_by_type": {}, "recent_alerts": []}
        
        alerts_by_type = {}
        recent_alerts = []
        total_alerts = 0
        
        try:
            with open(alerts_file) as f:
                lines = f.readlines()
                
                recent_cutoff = datetime.utcnow() - timedelta(days=1)
                
                for line in lines:
                    if line.strip():
                        alert_record = json.loads(line.strip())
                        alert = alert_record.get("alert", {})
                        alert_type = alert.get("type", "UNKNOWN")
                        
                        # Count by type
                        alerts_by_type[alert_type] = alerts_by_type.get(alert_type, 0) + 1
                        total_alerts += 1
                        
                        # Collect recent alerts
                        alert_time = datetime.fromisoformat(alert_record.get("timestamp", "1970-01-01"))
                        if alert_time > recent_cutoff:
                            recent_alerts.append(alert_record)
        
        except Exception as e:
            logger.error(f"Error generating alert report: {e}")
        
        report = {
            "timestamp": datetime.utcnow().isoformat(),
            "total_alerts": total_alerts,
            "alerts_by_type": alerts_by_type,
            "recent_alerts": recent_alerts[-10:],  # Last 10 recent alerts
            "system_status": self.get_current_system_state()
        }
        
        # Save report
        report_path = self.base_path / "reports/alert_system_report.json"
        report_path.parent.mkdir(exist_ok=True)
        
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        logger.info(f"📄 Alert report saved to: {report_path}")
        return report


async def main():
    """Main alert system execution"""
    alert_system = AlertSystem()
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "--report":
            # Generate report only
            report = alert_system.generate_alert_report()
            print(f"📊 Alert Report Generated")
            print(f"Total Alerts: {report['total_alerts']}")
            print(f"Recent Alerts: {len(report['recent_alerts'])}")
        elif sys.argv[1] == "--check":
            # Single check
            system_state = alert_system.get_current_system_state()
            alerts = alert_system.analyze_alerts(system_state)
            
            print(f"🔍 System Check Results:")
            print(f"Health Score: {system_state['health_score']:.1f}%")
            print(f"Circuit State: {system_state['circuit_state']}")
            print(f"Active Alerts: {len(alerts)}")
            
            for alert in alerts:
                level_icon = {"CRITICAL": "🚨", "WARNING": "⚠️", "INFO": "ℹ️"}.get(alert["level"], "📢")
                print(f"  {level_icon} {alert['level']}: {alert['message']}")
        else:
            # Monitor for specified minutes
            try:
                duration = int(sys.argv[1])
                await alert_system.monitor_system(duration)
            except ValueError:
                print("Usage: python3 automated_alert_system.py [minutes|--report|--check]")
    else:
        # Default: monitor for 60 minutes
        await alert_system.monitor_system(60)


if __name__ == "__main__":
    import sys
    asyncio.run(main())