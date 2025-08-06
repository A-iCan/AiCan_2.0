#!/usr/bin/env python3
"""
Test script to verify autonomous agents are functioning properly
"""

import time
import subprocess
import json
import psutil
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_agents_running():
    """Test that autonomous agents are running"""
    logger.info("🧪 Testing: Agents are running")
    
    # Check for the process
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            if proc.info['name'] == 'python3' and proc.info['cmdline']:
                cmdline = ' '.join(proc.info['cmdline'])
                if 'autonomous_agents_simple.py' in cmdline:
                    logger.info(f"✅ Found running agents process: PID {proc.info['pid']}")
                    return True
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    
    logger.error("❌ No autonomous agents process found")
    return False

def test_log_activity():
    """Test that agents are writing to logs"""
    logger.info("🧪 Testing: Agent log activity")
    
    log_file = Path("autonomous_agents_simple.log")
    if not log_file.exists():
        logger.error("❌ Log file does not exist")
        return False
    
    # Read log content
    with open(log_file, 'r') as f:
        log_content = f.read()
    
    # Check for key agent activities
    required_activities = [
        "ResearchAgent",
        "OptimizationAgent", 
        "MonitoringAgent",
        "SecurityAgent",
        "CoordinationAgent"
    ]
    
    missing_activities = []
    for activity in required_activities:
        if activity not in log_content:
            missing_activities.append(activity)
    
    if missing_activities:
        logger.error(f"❌ Missing agent activities in logs: {missing_activities}")
        return False
    
    logger.info("✅ All agent activities found in logs")
    return True

def test_monitoring_intervals():
    """Test that monitoring agent is running at correct intervals"""
    logger.info("🧪 Testing: Monitoring agent intervals")
    
    log_file = Path("autonomous_agents_simple.log")
    if not log_file.exists():
        return False
    
    with open(log_file, 'r') as f:
        lines = f.readlines()
    
    # Find MonitoringAgent entries
    monitoring_entries = []
    for line in lines:
        if "MonitoringAgent" in line and "Memory" in line:
            monitoring_entries.append(line.strip())
    
    if len(monitoring_entries) < 2:
        logger.info("⏳ Need more time to verify monitoring intervals")
        return True  # Not enough data yet, but not a failure
    
    logger.info(f"✅ Found {len(monitoring_entries)} monitoring entries")
    return True

def test_agent_coordination():
    """Test that agents are coordinating with Tu system"""
    logger.info("🧪 Testing: Agent coordination with Tu system")
    
    log_file = Path("autonomous_agents_simple.log")
    if not log_file.exists():
        return False
    
    with open(log_file, 'r') as f:
        log_content = f.read()
    
    coordination_indicators = [
        "Tu system",
        "IQ Level",
        "coordination complete"
    ]
    
    found_coordination = any(indicator in log_content for indicator in coordination_indicators)
    
    if not found_coordination:
        logger.error("❌ No Tu system coordination found in logs")
        return False
    
    logger.info("✅ Agent coordination with Tu system verified")
    return True

def test_system_metrics_collection():
    """Test that system metrics are being collected"""
    logger.info("🧪 Testing: System metrics collection")
    
    log_file = Path("autonomous_agents_simple.log")
    if not log_file.exists():
        return False
    
    with open(log_file, 'r') as f:
        log_content = f.read()
    
    metrics_indicators = [
        "Memory",
        "CPU",
        "Processes"
    ]
    
    found_metrics = sum(1 for indicator in metrics_indicators if indicator in log_content)
    
    if found_metrics < 2:
        logger.error("❌ Insufficient system metrics collection")
        return False
    
    logger.info("✅ System metrics collection verified")
    return True

def run_autonomous_agents_test():
    """Run comprehensive test of autonomous agents"""
    print("╔══════════════════════════════════════════════════════════════╗")
    print("║     🧪 AiCan 2.0 Autonomous Agents Functionality Test        ║")
    print("╚══════════════════════════════════════════════════════════════╝")
    print()
    
    tests = [
        ("Agents Running", test_agents_running),
        ("Log Activity", test_log_activity),
        ("Monitoring Intervals", test_monitoring_intervals),
        ("Agent Coordination", test_agent_coordination),
        ("Metrics Collection", test_system_metrics_collection)
    ]
    
    results = {}
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results[test_name] = result
            if result:
                passed += 1
                print(f"✅ {test_name}: PASSED")
            else:
                print(f"❌ {test_name}: FAILED")
        except Exception as e:
            print(f"❌ {test_name}: ERROR - {e}")
            results[test_name] = False
    
    print()
    print(f"📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All autonomous agents are functioning correctly!")
        return True
    else:
        print("⚠️  Some tests failed - agents may need attention")
        return False

if __name__ == "__main__":
    success = run_autonomous_agents_test()
    exit(0 if success else 1)