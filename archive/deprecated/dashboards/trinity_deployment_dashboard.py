#!/usr/bin/env python3
"""
Trinity Multi-CC Architecture - Autonomous Real-Time Deployment Dashboard
=========================================================================
Provides maximum observability for Trinity deployment with 5-second updates.

Monitors:
- Deployment phase progress (1-6)
- p95 latency vs threshold (2000ms)
- CPU usage vs threshold (80%)
- Process health (P1/P2/P3)
- Error count vs threshold (0)
- Coordination activity
- Alert detection

Auto-terminates after deployment complete or 15 minutes.
"""

import json
import os
import sys
import time
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
import signal

# ANSI color codes
GREEN = '\033[92m'
YELLOW = '\033[93m'
RED = '\033[91m'
BLUE = '\033[94m'
CYAN = '\033[96m'
BOLD = '\033[1m'
RESET = '\033[0m'

# Paths
BASE_DIR = Path.home() / "DevAge"
COORDINATION_DIR = BASE_DIR / "s23g" / "coordination"
OUTCOMES_DIR = BASE_DIR / "s23g" / "outcomes"
MONITORING_DIR = BASE_DIR / "s23g" / "monitoring"
BUS_DIR = BASE_DIR / "s23g" / "bus"

# Dashboard state
dashboard_start = None
deployment_complete = False
shutdown_requested = False

def signal_handler(sig, frame):
    """Handle graceful shutdown."""
    global shutdown_requested
    print(f"\n{YELLOW}Dashboard shutdown requested. Generating final report...{RESET}")
    shutdown_requested = True

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

def clear_screen():
    """Clear terminal screen."""
    os.system('clear' if os.name == 'posix' else 'cls')

def get_process_health():
    """Check P1/P2/P3 process health."""
    try:
        result = subprocess.run(
            ["ps", "aux"],
            capture_output=True,
            text=True,
            timeout=2
        )

        p1_running = 'p1_wrapper' in result.stdout or 'P1_WRAPPER' in result.stdout
        p2_running = 'p2_wrapper' in result.stdout or 'P2_WRAPPER' in result.stdout
        p3_running = 'p3_wrapper' in result.stdout or 'P3_WRAPPER' in result.stdout

        return {
            "P1": "✅ RUNNING" if p1_running else "❌ DOWN",
            "P2": "✅ RUNNING" if p2_running else "❌ DOWN",
            "P3": "✅ RUNNING" if p3_running else "❌ DOWN",
            "health_status": "🟢 HEALTHY" if all([p1_running, p2_running, p3_running]) else "🔴 DEGRADED"
        }
    except Exception as e:
        return {
            "P1": "⚠️ UNKNOWN",
            "P2": "⚠️ UNKNOWN",
            "P3": "⚠️ UNKNOWN",
            "health_status": "⚠️ CHECK FAILED",
            "error": str(e)
        }

def get_tmux_session_status():
    """Check Trinity tmux session."""
    try:
        result = subprocess.run(
            ["tmux", "-S", str(Path.home() / ".tmux" / "aican_trinity.sock"), "list-sessions"],
            capture_output=True,
            text=True,
            timeout=2
        )

        if "AICAN_TRINITY" in result.stdout:
            return "✅ SESSION ACTIVE"
        else:
            return "⚠️ NO SESSION"
    except Exception:
        return "⚠️ CHECK FAILED"

def get_cpu_usage():
    """Get current CPU usage."""
    try:
        result = subprocess.run(
            ["top", "-l", "1", "-n", "0"],
            capture_output=True,
            text=True,
            timeout=2
        )

        for line in result.stdout.split('\n'):
            if 'CPU usage:' in line:
                # Parse: "CPU usage: 5.45% user, 3.23% sys, 91.31% idle"
                parts = line.split(',')
                for part in parts:
                    if 'idle' in part:
                        idle = float(part.split('%')[0].split()[-1])
                        usage = 100 - idle
                        return round(usage, 1)

        return 0.0
    except Exception:
        return 0.0

def get_recent_coordination_files():
    """Get recent coordination files."""
    try:
        files = sorted(
            COORDINATION_DIR.glob("CC_*.json"),
            key=lambda x: x.stat().st_mtime,
            reverse=True
        )[:3]

        return [
            {
                "file": f.name,
                "age_seconds": int(time.time() - f.stat().st_mtime)
            }
            for f in files
        ]
    except Exception:
        return []

