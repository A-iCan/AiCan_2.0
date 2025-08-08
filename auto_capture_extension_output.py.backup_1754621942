#!/usr/bin/env python3
"""
Automated VS Code Extension Output Capture System
Continuously monitors and captures VS Code OpenAI extension outputs
"""

import os
import json
import time
import subprocess
import threading
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional
import asyncio
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler


class ExtensionOutputWatcher(FileSystemEventHandler):
    """Watch for changes in VS Code extension output files"""
    
    def __init__(self, callback):
        self.callback = callback
        self.last_positions = {}
        
    def on_modified(self, event):
        if event.is_directory:
            return
            
        if 'openai' in event.src_path.lower() and event.src_path.endswith('.log'):
            self.process_log_update(event.src_path)
            
    def process_log_update(self, filepath):
        """Process updates to log files"""
        try:
            # Track position in file to read only new content
            last_pos = self.last_positions.get(filepath, 0)
            
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                f.seek(last_pos)
                new_content = f.read()
                new_pos = f.tell()
                
            if new_content:
                self.last_positions[filepath] = new_pos
                self.callback(filepath, new_content)
                
        except Exception as e:
            print(f"Error processing {filepath}: {e}")


class AutoCaptureSystem:
    """Automated extension output capture and processing"""
    
    def __init__(self):
        self.project_root = Path("/Users/nguythe/AiCan_2.0")
        self.capture_dir = self.project_root / "extension_outputs"
        self.capture_dir.mkdir(exist_ok=True)
        
        self.log_paths = [
            Path.home() / "Library" / "Application Support" / "Code" / "logs"
        ]
        
        self.observer = Observer()
        self.captures = []
        self.running = False
        
    def find_active_log_files(self) -> list:
        """Find currently active VS Code log files"""
        active_logs = []
        
        for base_path in self.log_paths:
            if not base_path.exists():
                continue
                
            # Find most recent session logs
            for log_file in base_path.rglob("*openai*.log"):
                if log_file.is_file():
                    # Check if file was modified recently (within last hour)
                    mtime = log_file.stat().st_mtime
                    if time.time() - mtime < 3600:
                        active_logs.append(log_file)
                        
        return active_logs
    
    def on_output_detected(self, filepath: str, content: str):
        """Handle detected output from extensions"""
        timestamp = datetime.now().isoformat()
        
        capture = {
            "timestamp": timestamp,
            "source": str(filepath),
            "content": content,
            "processed": False
        }
        
        # Parse content for specific patterns
        if "error" in content.lower():
            capture["type"] = "error"
            capture["priority"] = "high"
        elif "generated" in content.lower():
            capture["type"] = "generation"
            capture["priority"] = "normal"
        elif "complete" in content.lower():
            capture["type"] = "completion"
            capture["priority"] = "normal"
            
        self.captures.append(capture)
        
        # Save capture
        capture_file = self.capture_dir / f"capture_{timestamp.replace(':', '-')}.json"
        with open(capture_file, 'w') as f:
            json.dump(capture, f, indent=2)
            
        # Process capture
        self.process_capture(capture)
        
        return capture
    
    def process_capture(self, capture: Dict[str, Any]):
        """Process captured output and trigger appropriate actions"""
        print(f"\n📦 Captured {capture.get('type', 'output')} at {capture['timestamp']}")
        
        # Trigger workflows based on content type
        if capture.get("type") == "error":
            self.handle_error_output(capture)
        elif capture.get("type") == "generation":
            self.handle_generation_output(capture)
        elif capture.get("type") == "completion":
            self.handle_completion_output(capture)
            
    def handle_error_output(self, capture: Dict[str, Any]):
        """Handle error outputs from extensions"""
        print(f"❌ Error detected: Analyzing...")
        
        # Extract error details
        content = capture.get("content", "")
        
        if "OPENAI_API_KEY" in content:
            print("  → API key issue detected")
            self.fix_api_key_issue()
        elif "rate limit" in content.lower():
            print("  → Rate limit issue detected")
            self.handle_rate_limit()
        elif "timeout" in content.lower():
            print("  → Timeout issue detected")
            
    def handle_generation_output(self, capture: Dict[str, Any]):
        """Handle code generation outputs"""
        print(f"✨ Code generation detected: Processing...")
        
        # Could trigger code review, testing, etc.
        self.trigger_aican_workflow("code_review", capture)
        
    def handle_completion_output(self, capture: Dict[str, Any]):
        """Handle completion outputs"""
        print(f"✅ Completion detected: Saving...")
        
    def fix_api_key_issue(self):
        """Attempt to fix API key configuration issues"""
        print("🔧 Attempting to fix API key configuration...")
        
        # Export environment variable for current session
        env_file = self.project_root / ".env"
        if env_file.exists():
            with open(env_file, 'r') as f:
                for line in f:
                    if line.startswith("OPENAI_API_KEY="):
                        api_key = line.split("=", 1)[1].strip()
                        os.environ["OPENAI_API_KEY"] = api_key
                        print("  → API key exported to environment")
                        break
                        
    def handle_rate_limit(self):
        """Handle rate limit issues"""
        print("⏳ Rate limit detected: Implementing backoff...")
        time.sleep(5)  # Simple backoff
        
    def trigger_aican_workflow(self, workflow_type: str, data: Dict[str, Any]):
        """Trigger AiCan workflow based on captured output"""
        print(f"🔄 Triggering AiCan workflow: {workflow_type}")
        
        # Create workflow trigger file
        trigger_file = self.project_root / "workflow_triggers" / f"{workflow_type}_{datetime.now().isoformat()}.json"
        trigger_file.parent.mkdir(exist_ok=True)
        
        with open(trigger_file, 'w') as f:
            json.dump({
                "workflow": workflow_type,
                "trigger_data": data,
                "timestamp": datetime.now().isoformat()
            }, f, indent=2)
            
    def start_monitoring(self):
        """Start automated monitoring"""
        self.running = True
        
        print("🚀 Starting automated extension output capture...")
        
        # Find active log files
        active_logs = self.find_active_log_files()
        print(f"📁 Monitoring {len(active_logs)} active log files")
        
        # Set up file watchers
        handler = ExtensionOutputWatcher(self.on_output_detected)
        
        for log_file in active_logs:
            log_dir = log_file.parent
            if log_dir not in [p for p, _ in self.observer._watches.values()]:
                self.observer.schedule(handler, str(log_dir), recursive=False)
                print(f"  → Watching: {log_dir.name}")
                
        # Start observer
        self.observer.start()
        
        print("✅ Monitoring started. Press Ctrl+C to stop.")
        
        try:
            while self.running:
                time.sleep(1)
        except KeyboardInterrupt:
            self.stop_monitoring()
            
    def stop_monitoring(self):
        """Stop monitoring"""
        print("\n🛑 Stopping monitoring...")
        self.running = False
        self.observer.stop()
        self.observer.join()
        
        # Save summary
        self.save_summary()
        
    def save_summary(self):
        """Save capture summary"""
        summary = {
            "capture_count": len(self.captures),
            "start_time": self.captures[0]["timestamp"] if self.captures else None,
            "end_time": datetime.now().isoformat(),
            "captures_by_type": {}
        }
        
        for capture in self.captures:
            cap_type = capture.get("type", "unknown")
            summary["captures_by_type"][cap_type] = summary["captures_by_type"].get(cap_type, 0) + 1
            
        summary_file = self.capture_dir / f"summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(summary_file, 'w') as f:
            json.dump(summary, f, indent=2)
            
        print(f"\n📊 Summary saved to: {summary_file}")
        print(f"  Total captures: {summary['capture_count']}")
        for cap_type, count in summary["captures_by_type"].items():
            print(f"  - {cap_type}: {count}")


def main():
    """Main entry point"""
    # First, ensure watchdog is installed
    try:
        import watchdog
    except ImportError:
        print("📦 Installing watchdog for file monitoring...")
        subprocess.run(["pip3", "install", "watchdog"], check=True)
        import watchdog
        
    system = AutoCaptureSystem()
    
    print("=" * 50)
    print("🤖 VS Code Extension Auto-Capture System")
    print("=" * 50)
    
    # Fix any existing API key issues
    system.fix_api_key_issue()
    
    # Start monitoring
    system.start_monitoring()


if __name__ == "__main__":
    main()