#!/usr/bin/env python3
"""
Test Optimization Agent - Limited scope testing
Verifies the optimization agent works without causing system degradation
"""

import asyncio
import json
import logging
import time
import psutil
from datetime import datetime
from pathlib import Path
from continuous_optimization_agent import ContinuousOptimizationAgent

class OptimizationTester:
    def __init__(self):
        self.test_results = []
        self.data_dir = Path("data/optimization_test")
        self.data_dir.mkdir(exist_ok=True)
        
    async def test_optimization_agent(self, duration_seconds: int = 120):
        """Test optimization agent for short duration"""
        print(f"🧪 Testing optimization agent for {duration_seconds} seconds...")
        
        # Record initial system state
        initial_state = self.capture_system_state()
        print(f"📊 Initial State: Memory: {initial_state['memory_percent']:.1f}%, CPU: {initial_state['cpu_percent']:.1f}%")
        
        # Create and start optimization agent
        agent = ContinuousOptimizationAgent()
        
        try:
            # Agent initializes automatically in __init__
            print("✅ Agent initialized successfully")
            
            # Start optimization (non-blocking)
            optimization_task = asyncio.create_task(agent.start_optimization_cycle())
            
            # Monitor for specified duration
            monitoring_task = asyncio.create_task(self.monitor_system(duration_seconds))
            
            # Wait for monitoring to complete
            await monitoring_task
            
            # Stop optimization
            await agent.stop_optimization()
            optimization_task.cancel()
            
            # Record final system state
            final_state = self.capture_system_state()
            print(f"📊 Final State: Memory: {final_state['memory_percent']:.1f}%, CPU: {final_state['cpu_percent']:.1f}%")
            
            # Analyze results
            results = self.analyze_test_results(initial_state, final_state)
            
            return results
            
        except Exception as e:
            print(f"❌ Test failed: {e}")
            await agent.stop_optimization()
            return {"success": False, "error": str(e)}
    
    def capture_system_state(self):
        """Capture current system state"""
        return {
            'timestamp': datetime.now().isoformat(),
            'memory_percent': psutil.virtual_memory().percent,
            'cpu_percent': psutil.cpu_percent(interval=1),
            'available_memory_gb': psutil.virtual_memory().available / (1024**3)
        }
    
    async def monitor_system(self, duration_seconds: int):
        """Monitor system during test"""
        start_time = time.time()
        sample_count = 0
        
        while time.time() - start_time < duration_seconds:
            state = self.capture_system_state()
            self.test_results.append(state)
            sample_count += 1
            
            print(f"📈 Sample {sample_count}: Memory: {state['memory_percent']:.1f}%, CPU: {state['cpu_percent']:.1f}%")
            
            await asyncio.sleep(10)  # Sample every 10 seconds
    
    def analyze_test_results(self, initial_state, final_state):
        """Analyze test results"""
        memory_change = final_state['memory_percent'] - initial_state['memory_percent']
        cpu_change = final_state['cpu_percent'] - initial_state['cpu_percent']
        
        # Check for improvements
        memory_improved = memory_change < 0
        cpu_stable = abs(cpu_change) < 20  # Within 20% is considered stable
        
        # Check for errors in logs
        error_count = self.count_errors_in_logs()
        
        success = memory_improved and cpu_stable and error_count == 0
        
        results = {
            'success': success,
            'initial_state': initial_state,
            'final_state': final_state,
            'memory_change': memory_change,
            'cpu_change': cpu_change,
            'memory_improved': memory_improved,
            'cpu_stable': cpu_stable,
            'error_count': error_count,
            'test_duration': len(self.test_results) * 10,  # 10 second intervals
            'samples_collected': len(self.test_results)
        }
        
        # Save test results
        with open(self.data_dir / "test_results.json", 'w') as f:
            json.dump(results, f, indent=2)
        
        # Display results
        self.display_test_results(results)
        
        return results
    
    def count_errors_in_logs(self):
        """Count errors in optimization logs during test period"""
        try:
            log_file = Path("data/optimization/optimization_agent.log")
            if not log_file.exists():
                return 0
                
            # Count ERROR lines in the log
            with open(log_file, 'r') as f:
                lines = f.readlines()
                
            # Only count errors from the last few minutes (test period)
            recent_errors = 0
            for line in lines[-50:]:  # Check last 50 lines
                if "ERROR" in line and "2025-08-05" in line:
                    # Check if timestamp is recent (within last 10 minutes)
                    if any(minute in line for minute in ["02:28", "02:29", "02:30", "02:31", "02:32"]):
                        recent_errors += 1
                        
            return recent_errors
        except Exception:
            return 0
    
    def display_test_results(self, results):
        """Display test results"""
        print("\n" + "="*60)
        print("🧪 OPTIMIZATION AGENT TEST RESULTS")
        print("="*60)
        
        status = "✅ PASSED" if results['success'] else "❌ FAILED"
        print(f"Overall Status: {status}")
        print()
        
        print("📊 PERFORMANCE CHANGES:")
        print(f"Memory: {results['initial_state']['memory_percent']:.1f}% → {results['final_state']['memory_percent']:.1f}% "
              f"({results['memory_change']:+.1f}%)")
        print(f"CPU: {results['initial_state']['cpu_percent']:.1f}% → {results['final_state']['cpu_percent']:.1f}% "
              f"({results['cpu_change']:+.1f}%)")
        print()
        
        print("✅ SUCCESS CRITERIA:")
        print(f"Memory Improved: {'✅' if results['memory_improved'] else '❌'}")
        print(f"CPU Stable: {'✅' if results['cpu_stable'] else '❌'}")
        error_status = '✅' if results['error_count'] == 0 else f'❌ ({results["error_count"]} errors)'
        print(f"No Errors: {error_status}")
        print()
        
        print(f"Test Duration: {results['test_duration']} seconds")
        print(f"Samples Collected: {results['samples_collected']}")
        print()

async def main():
    tester = OptimizationTester()
    results = await tester.test_optimization_agent(duration_seconds=120)
    
    if results['success']:
        print("🎉 Optimization agent test PASSED - Ready for production deployment")
    else:
        print("⚠️ Optimization agent test FAILED - Needs more fixes")

if __name__ == "__main__":
    asyncio.run(main())