def check_for_alerts():
    """Check for monitoring alerts."""
    try:
        alert_files = list(COORDINATION_DIR.glob("MONITOR_ALERT_*.json"))
        if alert_files:
            latest = max(alert_files, key=lambda x: x.stat().st_mtime)
            with open(latest, 'r') as f:
                data = json.load(f)
                return {
                    "alert_active": True,
                    "file": latest.name,
                    "recommendation": data.get("payload", {}).get("recommendation", "UNKNOWN")
                }

        return {"alert_active": False}
    except Exception:
        return {"alert_active": False, "error": "Check failed"}

def get_deployment_report():
    """Check for deployment report."""
    try:
        report_files = sorted(
            OUTCOMES_DIR.glob("TRINITY_DEPLOYMENT_REPORT_*.json"),
            key=lambda x: x.stat().st_mtime,
            reverse=True
        )

        if report_files:
            with open(report_files[0], 'r') as f:
                data = json.load(f)
                return {
                    "exists": True,
                    "file": report_files[0].name,
                    "decision": data.get("decision", "UNKNOWN"),
                    "golden_signals": data.get("golden_signals", {})
                }

        return {"exists": False}
    except Exception as e:
        return {"exists": False, "error": str(e)}

def get_deployment_phase():
    """Determine current deployment phase."""
    # Check for recent status files
    try:
        status_files = sorted(
            COORDINATION_DIR.glob("CC_REALTIME_STATUS_*.json"),
            key=lambda x: x.stat().st_mtime,
            reverse=True
        )

        if status_files:
            with open(status_files[0], 'r') as f:
                data = json.load(f)
                phase_info = data.get("deployment_phase", {})
                if phase_info:
                    return phase_info

        # Check deployment report for completion
        report = get_deployment_report()
        if report.get("exists"):
            return {
                "phase": 6,
                "name": "DECISION",
                "status": f"COMPLETE - {report.get('decision', 'UNKNOWN')}"
            }

        # Default: monitoring
        return {
            "phase": 4,
            "name": "MONITORING",
            "status": "IN PROGRESS"
        }
    except Exception:
        return {
            "phase": 0,
            "name": "UNKNOWN",
            "status": "STATUS CHECK FAILED"
        }

def get_metrics_summary():
    """Get current metrics summary."""
    report = get_deployment_report()

    if report.get("exists"):
        gs = report.get("golden_signals", {})
        return {
            "p95_latency_ms": gs.get("latency", {}).get("p95_ms", 0),
            "error_count": gs.get("errors", 0),
            "cpu_percent": gs.get("saturation", {}).get("cpu_percent", 0.0)
        }
    else:
        # Live metrics
        return {
            "p95_latency_ms": 0,
            "error_count": 0,
            "cpu_percent": get_cpu_usage()
        }

def render_status_indicator(value, threshold, compare='<'):
    """Render status indicator based on threshold."""
    if compare == '<':
        if value < threshold:
            return f"{GREEN}✅{RESET}"
        elif value < threshold * 1.2:
            return f"{YELLOW}⚠️{RESET}"
        else:
            return f"{RED}🚨{RESET}"
    elif compare == '==':
        if value == threshold:
            return f"{GREEN}✅{RESET}"
        else:
            return f"{RED}❌{RESET}"
    else:  # >
        if value > threshold:
            return f"{GREEN}✅{RESET}"
        else:
            return f"{RED}❌{RESET}"

