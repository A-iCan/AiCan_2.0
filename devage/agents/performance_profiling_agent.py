#!/usr/bin/env python3
"""
Performance Profiling Agent - Phase 2 Deep Analysis Subagent #1

MISSION: Monitor API call patterns, latency distribution, memory usage, and identify bottlenecks
OUTPUT: Golden Signals heartbeats + coordination file recommendations

Protocol: H₀M + S²3G-ACKv1 + Google SRE Golden Signals
Interval: 60 seconds
"""

import json
import time
import psutil
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Any
from collections import defaultdict, deque
import traceback

# ============================================================================
# CONFIGURATION
# ============================================================================

BASE_DIR = Path.home() / "DevAge" / "s23g"
LOGS_DIR = BASE_DIR / "logs"
HEARTBEATS_DIR = BASE_DIR / "heartbeats"
COORDINATION_DIR = BASE_DIR / "coordination"
OUTCOMES_DIR = BASE_DIR / "outcomes"

LOGS_DIR.mkdir(parents=True, exist_ok=True)
HEARTBEATS_DIR.mkdir(parents=True, exist_ok=True)
COORDINATION_DIR.mkdir(parents=True, exist_ok=True)

AGENT_NAME = "performance_profiling_agent"
LOG_FILE = LOGS_DIR / f"{AGENT_NAME}.log"
HEARTBEAT_FILE = HEARTBEATS_DIR / f"{AGENT_NAME}.json"
INTERVAL_SECONDS = 60

# Performance tracking windows
LATENCY_WINDOW = deque(maxlen=100)  # Last 100 measurements
MEMORY_WINDOW = deque(maxlen=100)
API_CALL_WINDOW = deque(maxlen=100)

# ============================================================================
# LOGGING
# ============================================================================

def log(message: str, level: str = "INFO"):
    """Thread-safe logging with timestamp"""
    timestamp = datetime.now(timezone.utc).isoformat()
    log_entry = f"[{timestamp}] [{level}] {message}\n"

    try:
        with open(LOG_FILE, "a") as f:
            f.write(log_entry)
        print(log_entry.strip())
    except Exception as e:
        print(f"LOGGING ERROR: {e}")

# ============================================================================
# ATOMIC WRITES
# ============================================================================

def atomic_write(filepath: Path, data: Dict[str, Any]):
    """Write-then-rename for atomicity"""
    temp_path = filepath.with_suffix('.tmp')
    try:
        with open(temp_path, 'w') as f:
            json.dump(data, f, indent=2)
        temp_path.rename(filepath)
    except Exception as e:
        log(f"Atomic write failed for {filepath}: {e}", "ERROR")
        if temp_path.exists():
            temp_path.unlink()
        raise

# ============================================================================
# PERFORMANCE METRICS COLLECTION
# ============================================================================

def collect_system_metrics() -> Dict[str, Any]:
    """Collect system-level performance metrics"""
    try:
        process = psutil.Process()

        # CPU and Memory
        cpu_percent = process.cpu_percent(interval=0.1)
        memory_info = process.memory_info()
        memory_mb = memory_info.rss / (1024 * 1024)
        memory_percent = process.memory_percent()

        # System-wide metrics
        system_cpu = psutil.cpu_percent(interval=0.1)
        system_memory = psutil.virtual_memory().percent

        # Disk I/O
        disk_usage = psutil.disk_usage(str(BASE_DIR))

        return {
            "process": {
                "cpu_percent": cpu_percent,
                "memory_mb": memory_mb,
                "memory_percent": memory_percent,
                "num_threads": process.num_threads(),
                "open_files": len(process.open_files()),
            },
            "system": {
                "cpu_percent": system_cpu,
                "memory_percent": system_memory,
                "disk_usage_percent": disk_usage.percent,
                "disk_free_gb": disk_usage.free / (1024**3),
            }
        }
    except Exception as e:
        log(f"Error collecting system metrics: {e}", "ERROR")
        return {}

