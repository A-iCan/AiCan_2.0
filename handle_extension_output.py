#!/usr/bin/env python3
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
