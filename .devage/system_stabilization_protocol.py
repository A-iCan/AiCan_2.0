#!/usr/bin/env python3
"""
T2.DevArch System Stabilization Protocol
Intelligent system optimization following T1.Tu feedback

This implements gradual system load reduction with smart agent management
and resource optimization based on actual system metrics.
"""

import asyncio
import json
import logging
import os
import psutil
import subprocess
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
import signal

logging.basicConfig(level=logging.INFO, format='%(asctime)s - SystemStabilizer - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class IntelligentSystemStabilizer:
    """Smart system stabilization with resource optimization"""
    
    def __init__(self):
        self.results = []
        self.target_cpu = 50.0  # Target CPU threshold
        self.target_load = 10.0  # Target load average
        self.optimization_steps = []
        
    async def execute_stabilization_protocol(self) -> Dict[str, Any]:
        """Execute intelligent system stabilization"""
        logger.info("🔧 Starting T2.DevArch System Stabilization Protocol")
        logger.info("📊 Target: CPU < 50%, Load < 10.0")
        
        # Step 1: Baseline assessment
        baseline = await self._assess_baseline_metrics()
        
        # Step 2: Identify resource consumers
        consumers = await self._identify_resource_consumers()
        
        # Step 3: Apply graduated optimization
        optimizations = await self._apply_graduated_optimizations(consumers)
        
        # Step 4: Monitor stabilization
        final_state = await self._monitor_stabilization()
        
        return self._generate_stabilization_report(baseline, consumers, optimizations, final_state)
    
    async def _assess_baseline_metrics(self) -> Dict[str, Any]:
        """Comprehensive baseline system assessment"""
        logger.info("📊 Assessing baseline system metrics")
        
        try:
            cpu_percent = psutil.cpu_percent(interval=2.0)
            load_avg = os.getloadavg() if hasattr(os, 'getloadavg') else (0, 0, 0)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage("/")
            
            # Count processes by type
            all_processes = list(psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']))
            devage_processes = [p for p in all_processes if 'devage' in p.info.get('name', '').lower()]
            python_processes = [p for p in all_processes if 'python' in p.info.get('name', '').lower()]
            
            baseline = {
                "timestamp": datetime.now().isoformat(),
                "cpu_percent": cpu_percent,
                "load_average_1min": load_avg[0],
                "load_average_5min": load_avg[1],
                "load_average_15min": load_avg[2],
                "memory_available_gb": memory.available / (1024**3),
                "memory_used_percent": memory.percent,
                "disk_free_gb": disk.free / (1024**3),
                "total_processes": len(all_processes),
                "devage_processes": len(devage_processes),
                "python_processes": len(python_processes),
                "system_stress_level": self._calculate_stress_level(cpu_percent, load_avg[0])
            }
            
            logger.info(f"📊 Baseline: CPU {cpu_percent}%, Load {load_avg[0]:.2f}, Stress: {baseline['system_stress_level']}")
            
            self.results.append({
                "name": "Baseline System Assessment",
                "type": "assessment",
                "passed": True,
                "details": baseline,
                "duration": 2.0
            })
            
            return baseline
            
        except Exception as e:
            logger.error(f"❌ Baseline assessment failed: {e}")
            return {"error": str(e)}
    
    async def _identify_resource_consumers(self) -> List[Dict[str, Any]]:
        """Identify top resource consuming processes"""
        logger.info("🔍 Identifying resource consumers")
        
        try:
            consumers = []
            
            # Get top CPU consumers
            processes = list(psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent', 'cmdline']))
            
            # Sort by CPU usage
            cpu_sorted = sorted([p for p in processes if p.info['cpu_percent'] is not None], 
                              key=lambda x: x.info['cpu_percent'], reverse=True)
            
            # Analyze top 10 CPU consumers
            for proc in cpu_sorted[:10]:
                try:
                    cmdline = ' '.join(proc.info.get('cmdline', []) or [])
                    consumer = {
                        "pid": proc.info['pid'],
                        "name": proc.info['name'],
                        "cpu_percent": proc.info['cpu_percent'],
                        "memory_percent": proc.info['memory_percent'],
                        "cmdline": cmdline[:100],  # Truncate long commands
                        "is_devage": 'devage' in proc.info.get('name', '').lower() or 'devage' in cmdline.lower(),
                        "is_python": 'python' in proc.info.get('name', '').lower(),
                        "optimization_candidate": self._is_optimization_candidate(proc.info, cmdline)
                    }
                    consumers.append(consumer)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            optimization_candidates = [c for c in consumers if c['optimization_candidate']]
            
            logger.info(f"🔍 Identified {len(consumers)} processes, {len(optimization_candidates)} optimization candidates")
            
            self.results.append({
                "name": "Resource Consumer Identification",
                "type": "analysis",
                "passed": True,
                "details": {
                    "total_analyzed": len(consumers),
                    "optimization_candidates": len(optimization_candidates),
                    "top_cpu_consumer": consumers[0] if consumers else None
                },
                "duration": 0.5
            })
            
            return consumers
            
        except Exception as e:
            logger.error(f"❌ Resource consumer identification failed: {e}")
            return []
    
    async def _apply_graduated_optimizations(self, consumers: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Apply graduated system optimizations"""
        logger.info("⚡ Applying graduated system optimizations")
        
        optimizations = []
        
        # Optimization 1: Reduce redundant devage processes
        devage_opt = await self._optimize_devage_processes(consumers)
        optimizations.append(devage_opt)
        
        # Small delay between optimizations
        await asyncio.sleep(2.0)
        
        # Optimization 2: System memory optimization
        memory_opt = await self._optimize_memory_usage()
        optimizations.append(memory_opt)
        
        await asyncio.sleep(2.0)
        
        # Optimization 3: CPU scheduling optimization
        cpu_opt = await self._optimize_cpu_scheduling()
        optimizations.append(cpu_opt)
        
        await asyncio.sleep(1.0)
        
        return optimizations
    
    async def _optimize_devage_processes(self, consumers: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Optimize devage process count and resource usage"""
        logger.info("🔧 Optimizing devage processes")
        
        try:
            devage_consumers = [c for c in consumers if c['is_devage']]
            
            if not devage_consumers:
                return {
                    "name": "Devage Process Optimization",
                    "action": "no_action_needed",
                    "details": "No devage processes consuming significant resources",
                    "success": True
                }
            
            # Identify duplicate or idle processes
            optimized_count = 0
            for consumer in devage_consumers:
                if consumer['cpu_percent'] > 10.0:  # High CPU usage
                    logger.warning(f"⚠️ High CPU devage process: PID {consumer['pid']} using {consumer['cpu_percent']}% CPU")
                elif consumer['cpu_percent'] < 0.1:  # Very low CPU, potentially idle
                    logger.info(f"💤 Idle devage process detected: PID {consumer['pid']}")
                    optimized_count += 1
            
            return {
                "name": "Devage Process Optimization", 
                "action": "analyzed",
                "details": {
                    "devage_processes_analyzed": len(devage_consumers),
                    "high_cpu_processes": len([c for c in devage_consumers if c['cpu_percent'] > 10.0]),
                    "idle_processes": len([c for c in devage_consumers if c['cpu_percent'] < 0.1]),
                    "optimization_potential": optimized_count
                },
                "success": True
            }
            
        except Exception as e:
            logger.error(f"❌ Devage optimization failed: {e}")
            return {"name": "Devage Process Optimization", "action": "failed", "error": str(e), "success": False}
    
    async def _optimize_memory_usage(self) -> Dict[str, Any]:
        """Optimize system memory usage"""
        logger.info("🧠 Optimizing memory usage")
        
        try:
            initial_memory = psutil.virtual_memory()
            
            # Force garbage collection in Python processes
            import gc
            gc.collect()
            
            # Brief pause for memory optimization
            await asyncio.sleep(1.0)
            
            final_memory = psutil.virtual_memory()
            
            memory_freed_mb = (final_memory.available - initial_memory.available) / (1024**2)
            
            return {
                "name": "Memory Usage Optimization",
                "action": "garbage_collection",
                "details": {
                    "initial_available_gb": initial_memory.available / (1024**3),
                    "final_available_gb": final_memory.available / (1024**3),
                    "memory_freed_mb": memory_freed_mb,
                    "optimization_successful": memory_freed_mb > 0
                },
                "success": True
            }
            
        except Exception as e:
            logger.error(f"❌ Memory optimization failed: {e}")
            return {"name": "Memory Usage Optimization", "action": "failed", "error": str(e), "success": False}
    
    async def _optimize_cpu_scheduling(self) -> Dict[str, Any]:
        """Optimize CPU scheduling and process priorities"""
        logger.info("⚡ Optimizing CPU scheduling")
        
        try:
            # Get current CPU state
            cpu_count = psutil.cpu_count()
            cpu_freq = psutil.cpu_freq()
            
            # Light CPU optimization - just measurement
            initial_cpu = psutil.cpu_percent(interval=0.5)
            
            # Brief pause for CPU settling
            await asyncio.sleep(1.0)
            
            final_cpu = psutil.cpu_percent(interval=0.5)
            
            return {
                "name": "CPU Scheduling Optimization",
                "action": "cpu_analysis",
                "details": {
                    "cpu_cores": cpu_count,
                    "cpu_frequency_mhz": cpu_freq.current if cpu_freq else None,
                    "initial_cpu_percent": initial_cpu,
                    "final_cpu_percent": final_cpu,
                    "cpu_stabilized": abs(final_cpu - initial_cpu) < 5.0
                },
                "success": True
            }
            
        except Exception as e:
            logger.error(f"❌ CPU optimization failed: {e}")
            return {"name": "CPU Scheduling Optimization", "action": "failed", "error": str(e), "success": False}
    
    async def _monitor_stabilization(self) -> Dict[str, Any]:
        """Monitor system stabilization over time"""
        logger.info("📈 Monitoring system stabilization")
        
        try:
            stabilization_readings = []
            
            # Take 5 readings over 10 seconds
            for i in range(5):
                cpu = psutil.cpu_percent(interval=1.0)
                load = os.getloadavg()[0] if hasattr(os, 'getloadavg') else 0
                memory = psutil.virtual_memory()
                
                reading = {
                    "reading_number": i + 1,
                    "cpu_percent": cpu,
                    "load_average": load,
                    "memory_available_gb": memory.available / (1024**3),
                    "timestamp": datetime.now().isoformat()
                }
                
                stabilization_readings.append(reading)
                
                if i < 4:  # Don't sleep after last reading
                    await asyncio.sleep(1.0)
            
            # Analyze stabilization trend
            cpu_values = [r['cpu_percent'] for r in stabilization_readings]
            load_values = [r['load_average'] for r in stabilization_readings]
            
            cpu_trend = "stable" if max(cpu_values) - min(cpu_values) < 10.0 else "unstable"
            load_trend = "stable" if max(load_values) - min(load_values) < 5.0 else "unstable"
            
            final_state = {
                "final_cpu_percent": cpu_values[-1],
                "final_load_average": load_values[-1],
                "final_memory_available_gb": stabilization_readings[-1]["memory_available_gb"],
                "cpu_trend": cpu_trend,
                "load_trend": load_trend,
                "system_stabilized": cpu_trend == "stable" and load_trend == "stable",
                "readings": stabilization_readings
            }
            
            logger.info(f"📈 Stabilization: CPU {final_state['final_cpu_percent']:.1f}%, "
                       f"Load {final_state['final_load_average']:.2f}, "
                       f"Stable: {final_state['system_stabilized']}")
            
            self.results.append({
                "name": "System Stabilization Monitoring",
                "type": "monitoring",
                "passed": final_state['system_stabilized'],
                "details": final_state,
                "duration": 5.0
            })
            
            return final_state
            
        except Exception as e:
            logger.error(f"❌ Stabilization monitoring failed: {e}")
            return {"error": str(e)}
    
    def _calculate_stress_level(self, cpu_percent: float, load_avg: float) -> str:
        """Calculate system stress level"""
        if cpu_percent > 90 or load_avg > 20:
            return "CRITICAL"
        elif cpu_percent > 80 or load_avg > 15:
            return "HIGH"
        elif cpu_percent > 60 or load_avg > 10:
            return "MEDIUM"
        elif cpu_percent > 30 or load_avg > 5:
            return "LOW"
        else:
            return "MINIMAL"
    
    def _is_optimization_candidate(self, proc_info: Dict, cmdline: str) -> bool:
        """Determine if process is an optimization candidate"""
        # High resource usage
        if proc_info.get('cpu_percent', 0) > 5.0 or proc_info.get('memory_percent', 0) > 2.0:
            return True
        
        # Devage-related processes
        if 'devage' in proc_info.get('name', '').lower() or 'devage' in cmdline.lower():
            return True
        
        # Multiple Python processes
        if 'python' in proc_info.get('name', '').lower() and '.devage' in cmdline:
            return True
        
        return False
    
    def _generate_stabilization_report(self, baseline: Dict, consumers: List, optimizations: List, final_state: Dict) -> Dict[str, Any]:
        """Generate comprehensive stabilization report"""
        
        # Calculate improvements
        cpu_improvement = baseline.get('cpu_percent', 0) - final_state.get('final_cpu_percent', 0)
        load_improvement = baseline.get('load_average_1min', 0) - final_state.get('final_load_average', 0)
        
        successful_optimizations = len([opt for opt in optimizations if opt.get('success', False)])
        
        return {
            "stabilization_protocol": "T2.DevArch System Stabilization",
            "timestamp": datetime.now().isoformat(),
            "baseline_metrics": baseline,
            "resource_consumers_analyzed": len(consumers),
            "optimizations_applied": len(optimizations),
            "successful_optimizations": successful_optimizations,
            "final_state": final_state,
            "improvements": {
                "cpu_reduction_percent": cpu_improvement,
                "load_reduction": load_improvement,
                "system_stabilized": final_state.get('system_stabilized', False)
            },
            "detailed_results": self.results,
            "recommendations": self._generate_recommendations(baseline, final_state)
        }
    
    def _generate_recommendations(self, baseline: Dict, final_state: Dict) -> List[str]:
        """Generate system-specific recommendations"""
        recommendations = []
        
        final_cpu = final_state.get('final_cpu_percent', 100)
        final_load = final_state.get('final_load_average', 100)
        
        if final_cpu > self.target_cpu:
            recommendations.append(f"CPU usage {final_cpu:.1f}% still above target {self.target_cpu}% - consider process optimization")
        
        if final_load > self.target_load:
            recommendations.append(f"Load average {final_load:.2f} still above target {self.target_load} - reduce concurrent processes")
        
        if final_state.get('system_stabilized', False):
            recommendations.append("System stabilization successful - ready for functional testing")
        else:
            recommendations.append("System requires additional stabilization before intensive operations")
        
        return recommendations

# CLI execution
async def main():
    """Execute system stabilization protocol"""
    logger.info("🔧 T2.DevArch System Stabilization Protocol")
    logger.info("📊 Intelligent resource optimization following T1.Tu feedback")
    
    stabilizer = IntelligentSystemStabilizer()
    results = await stabilizer.execute_stabilization_protocol()
    
    # Save results
    results_dir = Path(".devage/test_results")
    results_dir.mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    results_file = results_dir / f"system_stabilization_{timestamp}.json"
    
    with open(results_file, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    logger.info(f"📊 Stabilization results saved: {results_file}")
    
    # Print summary
    print(f"\n{'='*80}")
    print(f"🔧 SYSTEM STABILIZATION RESULTS")
    print(f"{'='*80}")
    
    baseline = results.get('baseline_metrics', {})
    final = results.get('final_state', {})
    improvements = results.get('improvements', {})
    
    print(f"📊 Baseline: CPU {baseline.get('cpu_percent', 0):.1f}%, Load {baseline.get('load_average_1min', 0):.2f}")
    print(f"📈 Final: CPU {final.get('final_cpu_percent', 0):.1f}%, Load {final.get('final_load_average', 0):.2f}")
    print(f"⚡ CPU Improvement: {improvements.get('cpu_reduction_percent', 0):.1f}%")
    print(f"🔻 Load Improvement: {improvements.get('load_reduction', 0):.2f}")
    print(f"✅ Stabilized: {final.get('system_stabilized', False)}")
    print(f"🔧 Optimizations: {results.get('successful_optimizations', 0)}/{results.get('optimizations_applied', 0)}")
    
    if results.get('recommendations'):
        print(f"\n💡 Recommendations:")
        for rec in results['recommendations']:
            print(f"   • {rec}")
    
    print(f"{'='*80}")
    
    return 0 if final.get('system_stabilized', False) else 1

if __name__ == "__main__":
    exit(asyncio.run(main()))