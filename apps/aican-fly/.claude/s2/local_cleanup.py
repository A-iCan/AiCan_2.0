#!/usr/bin/env python3
"""
Local Development Cleanup Script
Manages port conflicts and process cleanup for AiCan Fly development
"""

import subprocess
import signal
import os
import time
import json
from datetime import datetime
from typing import List, Dict, Tuple

class LocalCleanup:
    def __init__(self):
        self.target_ports = [3000, 3001, 3007, 3008, 3009]
        self.process_patterns = [
            "npm run dev",
            "next dev",
            "fly/start",
            "node.*fly",
            "flyops-grind-agent"
        ]
        self.cleanup_results = []
        
    def find_processes_by_port(self, port: int) -> List[Dict]:
        """Find processes using a specific port"""
        try:
            # Use lsof to find processes using the port
            result = subprocess.run(['lsof', '-ti', f':{port}'], 
                                  capture_output=True, text=True)
            
            pids = result.stdout.strip().split('\n') if result.stdout.strip() else []
            processes = []
            
            for pid in pids:
                if pid:
                    try:
                        # Get process details
                        ps_result = subprocess.run(['ps', '-p', pid, '-o', 'pid,ppid,comm,args'], 
                                                 capture_output=True, text=True)
                        if ps_result.returncode == 0:
                            lines = ps_result.stdout.strip().split('\n')
                            if len(lines) > 1:  # Skip header
                                process_info = lines[1].strip().split(None, 3)
                                if len(process_info) >= 4:
                                    processes.append({
                                        'pid': int(process_info[0]),
                                        'ppid': int(process_info[1]),
                                        'command': process_info[2],
                                        'args': process_info[3],
                                        'port': port
                                    })
                    except (ValueError, IndexError):
                        continue
                        
            return processes
            
        except Exception as e:
            print(f"❌ Error finding processes on port {port}: {e}")
            return []
    
    def find_processes_by_pattern(self, pattern: str) -> List[Dict]:
        """Find processes matching a pattern"""
        try:
            # Use ps to find processes matching pattern
            result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
            processes = []
            
            for line in result.stdout.split('\n'):
                if pattern.lower() in line.lower() and 'grep' not in line:
                    parts = line.split(None, 10)
                    if len(parts) >= 11:
                        try:
                            processes.append({
                                'pid': int(parts[1]),
                                'user': parts[0],
                                'cpu': parts[2],
                                'mem': parts[3],
                                'command': parts[10],
                                'pattern': pattern
                            })
                        except ValueError:
                            continue
                            
            return processes
            
        except Exception as e:
            print(f"❌ Error finding processes for pattern '{pattern}': {e}")
            return []
    
    def kill_process(self, pid: int, force: bool = False) -> bool:
        """Kill a process by PID"""
        try:
            sig = signal.SIGKILL if force else signal.SIGTERM
            os.kill(pid, sig)
            
            # Wait a bit to see if process actually died
            time.sleep(0.5)
            
            # Check if process still exists
            try:
                os.kill(pid, 0)  # Signal 0 just checks if process exists
                return False  # Process still alive
            except OSError:
                return True  # Process is dead
                
        except OSError:
            # Process might already be dead
            return True
        except Exception as e:
            print(f"❌ Error killing process {pid}: {e}")
            return False
    
    def cleanup_port_conflicts(self) -> Dict:
        """Clean up processes using target ports"""
        print("🧹 Starting port conflict cleanup...")
        port_results = {}
        
        for port in self.target_ports:
            print(f"🔍 Checking port {port}...")
            processes = self.find_processes_by_port(port)
            
            if not processes:
                print(f"✅ Port {port} is free")
                port_results[port] = {'status': 'free', 'processes_killed': 0}
                continue
            
            print(f"❗ Found {len(processes)} processes on port {port}")
            killed_count = 0
            
            for process in processes:
                pid = process['pid']
                command = process.get('args', process.get('command', 'unknown'))
                
                print(f"   🎯 Killing PID {pid}: {command[:50]}...")
                
                # Try graceful kill first
                if self.kill_process(pid, force=False):
                    print(f"   ✅ Gracefully stopped PID {pid}")
                    killed_count += 1
                else:
                    # Force kill if graceful failed
                    time.sleep(1)
                    if self.kill_process(pid, force=True):
                        print(f"   ⚡ Force killed PID {pid}")
                        killed_count += 1
                    else:
                        print(f"   ❌ Failed to kill PID {pid}")
            
            port_results[port] = {
                'status': 'cleaned',
                'processes_found': len(processes),
                'processes_killed': killed_count,
                'processes': processes
            }
        
        return port_results
    
    def cleanup_process_patterns(self) -> Dict:
        """Clean up processes matching patterns"""
        print("\n🎯 Starting process pattern cleanup...")
        pattern_results = {}
        
        for pattern in self.process_patterns:
            print(f"🔍 Looking for pattern: {pattern}")
            processes = self.find_processes_by_pattern(pattern)
            
            if not processes:
                print(f"✅ No processes found for pattern: {pattern}")
                pattern_results[pattern] = {'status': 'none_found', 'processes_killed': 0}
                continue
            
            print(f"❗ Found {len(processes)} processes matching: {pattern}")
            killed_count = 0
            
            for process in processes:
                pid = process['pid']
                command = process.get('command', 'unknown')
                
                print(f"   🎯 Killing PID {pid}: {command[:50]}...")
                
                # Try graceful kill first
                if self.kill_process(pid, force=False):
                    print(f"   ✅ Gracefully stopped PID {pid}")
                    killed_count += 1
                else:
                    # Force kill if graceful failed  
                    time.sleep(1)
                    if self.kill_process(pid, force=True):
                        print(f"   ⚡ Force killed PID {pid}")
                        killed_count += 1
                    else:
                        print(f"   ❌ Failed to kill PID {pid}")
            
            pattern_results[pattern] = {
                'status': 'cleaned',
                'processes_found': len(processes),
                'processes_killed': killed_count,
                'processes': processes
            }
        
        return pattern_results
    
    def verify_cleanup(self) -> Dict:
        """Verify that cleanup was successful"""
        print("\n🔍 Verifying cleanup results...")
        verification = {
            'ports_free': {},
            'patterns_clear': {},
            'overall_clean': True
        }
        
        # Check ports
        for port in self.target_ports:
            processes = self.find_processes_by_port(port)
            is_free = len(processes) == 0
            verification['ports_free'][port] = is_free
            
            if not is_free:
                verification['overall_clean'] = False
                print(f"❌ Port {port} still has {len(processes)} processes")
            else:
                print(f"✅ Port {port} is clean")
        
        # Check patterns
        for pattern in self.process_patterns:
            processes = self.find_processes_by_pattern(pattern)
            is_clear = len(processes) == 0
            verification['patterns_clear'][pattern] = is_clear
            
            if not is_clear:
                verification['overall_clean'] = False
                print(f"❌ Pattern '{pattern}' still has {len(processes)} processes")
            else:
                print(f"✅ Pattern '{pattern}' is clean")
        
        return verification
    
    def run_full_cleanup(self) -> Dict:
        """Run complete cleanup process"""
        print("🚀 Starting AiCan Fly Local Development Cleanup")
        print("=" * 50)
        
        cleanup_start = datetime.now()
        
        # 1. Clean up port conflicts
        port_results = self.cleanup_port_conflicts()
        
        # 2. Clean up process patterns
        pattern_results = self.cleanup_process_patterns()
        
        # 3. Wait a moment for processes to fully terminate
        print("\n⏳ Waiting for processes to fully terminate...")
        time.sleep(2)
        
        # 4. Verify cleanup
        verification = self.verify_cleanup()
        
        cleanup_end = datetime.now()
        duration = (cleanup_end - cleanup_start).total_seconds()
        
        # Compile results
        total_processes_killed = sum(
            result.get('processes_killed', 0) 
            for result in {**port_results, **pattern_results}.values()
        )
        
        cleanup_summary = {
            'cleanup_timestamp': cleanup_start.isoformat(),
            'duration_seconds': round(duration, 2),
            'total_processes_killed': total_processes_killed,
            'port_results': port_results,
            'pattern_results': pattern_results,
            'verification': verification,
            'overall_success': verification['overall_clean'],
            'status': 'SUCCESS' if verification['overall_clean'] else 'PARTIAL'
        }
        
        print(f"\n📊 Cleanup Summary:")
        print(f"   Processes Killed: {total_processes_killed}")
        print(f"   Duration: {duration:.2f}s")
        print(f"   Overall Success: {cleanup_summary['overall_success']}")
        print(f"   Status: {cleanup_summary['status']}")
        
        if not verification['overall_clean']:
            print("\n⚠️  Some processes may still be running. Consider manual intervention.")
        
        return cleanup_summary
    
    def save_results(self, results: Dict, filename: str = None):
        """Save cleanup results to file"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"local_cleanup_{timestamp}.json"
        
        filepath = f"/Users/nguythe/AiCan_2.0/apps/aican-fly/.claude/s2/{filename}"
        
        with open(filepath, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"💾 Cleanup results saved to: {filepath}")
        return filepath

def main():
    """Main cleanup runner"""
    cleanup = LocalCleanup()
    results = cleanup.run_full_cleanup()
    cleanup.save_results(results)
    
    return results

if __name__ == "__main__":
    main()