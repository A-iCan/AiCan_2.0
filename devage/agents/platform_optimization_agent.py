#!/usr/bin/env python3
"""
Platform Optimization Agent - Phase 2 Deep Analysis Subagent #3
Monitors macOS-specific optimizations and platform bottlenecks

Protocol: H₀M + S²3G-ACKv1 + Zero-Regression + FPR ≤0.01
"""

import json
import time
import psutil
import os
import sys
from pathlib import Path
from datetime import datetime, timezone
from collections import defaultdict
import subprocess

# Configuration
SCAN_INTERVAL = 120  # 2 minutes
LOG_DIR = Path.home() / "DevAge/s23g/logs"
HEARTBEAT_DIR = Path.home() / "DevAge/s23g/heartbeats"
ANALYSIS_DIR = Path.home() / "DevAge/s23g/analysis"
COORDINATION_DIR = Path.home() / "DevAge/s23g/coordination"
REGISTRY_PATH = Path.home() / "DevAge/s23g/bus/agent_registry.jsonl"

# Ensure directories exist
for directory in [LOG_DIR, HEARTBEAT_DIR, ANALYSIS_DIR, COORDINATION_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# File paths
LOG_FILE = LOG_DIR / "platform_optimization_agent.log"
HEARTBEAT_FILE = HEARTBEAT_DIR / "platform_optimization_agent.json"
ANALYSIS_FILE = ANALYSIS_DIR / "platform_optimizations.json"

# Critical thresholds
MDWORKER_CPU_THRESHOLD = 50.0  # % CPU across all mdworker processes
MDWORKER_COUNT_THRESHOLD = 10  # Number of mdworker processes
PYTHON_VENV_THRESHOLD = 5  # Number of active Python venvs
TERMINAL_MEMORY_THRESHOLD = 500  # MB per terminal process


def log(message: str, level: str = "INFO"):
    """Write timestamped log message"""
    timestamp = datetime.now(timezone.utc).isoformat()
    log_entry = f"[{timestamp}] [{level}] {message}\n"

    with open(LOG_FILE, "a") as f:
        f.write(log_entry)

    if level in ["ERROR", "CRITICAL"]:
        print(log_entry.strip(), file=sys.stderr)
    else:
        print(log_entry.strip())


def atomic_write(path: Path, data: dict):
    """Atomic write using write-then-rename pattern"""
    temp_path = path.with_suffix('.tmp')
    try:
        with open(temp_path, 'w') as f:
            json.dump(data, f, indent=2)
        temp_path.rename(path)
    except Exception as e:
        log(f"Atomic write failed for {path}: {e}", "ERROR")
        if temp_path.exists():
            temp_path.unlink()
        raise


def register_event(event_type: str, status: str, details: dict):
    """Append event to agent registry"""
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "agent_id": "platform_optimization_agent",
        "event_type": event_type,
        "status": status,
        "details": details
    }

    try:
        with open(REGISTRY_PATH, "a") as f:
            f.write(json.dumps(event) + "\n")
    except Exception as e:
        log(f"Registry write failed: {e}", "ERROR")


def get_process_info(process):
    """Safely get process information"""
    try:
        return {
            'pid': process.pid,
            'name': process.name(),
            'cpu_percent': process.cpu_percent(interval=0.1),
            'memory_mb': process.memory_info().rss / 1024 / 1024,
            'num_threads': process.num_threads(),
            'status': process.status()
        }
    except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
        return None


def analyze_mdworker_processes():
    """Analyze Spotlight indexing (mdworker) processes"""
    mdworker_procs = []
    total_cpu = 0.0
    total_memory = 0.0

    for proc in psutil.process_iter(['pid', 'name']):
        try:
            if 'mdworker' in proc.info['name'].lower():
                info = get_process_info(proc)
                if info:
                    mdworker_procs.append(info)
                    total_cpu += info['cpu_percent']
                    total_memory += info['memory_mb']
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    return {
        'count': len(mdworker_procs),
        'total_cpu_percent': round(total_cpu, 2),
        'total_memory_mb': round(total_memory, 2),
        'avg_cpu_percent': round(total_cpu / len(mdworker_procs), 2) if mdworker_procs else 0,
        'processes': mdworker_procs[:5],  # Top 5 by order found
        'critical': total_cpu > MDWORKER_CPU_THRESHOLD or len(mdworker_procs) > MDWORKER_COUNT_THRESHOLD
    }