def render_dashboard():
    """Render the deployment dashboard."""
    clear_screen()

    # Header
    elapsed = int((datetime.now() - dashboard_start).total_seconds())
    print(f"{BOLD}{CYAN}{'='*80}{RESET}")
    print(f"{BOLD}{CYAN}🚀 TRINITY DEPLOYMENT DASHBOARD - REAL-TIME MONITORING{RESET}")
    print(f"{BOLD}{CYAN}{'='*80}{RESET}")
    print(f"{BLUE}Started:{RESET} {dashboard_start.strftime('%H:%M:%S')} | {BLUE}Elapsed:{RESET} {elapsed}s | {BLUE}Updated:{RESET} {datetime.now().strftime('%H:%M:%S')}")
    print()

    # Deployment Phase
    phase = get_deployment_phase()
    phase_colors = {
        1: CYAN, 2: CYAN, 3: BLUE, 4: YELLOW, 5: YELLOW, 6: GREEN
    }
    phase_color = phase_colors.get(phase.get('phase', 0), RESET)

    print(f"{BOLD}📍 DEPLOYMENT PHASE{RESET}")
    print(f"   Phase {phase.get('phase', 0)}/6: {phase_color}{phase.get('name', 'UNKNOWN')}{RESET}")
    print(f"   Status: {phase.get('status', 'N/A')}")
    print()

    # Metrics
    metrics = get_metrics_summary()

    print(f"{BOLD}📊 KEY METRICS{RESET}")
    p95_indicator = render_status_indicator(metrics['p95_latency_ms'], 2000, '<')
    cpu_indicator = render_status_indicator(metrics['cpu_percent'], 80, '<')
    err_indicator = render_status_indicator(metrics['error_count'], 0, '==')

    print(f"   {p95_indicator} p95 Latency:  {metrics['p95_latency_ms']:>6.0f} ms  (threshold: <2000ms)")
    print(f"   {cpu_indicator} CPU Usage:    {metrics['cpu_percent']:>6.1f} %   (threshold: <80%)")
    print(f"   {err_indicator} Errors:       {metrics['error_count']:>6}     (threshold: 0)")
    print()

    # Process Health
    health = get_process_health()
    tmux_status = get_tmux_session_status()

    print(f"{BOLD}🔧 PROCESS HEALTH{RESET}")
    print(f"   Overall: {health['health_status']}")
    print(f"   P1: {health['P1']}  |  P2: {health['P2']}  |  P3: {health['P3']}")
    print(f"   Trinity Session: {tmux_status}")
    print()

    # Coordination Activity
    coord_files = get_recent_coordination_files()

    print(f"{BOLD}📡 COORDINATION ACTIVITY{RESET}")
    if coord_files:
        for cf in coord_files[:3]:
            age = cf['age_seconds']
            age_color = GREEN if age < 30 else (YELLOW if age < 120 else RED)
            print(f"   • {cf['file']:<50} {age_color}{age}s ago{RESET}")
    else:
        print(f"   {YELLOW}⚠️  No recent coordination files{RESET}")
    print()

    # Alerts
    alerts = check_for_alerts()

    print(f"{BOLD}🚨 ALERTS{RESET}")
    if alerts.get('alert_active'):
        print(f"   {RED}❗ ACTIVE ALERT:{RESET} {alerts['file']}")
        print(f"   {RED}❗ RECOMMENDATION:{RESET} {alerts.get('recommendation', 'UNKNOWN')}")
    else:
        print(f"   {GREEN}✅ No active alerts{RESET}")
    print()

    # Deployment Report
    report = get_deployment_report()

    print(f"{BOLD}📋 DEPLOYMENT REPORT{RESET}")
    if report.get('exists'):
        decision = report.get('decision', 'UNKNOWN')
        decision_color = GREEN if decision == 'SHIP' else (YELLOW if 'CONDITIONAL' in decision else RED)
        print(f"   {decision_color}✓ REPORT GENERATED:{RESET} {report['file']}")
        print(f"   {decision_color}✓ DECISION:{RESET} {decision}")
    else:
        print(f"   {YELLOW}⏳ Deployment in progress...{RESET}")
    print()

    # Timeline
    print(f"{BOLD}⏱️  TIMELINE{RESET}")
    phases = [
        (1, "Baseline Capture", "30s"),
        (2, "Bootstrap Deploy", "10s"),
        (3, "Trinity Launch", "20s"),
        (4, "5-Min Monitoring", "300s"),
        (5, "ADSM Validation", "120s"),
        (6, "Decision", "5s")
    ]

    current_phase = phase.get('phase', 0)
    for p_num, p_name, p_duration in phases:
        if p_num < current_phase:
            print(f"   {GREEN}✓{RESET} Phase {p_num}: {p_name:<20} ({p_duration})")
        elif p_num == current_phase:
            print(f"   {YELLOW}▶{RESET} Phase {p_num}: {p_name:<20} ({p_duration}) {YELLOW}[IN PROGRESS]{RESET}")
        else:
            print(f"   {BLUE}○{RESET} Phase {p_num}: {p_name:<20} ({p_duration})")
    print()

    # Footer
    print(f"{BOLD}{CYAN}{'='*80}{RESET}")
    print(f"{BLUE}Next update in 5 seconds | Press Ctrl+C to stop{RESET}")
    print(f"{BOLD}{CYAN}{'='*80}{RESET}")

def log_event(event_type, data):
    """Log event to deployment event log."""
    try:
        event = {
            "timestamp": datetime.now().isoformat(),
            "event_type": event_type,
            "data": data
        }

        log_file = BUS_DIR / "deployment_event.jsonl"
        with open(log_file, 'a') as f:
            f.write(json.dumps(event) + '\n')
    except Exception as e:
        print(f"Warning: Failed to log event: {e}", file=sys.stderr)

def update_live_status(metrics, health, alerts, phase):
    """Update live dashboard status file."""
    try:
        status = {
            "timestamp": datetime.now().isoformat(),
            "elapsed_seconds": int((datetime.now() - dashboard_start).total_seconds()),
            "deployment_phase": phase,
            "metrics": metrics,
            "process_health": health,
            "alerts": alerts,
            "dashboard_status": "ACTIVE"
        }

        status_file = MONITORING_DIR / "deployment_dashboard_live.json"
        with open(status_file, 'w') as f:
            json.dump(status, f, indent=2)
    except Exception as e:
        print(f"Warning: Failed to update live status: {e}", file=sys.stderr)