def analyze_coordination_files() -> Dict[str, Any]:
    """Analyze coordination file patterns and latency"""
    try:
        coord_files = list(COORDINATION_DIR.glob("*.json"))

        if not coord_files:
            return {
                "total_files": 0,
                "avg_file_size_kb": 0,
                "file_age_distribution": {},
                "type_distribution": {},
            }

        file_sizes = []
        file_ages = []
        file_types = defaultdict(int)
        current_time = time.time()

        for file_path in coord_files:
            try:
                # File size
                size_kb = file_path.stat().st_size / 1024
                file_sizes.append(size_kb)

                # File age (seconds)
                mtime = file_path.stat().st_mtime
                age_seconds = current_time - mtime
                file_ages.append(age_seconds)

                # File type from name
                if "CC_TO_CD" in file_path.name:
                    file_types["CC_TO_CD"] += 1
                elif "CD_TO_CC" in file_path.name:
                    file_types["CD_TO_CC"] += 1
                else:
                    file_types["OTHER"] += 1

            except Exception as e:
                log(f"Error analyzing file {file_path}: {e}", "WARNING")

        # Calculate percentiles for file ages
        sorted_ages = sorted(file_ages)
        n = len(sorted_ages)

        return {
            "total_files": len(coord_files),
            "avg_file_size_kb": sum(file_sizes) / len(file_sizes) if file_sizes else 0,
            "max_file_size_kb": max(file_sizes) if file_sizes else 0,
            "file_age_distribution": {
                "p50_seconds": sorted_ages[n // 2] if n > 0 else 0,
                "p95_seconds": sorted_ages[int(n * 0.95)] if n > 0 else 0,
                "p99_seconds": sorted_ages[int(n * 0.99)] if n > 0 else 0,
                "oldest_seconds": sorted_ages[-1] if n > 0 else 0,
            },
            "type_distribution": dict(file_types),
        }
    except Exception as e:
        log(f"Error analyzing coordination files: {e}", "ERROR")
        return {}

def analyze_outcome_locks() -> Dict[str, Any]:
    """Analyze outcome lock patterns"""
    try:
        outcome_files = list(OUTCOMES_DIR.glob("*.json"))

        if not outcome_files:
            return {
                "total_locks": 0,
                "protocols": {},
                "statuses": {},
            }

        protocols = defaultdict(int)
        statuses = defaultdict(int)

        for file_path in outcome_files:
            try:
                with open(file_path, 'r') as f:
                    data = json.load(f)

                protocol = data.get("protocol", "UNKNOWN")
                status = data.get("status", "UNKNOWN")

                protocols[protocol] += 1
                statuses[status] += 1

            except Exception as e:
                log(f"Error reading outcome lock {file_path}: {e}", "WARNING")

        return {
            "total_locks": len(outcome_files),
            "protocols": dict(protocols),
            "statuses": dict(statuses),
        }
    except Exception as e:
        log(f"Error analyzing outcome locks: {e}", "ERROR")
        return {}

def calculate_latency_percentiles(window: deque) -> Dict[str, float]:
    """Calculate p50/p95/p99 latency from window"""
    if not window:
        return {"p50": 0.0, "p95": 0.0, "p99": 0.0}

    sorted_values = sorted(window)
    n = len(sorted_values)

    return {
        "p50": sorted_values[n // 2],
        "p95": sorted_values[int(n * 0.95)] if n > 0 else 0.0,
        "p99": sorted_values[int(n * 0.99)] if n > 0 else 0.0,
        "min": sorted_values[0],
        "max": sorted_values[-1],
        "avg": sum(sorted_values) / n,
    }

# ============================================================================
# BOTTLENECK DETECTION
# ============================================================================

def detect_bottlenecks(metrics: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Identify performance bottlenecks based on thresholds"""
    bottlenecks = []

    # Check system CPU
    system_cpu = metrics.get("system", {}).get("cpu_percent", 0)
    if system_cpu > 80:
        bottlenecks.append({
            "type": "HIGH_CPU",
            "severity": "CRITICAL" if system_cpu > 90 else "HIGH",
            "value": system_cpu,
            "threshold": 80,
            "recommendation": "Investigate CPU-intensive processes. Consider scaling or optimization.",
        })

    # Check system memory
    system_memory = metrics.get("system", {}).get("memory_percent", 0)
    if system_memory > 85:
        bottlenecks.append({
            "type": "HIGH_MEMORY",
            "severity": "CRITICAL" if system_memory > 95 else "HIGH",
            "value": system_memory,
            "threshold": 85,
            "recommendation": "Memory pressure detected. Review memory-intensive agents.",
        })

    # Check disk usage
    disk_usage = metrics.get("system", {}).get("disk_usage_percent", 0)
    if disk_usage > 90:
        bottlenecks.append({
            "type": "HIGH_DISK_USAGE",
            "severity": "CRITICAL" if disk_usage > 95 else "HIGH",
            "value": disk_usage,
            "threshold": 90,
            "recommendation": "Disk nearly full. Archive or clean old files.",
        })

    # Check coordination file staleness
    coord_analysis = metrics.get("coordination_files", {})
    oldest_file_age = coord_analysis.get("file_age_distribution", {}).get("oldest_seconds", 0)
    if oldest_file_age > 300:  # 5 minutes
        bottlenecks.append({
            "type": "STALE_COORDINATION_FILES",
            "severity": "MEDIUM",
            "value": oldest_file_age,
            "threshold": 300,
            "recommendation": "Stale coordination files detected. Review file cleanup process.",
        })

    return bottlenecks

# ============================================================================
# RECOMMENDATIONS ENGINE
# ============================================================================

def generate_recommendations(metrics: Dict[str, Any], bottlenecks: List[Dict[str, Any]]) -> List[str]:
    """Generate actionable performance optimization recommendations"""
    recommendations = []

    # From bottlenecks
    for bottleneck in bottlenecks:
        recommendations.append(f"[{bottleneck['severity']}] {bottleneck['recommendation']}")

    # Coordination file analysis
    coord_files = metrics.get("coordination_files", {})
    total_files = coord_files.get("total_files", 0)

    if total_files > 100:
        recommendations.append(
            "[MEDIUM] High coordination file count detected. Implement cleanup policy."
        )

    # Memory trend analysis
    if len(MEMORY_WINDOW) > 10:
        recent_memory = list(MEMORY_WINDOW)[-10:]
        if all(recent_memory[i] < recent_memory[i+1] for i in range(len(recent_memory)-1)):
            recommendations.append(
                "[HIGH] Memory usage trending upward. Potential memory leak detected."
            )

    return recommendations if recommendations else ["No performance issues detected."]

# ============================================================================
# HEARTBEAT
# ============================================================================

def write_heartbeat(metrics: Dict[str, Any], bottlenecks: List[Dict[str, Any]]):
    """Write Golden Signals heartbeat"""
    try:
        heartbeat = {
            "agent": AGENT_NAME,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "status": "ACTIVE",
            "golden_signals": {
                "latency": {
                    "coordination_file_p95": metrics.get("coordination_files", {}).get("file_age_distribution", {}).get("p95_seconds", 0),
                    "coordination_file_p99": metrics.get("coordination_files", {}).get("file_age_distribution", {}).get("p99_seconds", 0),
                },
                "traffic": {
                    "coordination_files_total": metrics.get("coordination_files", {}).get("total_files", 0),
                    "outcome_locks_total": metrics.get("outcome_locks", {}).get("total_locks", 0),
                },
                "errors": {
                    "bottlenecks_detected": len(bottlenecks),
                },
                "saturation": {
                    "cpu_percent": metrics.get("system", {}).get("cpu_percent", 0),
                    "memory_percent": metrics.get("system", {}).get("memory_percent", 0),
                    "disk_usage_percent": metrics.get("system", {}).get("disk_usage_percent", 0),
                },
            },
            "metrics": metrics,
            "bottlenecks": bottlenecks,
        }

        atomic_write(HEARTBEAT_FILE, heartbeat)
        log(f"Heartbeat written: {len(bottlenecks)} bottlenecks detected")

    except Exception as e:
        log(f"Error writing heartbeat: {e}", "ERROR")

# ============================================================================
# COORDINATION FILE OUTPUT
# ============================================================================

def write_coordination_recommendations(recommendations: List[str], bottlenecks: List[Dict[str, Any]]):
    """Write performance recommendations to coordination file"""
    if not recommendations and not bottlenecks:
        return

    try:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        coord_file = COORDINATION_DIR / f"PERFORMANCE_RECOMMENDATIONS_{timestamp}.json"

        data = {
            "schema": "v2",
            "task_id": f"perf_rec_{timestamp}",
            "type": "RECOMMENDATION",
            "action": "REVIEW_PERFORMANCE_BOTTLENECKS",
            "priority": "P2_MEDIUM" if not any(b["severity"] == "CRITICAL" for b in bottlenecks) else "P1_HIGH",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "from": "PERFORMANCE_PROFILING_AGENT",
            "to": "CD_EXECUTIVE",
            "payload": {
                "recommendations": recommendations,
                "bottlenecks": bottlenecks,
                "action_required": len([b for b in bottlenecks if b["severity"] in ["CRITICAL", "HIGH"]]) > 0,
            }
        }

        atomic_write(coord_file, data)
        log(f"Coordination file written: {coord_file.name}")

    except Exception as e:
        log(f"Error writing coordination recommendations: {e}", "ERROR")

# ============================================================================
# MAIN LOOP
# ============================================================================

def main():
    """Main agent loop"""
    log(f"🚀 {AGENT_NAME} starting (PID: {os.getpid()})")
    log(f"Interval: {INTERVAL_SECONDS}s")
    log(f"Log file: {LOG_FILE}")
    log(f"Heartbeat file: {HEARTBEAT_FILE}")

    cycle = 0

    try:
        while True:
            cycle += 1
            start_time = time.time()

            log(f"--- Cycle {cycle} starting ---")

            try:
                # Collect metrics
                system_metrics = collect_system_metrics()
                coord_metrics = analyze_coordination_files()
                outcome_metrics = analyze_outcome_locks()

                # Update windows
                if system_metrics.get("process", {}).get("memory_mb"):
                    MEMORY_WINDOW.append(system_metrics["process"]["memory_mb"])

                # Aggregate metrics
                metrics = {
                    "system": system_metrics.get("system", {}),
                    "process": system_metrics.get("process", {}),
                    "coordination_files": coord_metrics,
                    "outcome_locks": outcome_metrics,
                }

                # Detect bottlenecks
                bottlenecks = detect_bottlenecks(metrics)

                # Generate recommendations
                recommendations = generate_recommendations(metrics, bottlenecks)

                # Write heartbeat
                write_heartbeat(metrics, bottlenecks)

                # Write coordination file if issues detected
                if bottlenecks or cycle % 10 == 0:  # Every 10 cycles or if bottlenecks
                    write_coordination_recommendations(recommendations, bottlenecks)

                # Log summary
                log(f"Cycle {cycle} complete: {len(bottlenecks)} bottlenecks, {len(recommendations)} recommendations")

            except Exception as e:
                log(f"Error in cycle {cycle}: {e}", "ERROR")
                log(traceback.format_exc(), "ERROR")

            # Sleep until next interval
            elapsed = time.time() - start_time
            sleep_time = max(0, INTERVAL_SECONDS - elapsed)

            if sleep_time > 0:
                time.sleep(sleep_time)
            else:
                log(f"WARNING: Cycle {cycle} took {elapsed:.2f}s (exceeds {INTERVAL_SECONDS}s interval)", "WARNING")

    except KeyboardInterrupt:
        log(f"{AGENT_NAME} shutting down gracefully (KeyboardInterrupt)")
    except Exception as e:
        log(f"FATAL ERROR: {e}", "ERROR")
        log(traceback.format_exc(), "ERROR")
        sys.exit(1)

# ============================================================================
# ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    main()
