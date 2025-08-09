#!/usr/bin/env python3
"""
Monitor and manage VS Code extension outputs for AiCan project
Helps capture and analyze outputs from VS Code OpenAI extensions
"""

import os
import json
import subprocess
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List


class VSCodeExtensionMonitor:
    """Monitor VS Code extension outputs and logs"""
    
    def __init__(self):
        self.project_root = Path("/Users/nguythe/AiCan_2.0")
        self.logs_dir = self.project_root / "logs" / "vscode_extensions"
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        
    def find_extension_logs(self) -> List[Path]:
        """Find VS Code extension log files"""
        log_paths = []
        
        # Common VS Code log locations
        vscode_paths = [
            Path.home() / "Library" / "Application Support" / "Code" / "logs",
            Path.home() / ".vscode" / "extensions",
            Path.home() / "Library" / "Logs" / "Code",
            self.project_root / ".vscode" / "logs"
        ]
        
        for path in vscode_paths:
            if path.exists():
                # Look for OpenAI-related logs
                for log_file in path.rglob("*openai*"):
                    if log_file.is_file():
                        log_paths.append(log_file)
                        
        return log_paths
    
    def capture_extension_output(self) -> Dict[str, str]:
        """Capture current VS Code extension outputs"""
        outputs = {}
        
        # Try to get extension host logs
        try:
            # Get VS Code process info
            result = subprocess.run(
                ["ps", "aux"],
                capture_output=True,
                text=True
            )
            
            if "Code Helper" in result.stdout:
                outputs["vscode_running"] = "Yes"
                
                # Try to capture extension host output
                ext_host_log = Path.home() / "Library" / "Application Support" / "Code" / "logs" / "exthost" / "exthost.log"
                if ext_host_log.exists():
                    with open(ext_host_log, 'r', encoding='utf-8', errors='ignore') as f:
                        # Get last 100 lines
                        lines = f.readlines()
                        outputs["extension_host"] = ''.join(lines[-100:])
            else:
                outputs["vscode_running"] = "No"
                
        except Exception as e:
            outputs["error"] = str(e)
            
        return outputs
    
    def monitor_openai_activity(self, duration: int = 60) -> List[Dict[str, Any]]:
        """Monitor OpenAI extension activity for specified duration"""
        activities = []
        start_time = time.time()
        
        print(f"🔍 Monitoring VS Code OpenAI extensions for {duration} seconds...")
        
        while time.time() - start_time < duration:
            activity = {
                "timestamp": datetime.now().isoformat(),
                "outputs": self.capture_extension_output(),
                "logs_found": [str(p) for p in self.find_extension_logs()]
            }
            activities.append(activity)
            
            # Check every 5 seconds
            time.sleep(5)
            print(".", end="", flush=True)
            
        print("\n✅ Monitoring complete")
        return activities
    
    def save_monitoring_report(self, activities: List[Dict[str, Any]]):
        """Save monitoring report to file"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = self.logs_dir / f"monitoring_report_{timestamp}.json"
        
        with open(report_file, 'w') as f:
            json.dump(activities, f, indent=2)
            
        print(f"📊 Report saved to: {report_file}")
        return report_file
    
    def create_extension_output_handler(self):
        """Create a handler for VS Code extension outputs"""
        handler_file = self.project_root / "handle_extension_output.py"
        
        handler_content = '''#!/usr/bin/env python3
"""
Handler for VS Code extension outputs
Processes and integrates extension outputs with AiCan workflows
"""

import sys
import json
from pathlib import Path
from datetime import datetime


class ExtensionOutputHandler:
    """Process VS Code extension outputs"""
    
    def __init__(self):
        self.output_dir = Path("/Users/nguythe/AiCan_2.0/extension_outputs")
        self.output_dir.mkdir(exist_ok=True)
        
    def process_openai_output(self, content: str, extension_name: str = "vscode-openai"):
        """Process output from OpenAI extension"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Parse the output
        processed = {
            "timestamp": timestamp,
            "extension": extension_name,
            "content": content,
            "processed": True
        }
        
        # Check for specific patterns
        if "error" in content.lower():
            processed["has_error"] = True
            
        if "generated" in content.lower():
            processed["type"] = "generation"
        elif "refactored" in content.lower():
            processed["type"] = "refactoring"
        elif "test" in content.lower():
            processed["type"] = "testing"
            
        # Save processed output
        output_file = self.output_dir / f"{extension_name}_{timestamp}.json"
        with open(output_file, 'w') as f:
            json.dump(processed, f, indent=2)
            
        print(f"✅ Processed output saved to: {output_file}")
        return processed
    
    def handle_stdin(self):
        """Handle input from stdin (for piping)"""
        content = sys.stdin.read()
        return self.process_openai_output(content)
    
    def integrate_with_aican(self, processed_output: dict):
        """Integrate processed output with AiCan workflows"""
        # This could trigger AiCan agents or workflows
        print(f"🔄 Integrating with AiCan workflow system...")
        
        if processed_output.get("type") == "generation":
            print("  → Triggering code review agent")
        elif processed_output.get("type") == "refactoring":
            print("  → Triggering test generation agent")
        elif processed_output.get("type") == "testing":
            print("  → Triggering deployment agent")
            
        return True