def analyze_python_environments():
    """Analyze Python venv usage and isolation"""
    python_procs = defaultdict(list)
    venv_paths = set()

    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            if 'python' in proc.info['name'].lower():
                cmdline = proc.info.get('cmdline', [])
                if cmdline:
                    python_path = cmdline[0]

                    # Detect venv
                    if '/venv/' in python_path or '/.venv/' in python_path or '/env/' in python_path:
                        venv_path = python_path.split('/bin/python')[0]
                        venv_paths.add(venv_path)

                    info = get_process_info(proc)
                    if info:
                        info['python_path'] = python_path
                        info['cmdline'] = ' '.join(cmdline[:3])  # First 3 args
                        python_procs[python_path].append(info)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    total_python_procs = sum(len(procs) for procs in python_procs.values())

    return {
        'active_venvs': len(venv_paths),
        'venv_paths': list(venv_paths),
        'unique_python_paths': len(python_procs),
        'total_python_processes': total_python_procs,
        'python_interpreters': [
            {
                'path': path,
                'process_count': len(procs),
                'total_cpu': round(sum(p['cpu_percent'] for p in procs), 2),
                'total_memory_mb': round(sum(p['memory_mb'] for p in procs), 2)
            }
            for path, procs in sorted(python_procs.items(), key=lambda x: len(x[1]), reverse=True)[:5]
        ],
        'critical': len(venv_paths) > PYTHON_VENV_THRESHOLD
    }


def analyze_terminal_processes():
    """Analyze iTerm/Terminal.app resource usage"""
    terminal_procs = []

    for proc in psutil.process_iter(['pid', 'name']):
        try:
            name = proc.info['name'].lower()
            if 'iterm' in name or 'terminal' in name or name == 'terminal.app':
                info = get_process_info(proc)
                if info:
                    terminal_procs.append(info)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    total_memory = sum(p['memory_mb'] for p in terminal_procs)
    max_memory = max((p['memory_mb'] for p in terminal_procs), default=0)

    return {
        'count': len(terminal_procs),
        'total_memory_mb': round(total_memory, 2),
        'avg_memory_mb': round(total_memory / len(terminal_procs), 2) if terminal_procs else 0,
        'max_memory_mb': round(max_memory, 2),
        'processes': sorted(terminal_procs, key=lambda x: x['memory_mb'], reverse=True)[:3],
        'critical': max_memory > TERMINAL_MEMORY_THRESHOLD
    }


def analyze_macos_specific_processes():
    """Analyze macOS-specific processes (mds_stores, WindowServer, etc.)"""
    macos_procs = {
        'mds_stores': [],
        'WindowServer': [],
        'kernel_task': [],
        'launchd': []
    }

    for proc in psutil.process_iter(['pid', 'name']):
        try:
            name = proc.info['name']
            for key in macos_procs.keys():
                if key in name:
                    info = get_process_info(proc)
                    if info:
                        macos_procs[key].append(info)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    return {
        category: {
            'count': len(procs),
            'total_cpu_percent': round(sum(p['cpu_percent'] for p in procs), 2),
            'total_memory_mb': round(sum(p['memory_mb'] for p in procs), 2),
            'top_process': max(procs, key=lambda x: x['cpu_percent']) if procs else None
        }
        for category, procs in macos_procs.items()
    }


def generate_optimization_recommendations(analysis: dict) -> list:
    """Generate actionable optimization recommendations"""
    recommendations = []

    # mdworker recommendations
    if analysis['mdworker']['critical']:
        recommendations.append({
            'priority': 'P1_HIGH',
            'category': 'spotlight_indexing',
            'issue': f"High Spotlight activity: {analysis['mdworker']['count']} mdworker processes using {analysis['mdworker']['total_cpu_percent']}% CPU",
            'recommendation': 'Add project directories to Spotlight exclusions (System Preferences > Spotlight > Privacy)',
            'impact': 'Reduce CPU overhead by 20-50%',
            'commands': [
                'sudo mdutil -a -i off  # Disable Spotlight indexing',
                'sudo mdutil -a -i on   # Re-enable after adding exclusions'
            ]
        })

    # Python venv recommendations
    if analysis['python_envs']['critical']:
        recommendations.append({
            'priority': 'P2_MEDIUM',
            'category': 'python_isolation',
            'issue': f"{analysis['python_envs']['active_venvs']} active venvs detected",
            'recommendation': 'Consolidate virtual environments, deactivate unused venvs',
            'impact': 'Reduce memory usage by ~100-200MB per venv',
            'commands': [
                'deactivate  # Exit current venv',
                'rm -rf unused_venv/  # Remove unused venvs'
            ]
        })

    # Terminal memory recommendations
    if analysis['terminal_procs']['critical']:
        recommendations.append({
            'priority': 'P2_MEDIUM',
            'category': 'terminal_resources',
            'issue': f"Terminal process using {analysis['terminal_procs']['max_memory_mb']}MB memory",
            'recommendation': 'Restart terminal, reduce scrollback buffer size',
            'impact': 'Reduce memory usage by 50-300MB',
            'commands': [
                'iTerm: Preferences > Profiles > Terminal > Scrollback lines (reduce to 1000)',
                'Terminal: Preferences > Profiles > Scrollback (reduce buffer)'
            ]
        })

    # Low mdworker activity - positive feedback
    if not analysis['mdworker']['critical'] and analysis['mdworker']['count'] < 5:
        recommendations.append({
            'priority': 'P3_LOW',
            'category': 'system_health',
            'issue': 'Low Spotlight activity detected',
            'recommendation': 'Spotlight indexing optimized - maintain current exclusions',
            'impact': 'Baseline performance optimal',
            'commands': []
        })

    return recommendations


