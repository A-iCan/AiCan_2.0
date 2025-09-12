#!/usr/bin/env python3
"""
Global Copy System - Multi-terminal response copying for DevAge
Extends copy functionality across all development terminals
"""
import os
import json
import time
import subprocess
from pathlib import Path
from typing import Dict, Optional, List
import threading
import signal
import sys

class GlobalCopySystem:
    """Manages copy functionality across multiple terminals"""
    
    def __init__(self):
        self.base_dir = Path.home() / ".devage"
        self.state_dir = self.base_dir / "state"
        self.logs_dir = self.base_dir / "logs"
        
        # Ensure directories exist
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        
        # File paths
        self.global_response_log = self.state_dir / "global_last_response.txt"
        self.terminal_registry = self.state_dir / "terminal_registry.json"
        self.copy_log = self.logs_dir / "global_copy_history.jsonl"
        
        # Terminal tracking
        self.terminal_id = self._get_terminal_id()
        self.running = False
        
    def _get_terminal_id(self) -> str:
        """Get unique terminal identifier"""
        try:
            # Use TTY as terminal identifier
            tty = subprocess.check_output(['tty'], text=True).strip()
            return f"term_{tty.replace('/', '_')}"
        except:
            # Fallback to PID-based identifier
            return f"term_pid_{os.getpid()}"
    
    def register_terminal(self):
        """Register this terminal in the global registry"""
        registry = self._load_terminal_registry()
        
        registry[self.terminal_id] = {
            "pid": os.getpid(),
            "start_time": time.time(),
            "last_activity": time.time(),
            "responses_captured": 0,
            "copy_requests": 0
        }
        
        self._save_terminal_registry(registry)
        print(f"Terminal registered: {self.terminal_id}")
    
    def _load_terminal_registry(self) -> Dict:
        """Load terminal registry"""
        if self.terminal_registry.exists():
            try:
                with open(self.terminal_registry, 'r') as f:
                    return json.load(f)
            except:
                pass
        return {}
    
    def _save_terminal_registry(self, registry: Dict):
        """Save terminal registry"""
        with open(self.terminal_registry, 'w') as f:
            json.dump(registry, f, indent=2)
    
    def capture_response(self, response: str, source_terminal: Optional[str] = None):
        """Capture response from any terminal for global access"""
        if source_terminal is None:
            source_terminal = self.terminal_id
            
        # Write to global response log
        with open(self.global_response_log, 'w') as f:
            f.write(response)
        
        # Update terminal registry
        registry = self._load_terminal_registry()
        if source_terminal in registry:
            registry[source_terminal]["last_activity"] = time.time()
            registry[source_terminal]["responses_captured"] += 1
            self._save_terminal_registry(registry)
        
        # Log the capture
        capture_entry = {
            "timestamp": time.time(),
            "source_terminal": source_terminal,
            "response_length": len(response),
            "action": "capture"
        }
        
        self._append_to_copy_log(capture_entry)
        print(f"Response captured from {source_terminal} ({len(response)} chars)")
    
    def copy_last_response(self) -> bool:
        """Copy last response to clipboard (from any terminal)"""
        if not self.global_response_log.exists():
            print("❌ No global response found to copy")
            return False
        
        try:
            # Read the last response
            with open(self.global_response_log, 'r') as f:
                response = f.read()
            
            if not response.strip():
                print("❌ Global response is empty")
                return False
            
            # Copy to clipboard
            subprocess.run(['pbcopy'], input=response, text=True, check=True)
            
            # Update stats
            registry = self._load_terminal_registry()
            if self.terminal_id in registry:
                registry[self.terminal_id]["copy_requests"] += 1
                registry[self.terminal_id]["last_activity"] = time.time()
                self._save_terminal_registry(registry)
            
            # Log the copy action
            copy_entry = {
                "timestamp": time.time(),
                "requesting_terminal": self.terminal_id,
                "response_length": len(response),
                "action": "copy"
            }
            
            self._append_to_copy_log(copy_entry)
            
            print(f"✅ Last response copied to clipboard ({len(response)} chars)")
            return True
            
        except Exception as e:
            print(f"❌ Copy failed: {e}")
            return False
    
    def _append_to_copy_log(self, entry: Dict):
        """Append entry to copy log"""
        with open(self.copy_log, 'a') as f:
            json.dump(entry, f)
            f.write('\n')
    
    def show_status(self):
        """Show status of all terminals and copy system"""
        registry = self._load_terminal_registry()
        
        print("🖥️  Global Copy System Status")
        print("=" * 40)
        
        if not registry:
            print("No terminals registered")
            return
        
        for term_id, info in registry.items():
            active = "🟢" if self._is_terminal_active(info["pid"]) else "🔴"
            last_activity = time.time() - info["last_activity"]
            
            print(f"{active} {term_id}")
            print(f"   PID: {info['pid']}")
            print(f"   Responses: {info['responses_captured']}")
            print(f"   Copy Requests: {info['copy_requests']}")
            print(f"   Last Activity: {last_activity:.1f}s ago")
            print()
        
        # Global response status
        if self.global_response_log.exists():
            response_size = self.global_response_log.stat().st_size
            response_time = self.global_response_log.stat().st_mtime
            age = time.time() - response_time
            
            print(f"📄 Global Response: {response_size} bytes ({age:.1f}s old)")
        else:
            print("📄 Global Response: None")
    
    def _is_terminal_active(self, pid: int) -> bool:
        """Check if terminal process is still active"""
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False
    
    def cleanup_inactive_terminals(self):
        """Remove inactive terminals from registry"""
        registry = self._load_terminal_registry()
        active_registry = {}
        
        for term_id, info in registry.items():
            if self._is_terminal_active(info["pid"]):
                active_registry[term_id] = info
            else:
                print(f"Removing inactive terminal: {term_id}")
        
        self._save_terminal_registry(active_registry)
        return len(registry) - len(active_registry)
    
    def start_monitoring(self):
        """Start background monitoring of the copy system"""
        self.running = True
        self.register_terminal()
        
        def signal_handler(signum, frame):
            self.running = False
            print(f"\nShutting down global copy system for {self.terminal_id}")
            sys.exit(0)
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        print(f"🚀 Global copy system started for {self.terminal_id}")
        print("Commands:")
        print("  copy - Copy last response from any terminal")
        print("  status - Show system status")
        print("  cleanup - Remove inactive terminals")
        
        # Main monitoring loop
        try:
            while self.running:
                time.sleep(10)  # Update activity every 10 seconds
                
                registry = self._load_terminal_registry()
                if self.terminal_id in registry:
                    registry[self.terminal_id]["last_activity"] = time.time()
                    self._save_terminal_registry(registry)
                
        except KeyboardInterrupt:
            self.running = False

def main():
    """Main function for command-line usage"""
    copy_system = GlobalCopySystem()
    
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "copy":
            copy_system.copy_last_response()
            
        elif command == "status":
            copy_system.show_status()
            
        elif command == "cleanup":
            removed = copy_system.cleanup_inactive_terminals()
            print(f"Removed {removed} inactive terminals")
            
        elif command == "capture" and len(sys.argv) > 2:
            # Capture response from stdin or file
            response = sys.argv[2] if sys.argv[2] != "-" else sys.stdin.read()
            copy_system.capture_response(response)
            
        elif command == "monitor":
            copy_system.start_monitoring()
            
        elif command == "register":
            copy_system.register_terminal()
            
        else:
            print("Usage: python3 global_copy_system.py {copy|status|cleanup|capture|monitor|register}")
            sys.exit(1)
    else:
        # Default action - copy if possible, otherwise show status
        if copy_system.global_response_log.exists():
            copy_system.copy_last_response()
        else:
            copy_system.show_status()

if __name__ == "__main__":
    main()