if __name__ == "__main__":
    handler = ExtensionOutputHandler()
    
    if len(sys.argv) > 1:
        # Process file argument
        with open(sys.argv[1], 'r') as f:
            content = f.read()
        processed = handler.process_openai_output(content, sys.argv[2] if len(sys.argv) > 2 else "vscode-openai")
    else:
        # Process stdin
        processed = handler.handle_stdin()
        
    handler.integrate_with_aican(processed)
'''
        
        with open(handler_file, 'w') as f:
            f.write(handler_content)
            
        # Make executable
        os.chmod(handler_file, 0o755)
        
        print(f"✅ Extension output handler created at: {handler_file}")
        return handler_file
    
    def setup_vscode_output_channel(self):
        """Setup VS Code output channel configuration"""
        config = {
            "openai.outputChannel": {
                "name": "AiCan-OpenAI",
                "appendLine": True,
                "clear": False,
                "show": True,
                "preserveFocus": False,
                "handler": str(self.project_root / "handle_extension_output.py")
            }
        }
        
        config_file = self.project_root / ".vscode" / "output_channels.json"
        with open(config_file, 'w') as f:
            json.dump(config, f, indent=2)
            
        print(f"✅ Output channel configuration saved to: {config_file}")
        return config_file


def main():
    """Main monitoring function"""
    monitor = VSCodeExtensionMonitor()
    
    print("🚀 VS Code Extension Monitor")
    print("=" * 50)
    
    # Find existing logs
    print("\n📁 Looking for extension logs...")
    logs = monitor.find_extension_logs()
    if logs:
        print(f"Found {len(logs)} log files:")
        for log in logs[:5]:  # Show first 5
            print(f"  - {log}")
    else:
        print("No extension logs found yet")
    
    # Capture current output
    print("\n📸 Capturing current extension output...")
    output = monitor.capture_extension_output()
    print(f"VS Code running: {output.get('vscode_running', 'Unknown')}")
    
    # Create output handler
    print("\n🔧 Creating output handler...")
    monitor.create_extension_output_handler()
    
    # Setup output channel
    print("\n⚙️  Setting up output channel...")
    monitor.setup_vscode_output_channel()
    
    # Optional: Monitor for a period
    response = input("\n📊 Would you like to monitor extensions for 30 seconds? (y/n): ")
    if response.lower() == 'y':
        activities = monitor.monitor_openai_activity(30)
        report = monitor.save_monitoring_report(activities)
        print(f"\n✅ Monitoring complete! Report saved to: {report}")
    
    print("\n" + "=" * 50)
    print("✅ VS Code Extension Monitor Setup Complete!")
    print("\nYou can now:")
    print("1. View extension outputs in VS Code Output panel")
    print("2. Process outputs with: python handle_extension_output.py")
    print("3. Monitor extensions with: python monitor_vscode_extensions.py")


if __name__ == "__main__":
    main()