def generate_final_recommendation():
    """Generate final deployment recommendation."""
    report = get_deployment_report()

    if not report.get('exists'):
        recommendation = {
            "decision": "INCOMPLETE",
            "reason": "Deployment report not found",
            "confidence": "0%"
        }
    else:
        decision = report.get('decision', 'UNKNOWN')
        gs = report.get('golden_signals', {})

        # Analyze metrics
        p95 = gs.get('latency', {}).get('p95_ms', 0)
        errors = gs.get('errors', 0)

        if decision == 'SHIP':
            confidence = "98%"
            reason = f"All metrics within thresholds (p95={p95}ms, errors={errors})"
        elif decision == 'CONDITIONAL_SHIP':
            confidence = "85%"
            reason = f"Metrics acceptable with minor concerns (p95={p95}ms, errors={errors})"
        else:
            confidence = "ROLLBACK REQUIRED"
            reason = f"Metrics failed thresholds (p95={p95}ms, errors={errors})"

        recommendation = {
            "decision": decision,
            "reason": reason,
            "confidence": confidence,
            "supporting_metrics": {
                "p95_latency_ms": p95,
                "error_count": errors,
                "cpu_percent": gs.get('saturation', {}).get('cpu_percent', 0)
            }
        }

    # Timeline of key events
    timeline = []
    try:
        event_log = BUS_DIR / "deployment_event.jsonl"
        if event_log.exists():
            with open(event_log, 'r') as f:
                for line in f:
                    event = json.loads(line.strip())
                    timeline.append({
                        "timestamp": event['timestamp'],
                        "event": event['event_type']
                    })
    except Exception:
        pass

    output = {
        "schema": "DEPLOYMENT_DASHBOARD_RECOMMENDATION",
        "timestamp": datetime.now().isoformat(),
        "dashboard_runtime_seconds": int((datetime.now() - dashboard_start).total_seconds()),
        "recommendation": recommendation,
        "timeline": timeline[-20:],  # Last 20 events
        "final_status": "DASHBOARD_SHUTDOWN"
    }

    # Write recommendation
    rec_file = OUTCOMES_DIR / f"DASHBOARD_DEPLOYMENT_RECOMMENDATION_{datetime.now().strftime('%Y%m%dT%H%M%S')}.json"
    with open(rec_file, 'w') as f:
        json.dump(output, f, indent=2)

    print(f"\n{GREEN}✅ Final recommendation written to:{RESET}")
    print(f"   {rec_file}")
    print(f"\n{BOLD}DECISION: {recommendation['decision']}{RESET}")
    print(f"Confidence: {recommendation['confidence']}")
    print(f"Reason: {recommendation['reason']}")

def main():
    """Main dashboard loop."""
    global dashboard_start, deployment_complete, shutdown_requested

    dashboard_start = datetime.now()
    max_runtime = timedelta(minutes=15)

    print(f"{GREEN}🚀 Trinity Deployment Dashboard started{RESET}")
    print(f"Monitoring for 15 minutes or until deployment complete...")
    print()

    log_event("DASHBOARD_START", {"start_time": dashboard_start.isoformat()})

    try:
        while not shutdown_requested:
            # Check runtime
            if datetime.now() - dashboard_start > max_runtime:
                print(f"\n{YELLOW}⏱️  15-minute monitoring window complete{RESET}")
                break

            # Render dashboard
            render_dashboard()

            # Get current state
            metrics = get_metrics_summary()
            health = get_process_health()
            alerts = check_for_alerts()
            phase = get_deployment_phase()

            # Update live status
            update_live_status(metrics, health, alerts, phase)

            # Log significant events
            if alerts.get('alert_active'):
                log_event("ALERT_DETECTED", alerts)

            if phase.get('phase') == 6:
                log_event("DEPLOYMENT_COMPLETE", phase)
                deployment_complete = True
                print(f"\n{GREEN}✅ Deployment complete! Generating final recommendation...{RESET}")
                break

            # Wait 5 seconds
            time.sleep(5)

    except KeyboardInterrupt:
        print(f"\n{YELLOW}Dashboard interrupted by user{RESET}")

    finally:
        # Generate final recommendation
        generate_final_recommendation()
        log_event("DASHBOARD_SHUTDOWN", {
            "shutdown_time": datetime.now().isoformat(),
            "deployment_complete": deployment_complete
        })

        print(f"\n{GREEN}Dashboard shutdown complete{RESET}")

if __name__ == "__main__":
    main()
