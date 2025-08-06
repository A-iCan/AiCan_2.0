#!/usr/bin/env python3
"""
Test the Autonomous Agent System
Creates test scenarios to verify the chain of command
"""

import json
import asyncio
from datetime import datetime
from pathlib import Path
import time
import subprocess

class AutonomousSystemTester:
    def __init__(self):
        self.test_results = []
        
    def create_test_task(self, task_type, description, priority="normal"):
        """Create a test task for the agents"""
        task_id = f"test_{int(time.time() * 1000)}"
        task = {
            "id": task_id,
            "type": task_type,
            "description": description,
            "priority": priority,
            "created_at": datetime.now().isoformat(),
            "requester": "test_system",
            "details": {
                "test": True,
                "purpose": "Verify autonomous agent functionality"
            }
        }
        
        # Save to pending tasks
        task_file = Path(f"tasks/pending/{task_id}.json")
        task_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(task_file, 'w') as f:
            json.dump(task, f, indent=2)
            
        print(f"✅ Created test task: {task_id}")
        print(f"   Type: {task_type}")
        print(f"   Description: {description}")
        
        return task_id
    
    def check_agent_status(self):
        """Check if agents are running"""
        print("\n🔍 Checking Agent Status...")
        
        agents = [
            ("Autonomous Code Improver", "deploy_code_improver"),
            ("Tu Agent", "tu_agent"),
            ("Workflow Manager", "workflow")
        ]
        
        running_count = 0
        for name, pattern in agents:
            try:
                result = subprocess.run(
                    f"pgrep -f '{pattern}'",
                    shell=True,
                    capture_output=True,
                    text=True
                )
                if result.stdout.strip():
                    print(f"✅ {name}: Running (PID: {result.stdout.strip()})")
                    running_count += 1
                else:
                    print(f"❌ {name}: Not running")
            except:
                print(f"❌ {name}: Check failed")
                
        return running_count > 0
    
    def test_code_improvement_request(self):
        """Test code improvement workflow"""
        print("\n📝 Test 1: Code Improvement Request")
        print("-" * 50)
        
        # Create a sample code file that needs improvement
        test_code = '''
def calculate_sum(numbers):
    total = 0
    for i in range(len(numbers)):
        total = total + numbers[i]
    return total

# This function could be improved
def process_data(data):
    result = []
    for item in data:
        if item > 0:
            result.append(item * 2)
    return result
'''
        
        test_file = Path("test_code_sample.py")
        with open(test_file, 'w') as f:
            f.write(test_code)
        
        # Create improvement task
        task_id = self.create_test_task(
            "code_improvement",
            f"Improve code quality for {test_file}",
            "high"
        )
        
        self.test_results.append({
            "test": "Code Improvement",
            "task_id": task_id,
            "status": "submitted"
        })
        
        return task_id
    
    def test_api_integration_request(self):
        """Test API integration approval"""
        print("\n🔌 Test 2: API Integration Request")
        print("-" * 50)
        
        task_id = self.create_test_task(
            "api_integration",
            "Integrate OpenAI API for code analysis",
            "normal"
        )
        
        self.test_results.append({
            "test": "API Integration",
            "task_id": task_id,
            "status": "submitted"
        })
        
        return task_id
    
    def test_deployment_request(self):
        """Test deployment approval"""
        print("\n🚀 Test 3: Deployment Request")
        print("-" * 50)
        
        task_id = self.create_test_task(
            "deployment_operation",
            "Deploy updated karaoke service to production",
            "critical"
        )
        
        self.test_results.append({
            "test": "Deployment",
            "task_id": task_id,
            "status": "submitted"
        })
        
        return task_id
    
    def check_task_processing(self, task_ids, timeout=30):
        """Check if tasks are being processed"""
        print(f"\n⏳ Waiting for task processing (up to {timeout}s)...")
        
        start_time = time.time()
        processed_count = 0
        
        while time.time() - start_time < timeout:
            for task_id in task_ids:
                # Check if task moved from pending
                pending_file = Path(f"tasks/pending/{task_id}.json")
                processed_file = Path(f"tasks/processed/{task_id}_result.json")
                
                if not pending_file.exists() or processed_file.exists():
                    print(f"✅ Task {task_id} has been processed")
                    processed_count += 1
                    task_ids.remove(task_id)
                    
            if not task_ids:
                break
                
            time.sleep(2)
        
        return processed_count
    
    def analyze_results(self):
        """Analyze test results"""
        print("\n📊 Test Results Summary")
        print("=" * 60)
        
        # Check processed tasks
        processed_dir = Path("tasks/processed")
        if processed_dir.exists():
            processed_files = list(processed_dir.glob("*.json"))
            print(f"📁 Processed tasks: {len(processed_files)}")
            
            # Show recent approvals
            if processed_files:
                print("\nRecent task results:")
                for pf in sorted(processed_files)[-3:]:
                    try:
                        with open(pf, 'r') as f:
                            data = json.load(f)
                            task = data.get('task', {})
                            result = data.get('result', {})
                            
                            print(f"\n  Task: {task.get('id', 'unknown')}")
                            print(f"  Type: {task.get('type', 'unknown')}")
                            print(f"  Decision: {result.get('decision', 'unknown')}")
                            print(f"  Processed: {data.get('processed_at', 'unknown')}")
                    except:
                        pass
        
        # Check logs for activity
        log_file = Path("logs/agents/autonomous_code_improver_error.log")
        if log_file.exists():
            with open(log_file, 'r') as f:
                content = f.read()
                approvals = content.count("approved")
                print(f"\n📈 Total approvals in log: {approvals}")
        
        print("\n" + "=" * 60)
    
    def run_all_tests(self):
        """Run all tests"""
        print("🚀 Starting Autonomous System Test Run")
        print("=" * 60)
        
        # Check if agents are running
        if not self.check_agent_status():
            print("\n⚠️  Warning: Some agents may not be running")
            print("Starting agents...")
            # Try to start agents
            subprocess.Popen([
                "python3", "deploy_code_improver.py", ".", 
                "--interval", "30", "--log-level", "INFO"
            ])
            time.sleep(5)
        
        # Run tests
        task_ids = []
        
        task_ids.append(self.test_code_improvement_request())
        time.sleep(1)
        
        task_ids.append(self.test_api_integration_request())
        time.sleep(1)
        
        task_ids.append(self.test_deployment_request())
        
        # Check processing
        processed = self.check_task_processing(task_ids.copy())
        
        # Analyze results
        self.analyze_results()
        
        print("\n✅ Test run completed!")
        print(f"📋 Tasks submitted: {len(self.test_results)}")
        print(f"✅ Tasks processed: {processed}")
        
        if processed > 0:
            print("\n🎉 Chain of command is working!")
            print("   Claude Code → Tu Agent → Execution")

def main():
    tester = AutonomousSystemTester()
    tester.run_all_tests()

if __name__ == "__main__":
    main()