def create_coordination_file_if_critical(analysis: dict, recommendations: list):
    """Create coordination file for critical issues"""
    critical_issues = [r for r in recommendations if r['priority'] == 'P1_HIGH']

    if critical_issues:
        coord_file = COORDINATION_DIR / f"CC_TO_CD_PLATFORM_CRITICAL_{int(time.time())}.json"

        coord_data = {
            "schema": "v2",
            "task_id": f"platform_optimization_{int(time.time())}",
            "type": "BLOCKER",
            "action": "INVESTIGATE_PLATFORM_ISSUES",
            "priority": "P1_HIGH",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "from": "CC_EXECUTOR",
            "to": "CD_EXECUTIVE",
            "payload": {
                "critical_issues": critical_issues,
                "mdworker_analysis": analysis['mdworker'],
                "recommended_actions": [issue['recommendation'] for issue in critical_issues]
            }
        }

        atomic_write(coord_file, coord_data)
        log(f"Created critical coordination file: {coord_file}", "WARN")

        register_event(
            event_type="CRITICAL_PLATFORM_ISSUE",
            status="ESCALATED_TO_CD",
            details={"coordination_file": str(coord_file), "issue_count": len(critical_issues)}
        )


def write_heartbeat(analysis: dict):
    """Write Golden Signals heartbeat"""
    heartbeat = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "agent_id": "platform_optimization_agent",
        "status": "ACTIVE",
        "golden_signals": {
            "latency_ms": SCAN_INTERVAL * 1000,  # Scan interval in ms
            "traffic_qps": 1 / SCAN_INTERVAL,  # Scans per second
            "errors_count": 0,  # No errors in this iteration
            "saturation_percent": max(
                analysis['mdworker']['total_cpu_percent'],
                analysis['terminal_procs']['max_memory_mb'] / TERMINAL_MEMORY_THRESHOLD * 100
            )
        },
        "platform_metrics": {
            "mdworker_count": analysis['mdworker']['count'],
            "mdworker_cpu_percent": analysis['mdworker']['total_cpu_percent'],
            "active_venvs": analysis['python_envs']['active_venvs'],
            "terminal_memory_mb": analysis['terminal_procs']['total_memory_mb']
        }
    }

    atomic_write(HEARTBEAT_FILE, heartbeat)


def main():
    """Main agent loop"""
    log("Platform Optimization Agent starting", "INFO")

    register_event(
        event_type="AGENT_START",
        status="INITIALIZED",
        details={"pid": os.getpid(), "scan_interval_sec": SCAN_INTERVAL}
    )

    iteration = 0

    try:
        while True:
            iteration += 1
            log(f"Starting scan iteration {iteration}", "INFO")

            try:
                # Perform analysis
                mdworker_analysis = analyze_mdworker_processes()
                python_env_analysis = analyze_python_environments()
                terminal_analysis = analyze_terminal_processes()
                macos_analysis = analyze_macos_specific_processes()

                # Combine analysis
                full_analysis = {
                    'timestamp': datetime.now(timezone.utc).isoformat(),
                    'iteration': iteration,
                    'mdworker': mdworker_analysis,
                    'python_envs': python_env_analysis,
                    'terminal_procs': terminal_analysis,
                    'macos_specific': macos_analysis
                }

                # Generate recommendations
                recommendations = generate_optimization_recommendations(full_analysis)
                full_analysis['recommendations'] = recommendations

                # Write analysis file
                atomic_write(ANALYSIS_FILE, full_analysis)

                # Write heartbeat
                write_heartbeat(full_analysis)

                # Create coordination file if critical
                create_coordination_file_if_critical(full_analysis, recommendations)

                # Log summary
                critical_count = len([r for r in recommendations if r['priority'] == 'P1_HIGH'])
                log(f"Scan {iteration} complete: {len(recommendations)} recommendations ({critical_count} critical)", "INFO")

                register_event(
                    event_type="SCAN_COMPLETE",
                    status="SUCCESS",
                    details={
                        "iteration": iteration,
                        "recommendations": len(recommendations),
                        "critical_issues": critical_count
                    }
                )

            except Exception as e:
                log(f"Scan iteration {iteration} failed: {e}", "ERROR")
                register_event(
                    event_type="SCAN_ERROR",
                    status="FAILED",
                    details={"iteration": iteration, "error": str(e)}
                )

            # Wait for next interval
            time.sleep(SCAN_INTERVAL)

    except KeyboardInterrupt:
        log("Platform Optimization Agent shutting down (KeyboardInterrupt)", "INFO")
        register_event(
            event_type="AGENT_STOP",
            status="SHUTDOWN",
            details={"reason": "KeyboardInterrupt", "iterations_completed": iteration}
        )
    except Exception as e:
        log(f"Platform Optimization Agent crashed: {e}", "CRITICAL")
        register_event(
            event_type="AGENT_CRASH",
            status="FATAL_ERROR",
            details={"error": str(e), "iterations_completed": iteration}
        )
        raise


if __name__ == "__main__":
    main()
