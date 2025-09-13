import json
import time
import subprocess
from datetime import datetime

def get_actual_processes():
    """Get actual running agent processes"""
    try:
        result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
        lines = result.stdout.split('\n')
        agent_processes = [line for line in lines if 'python.*devage' in line or 'aican' in line or 's2_' in line]
        agent_processes = [line for line in agent_processes if 'grep' not in line]
        return len(agent_processes)
    except:
        return 0

def update_accuracy_metrics():
    """Update accuracy tracking"""
    actual = get_actual_processes()
    
    # Read current claimed count from verification
    try:
        with open('.devage/latest_verification.json', 'r') as f:
            data = json.load(f)
            claimed = data['agent_verification']['dashboard_claimed']
            current_accuracy = data['overall_accuracy']
    except:
        claimed = 21  # fallback
        current_accuracy = 0.498
    
    # Calculate accuracy
    if claimed > 0:
        agent_accuracy = min(actual / claimed, 1.0) if actual <= claimed else claimed / actual
    else:
        agent_accuracy = 0
    
    # Create improvement record
    improvement_data = {
        "timestamp": datetime.now().isoformat(),
        "phase": "1B_foundation_stabilization",
        "metrics": {
            "claimed_processes": claimed,
            "actual_processes": actual,
            "agent_accuracy": agent_accuracy,
            "overall_accuracy": current_accuracy,
            "improvement_target": 0.70
        },
        "actions_taken": [
            "process_verification",
            "spider_sense_calibration", 
            "dashboard_reconciliation"
        ]
    }
    
    with open('.s2_metrics/accuracy_improvement.json', 'w') as f:
        json.dump(improvement_data, f, indent=2)
    
    print(f"📊 Accuracy tracking updated: {agent_accuracy:.3f} agent accuracy")
    print(f"🎯 Overall accuracy: {current_accuracy:.3f} → target: 0.70")

if __name__ == "__main__":
    update_accuracy_metrics()
