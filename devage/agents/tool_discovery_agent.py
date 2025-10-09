#!/usr/bin/env python3
"""
Tool Discovery Agent - Phase 2 Deep Analysis Subagent #2
Autonomous scanner for tool capabilities, parameters, and usage recommendations
"""

import os
import sys
import time
import json
import re
import ast
from pathlib import Path
from datetime import datetime, timezone
from collections import defaultdict
import signal
import inspect

class ToolDiscoveryAgent:
    def __init__(self):
        self.root = Path.home() / 'DevAge' / 's23g'
        self.tools_dir = self.root / 'tools'
        self.analysis_dir = self.root / 'analysis'
        self.log_dir = self.root / 'logs'
        self.heartbeat_dir = self.root / 'heartbeats'

        # Create directories
        self.analysis_dir.mkdir(exist_ok=True)
        self.log_dir.mkdir(exist_ok=True)
        self.heartbeat_dir.mkdir(exist_ok=True)

        # Output files
        self.inventory_file = self.analysis_dir / 'tool_inventory.json'
        self.log_file = self.log_dir / 'tool_discovery_agent.log'
        self.heartbeat_file = self.heartbeat_dir / 'tool_discovery_agent.json'

        self.start_time = time.time()
        self.iterations = 0
        self.scan_interval = 300  # 5 minutes

        # Shutdown signal
        signal.signal(signal.SIGTERM, self._shutdown)
        signal.signal(signal.SIGINT, self._shutdown)

        self.log("Tool Discovery Agent initialized")

    def log(self, message):
        """Write to log file with timestamp"""
        timestamp = datetime.now(timezone.utc).isoformat()
        log_entry = f"[{timestamp}] {message}\n"
        with open(self.log_file, 'a') as f:
            f.write(log_entry)
        print(log_entry.strip())

    def _shutdown(self, signum, frame):
        """Graceful shutdown"""
        self.log(f"Shutdown signal received: {signum}")
        self.write_heartbeat(status="SHUTDOWN")
        sys.exit(0)

    def write_heartbeat(self, status="RUNNING"):
        """Write Golden Signals heartbeat"""
        uptime = time.time() - self.start_time
        heartbeat = {
            "agent": "tool_discovery_agent",
            "pid": os.getpid(),
            "status": status,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "uptime_seconds": uptime,
            "iterations": self.iterations,
            "golden_signals": {
                "latency_p95_ms": 0,  # Updated after scan
                "error_rate_percent": 0,
                "throughput_scans_per_min": (self.iterations / uptime * 60) if uptime > 0 else 0,
                "saturation_cpu_percent": 0
            }
        }

        with open(self.heartbeat_file, 'w') as f:
            json.dump(heartbeat, f, indent=2)

    def extract_function_signature(self, source_code, func_name):
        """Extract function signature and docstring using AST"""
        try:
            tree = ast.parse(source_code)
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef) and node.name == func_name:
                    # Get parameters
                    params = []
                    for arg in node.args.args:
                        params.append(arg.arg)

                    # Get docstring
                    docstring = ast.get_docstring(node) or "No documentation"

                    return {
                        "name": func_name,
                        "parameters": params,
                        "docstring": docstring.split('\n')[0]  # First line only
                    }
        except:
            pass
        return None

    def scan_tool_file(self, filepath):
        """Scan a single Python tool file for capabilities"""
        try:
            content = filepath.read_text()

            tool_info = {
                "path": str(filepath.relative_to(self.root)),
                "name": filepath.stem,
                "size_bytes": filepath.stat().st_size,
                "modified": datetime.fromtimestamp(filepath.stat().st_mtime).isoformat(),
                "functions": [],
                "classes": [],
                "imports": [],
                "category": self._categorize_tool(filepath.stem, content)
            }

            # Parse with AST
            try:
                tree = ast.parse(content)

                # Extract functions
                for node in ast.walk(tree):
                    if isinstance(node, ast.FunctionDef):
                        func_info = {
                            "name": node.name,
                            "parameters": [arg.arg for arg in node.args.args],
                            "docstring": ast.get_docstring(node) or "No documentation"
                        }
                        tool_info["functions"].append(func_info)

                    # Extract classes
                    elif isinstance(node, ast.ClassDef):
                        class_info = {
                            "name": node.name,
                            "methods": [m.name for m in node.body if isinstance(m, ast.FunctionDef)],
                            "docstring": ast.get_docstring(node) or "No documentation"
                        }
                        tool_info["classes"].append(class_info)

                    # Extract imports
                    elif isinstance(node, (ast.Import, ast.ImportFrom)):
                        if isinstance(node, ast.Import):
                            for alias in node.names:
                                tool_info["imports"].append(alias.name)
                        elif isinstance(node, ast.ImportFrom):
                            if node.module:
                                tool_info["imports"].append(node.module)

            except SyntaxError:
                tool_info["parse_error"] = "Syntax error in file"

            return tool_info

        except Exception as e:
            self.log(f"Error scanning {filepath}: {e}")
            return None

    def _categorize_tool(self, name, content):
        """Categorize tool by function"""
        categories = {
            "orchestration": ["orchestrat", "deploy", "launcher", "runner", "pipeline"],
            "safety": ["atomic", "safe", "guard", "validate", "repair", "fix"],
            "monitoring": ["monitor", "dashboard", "heartbeat", "metric", "status", "health"],
            "coordination": ["relay", "bridge", "dispatch", "coordination", "command"],
            "analysis": ["analyzer", "assessment", "audit", "scanner", "discovery"],
            "h0m": ["h0m", "outcome", "experiment", "hypothesis"],
            "taa": ["taa", "statistical", "validation"]
        }

        name_lower = name.lower()
        content_lower = content.lower()

        for category, keywords in categories.items():
            if any(kw in name_lower for kw in keywords):
                return category

        # Check content for hints
        for category, keywords in categories.items():
            if any(kw in content_lower for kw in keywords):
                return category

        return "utility"

    def scan_all_tools(self):
        """Scan all Python files in tools directory"""
        scan_start = time.time()
        self.log("Starting tool scan...")

        tool_files = list(self.tools_dir.glob('**/*.py'))
        inventory = {
            "scan_timestamp": datetime.now(timezone.utc).isoformat(),
            "total_files": len(tool_files),
            "tools": [],
            "categories": defaultdict(list),
            "recommendations": []
        }

        for tool_file in tool_files:
            tool_info = self.scan_tool_file(tool_file)
            if tool_info:
                inventory["tools"].append(tool_info)
                inventory["categories"][tool_info["category"]].append(tool_info["name"])

        # Generate recommendations
        inventory["recommendations"] = self._generate_recommendations(inventory)

        # Convert defaultdict to regular dict for JSON serialization
        inventory["categories"] = dict(inventory["categories"])

        # Write inventory
        with open(self.inventory_file, 'w') as f:
            json.dump(inventory, f, indent=2)

        scan_duration = (time.time() - scan_start) * 1000  # ms
        self.log(f"Scan complete: {len(tool_files)} files in {scan_duration:.1f}ms")

        return inventory, scan_duration

    def _generate_recommendations(self, inventory):
        """Generate usage recommendations based on tool analysis"""
        recommendations = []

        # Check for underutilized categories
        category_counts = {cat: len(tools) for cat, tools in inventory["categories"].items()}

        # Recommend safety tools
        if category_counts.get("safety", 0) < 5:
            recommendations.append({
                "type": "INCREASE_USAGE",
                "category": "safety",
                "reason": "Few safety tools - critical for protocol compliance",
                "suggestion": "Use atomic_json, safe_json_io, json_validator more frequently"
            })

        # Check for duplicate functionality
        tool_names = [t["name"] for t in inventory["tools"]]
        if len(tool_names) != len(set(tool_names)):
            recommendations.append({
                "type": "CONSOLIDATION",
                "category": "all",
                "reason": "Potential duplicate tools detected",
                "suggestion": "Review and consolidate similar tools"
            })

        # Check version compatibility
        versioned_tools = [t for t in inventory["tools"] if re.search(r'v\d+', t["name"])]
        if versioned_tools:
            recommendations.append({
                "type": "VERSION_CHECK",
                "category": "all",
                "reason": f"Found {len(versioned_tools)} versioned tools",
                "suggestion": "Verify latest versions in use"
            })

        # Recommend monitoring tools
        if category_counts.get("monitoring", 0) < 3:
            recommendations.append({
                "type": "INCREASE_MONITORING",
                "category": "monitoring",
                "reason": "Insufficient monitoring coverage",
                "suggestion": "Deploy more real-time monitoring agents"
            })

        return recommendations

    def run(self):
        """Main loop - scan every 5 minutes"""
        self.log(f"Starting main loop (interval: {self.scan_interval}s)")

        while True:
            try:
                self.iterations += 1

                # Perform scan
                inventory, scan_duration = self.scan_all_tools()

                # Update heartbeat with scan metrics
                self.write_heartbeat(status="RUNNING")

                self.log(f"Iteration {self.iterations}: Scanned {inventory['total_files']} tools, "
                        f"{len(inventory['recommendations'])} recommendations")

                # Sleep until next scan
                time.sleep(self.scan_interval)

            except Exception as e:
                self.log(f"Error in main loop: {e}")
                self.write_heartbeat(status="ERROR")
                time.sleep(60)  # Wait 1 minute on error

if __name__ == "__main__":
    agent = ToolDiscoveryAgent()
    agent.log(f"Tool Discovery Agent started (PID: {os.getpid()})")
    agent.run()
