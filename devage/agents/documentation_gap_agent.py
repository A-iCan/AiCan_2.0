#!/usr/bin/env python3
"""
Documentation Gap Analysis Agent - Phase 2 Deep Analysis Subagent #4

MISSION: Scan codebase for undocumented functions/classes, missing docstrings/type hints,
         outdated documentation, README gaps, and generate improvement recommendations

OUTPUT: Golden Signals heartbeats + prioritized gap analysis + coordination file recommendations

Protocol: H₀M + S²3G-ACKv1 + Google SRE Golden Signals
Interval: 10 minutes (600 seconds)
"""

import json
import time
import ast
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Any, Set, Tuple
from collections import defaultdict
import traceback
import re

# ============================================================================
# CONFIGURATION
# ============================================================================

BASE_DIR = Path.home() / "DevAge"
S23G_DIR = BASE_DIR / "s23g"
LOGS_DIR = S23G_DIR / "logs"
HEARTBEATS_DIR = S23G_DIR / "heartbeats"
COORDINATION_DIR = S23G_DIR / "coordination"
ANALYSIS_DIR = S23G_DIR / "analysis"

LOGS_DIR.mkdir(parents=True, exist_ok=True)
HEARTBEATS_DIR.mkdir(parents=True, exist_ok=True)
COORDINATION_DIR.mkdir(parents=True, exist_ok=True)
ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)

AGENT_NAME = "documentation_gap_agent"
LOG_FILE = LOGS_DIR / f"{AGENT_NAME}.log"
HEARTBEAT_FILE = HEARTBEATS_DIR / f"{AGENT_NAME}.json"
RESULTS_FILE = ANALYSIS_DIR / "documentation_gaps.json"
INTERVAL_SECONDS = 600  # 10 minutes

# Directories to scan (focus on s23g/)
SCAN_DIRS = [
    S23G_DIR / "agents",
    S23G_DIR / "tools",
    S23G_DIR / "analysis",
    S23G_DIR / "monitoring",
]

# File extensions to analyze
PYTHON_EXTENSIONS = {".py"}
DOC_EXTENSIONS = {".md", ".txt", ".rst"}

# ============================================================================
# LOGGING
# ============================================================================

def log(message: str, level: str = "INFO"):
    """Thread-safe logging with timestamp"""
    timestamp = datetime.now(timezone.utc).isoformat()
    log_entry = f"[{timestamp}] [{level}] {message}\n"

    try:
        with open(LOG_FILE, "a") as f:
            f.write(log_entry)
        print(log_entry.strip())
    except Exception as e:
        print(f"LOGGING ERROR: {e}")

# ============================================================================
# ATOMIC WRITES
# ============================================================================

def atomic_write(filepath: Path, data: Dict[str, Any]):
    """Write-then-rename for atomicity"""
    temp_path = filepath.with_suffix('.tmp')
    try:
        with open(temp_path, 'w') as f:
            json.dump(data, f, indent=2)
        temp_path.rename(filepath)
    except Exception as e:
        log(f"Atomic write failed for {filepath}: {e}", "ERROR")
        if temp_path.exists():
            temp_path.unlink()
        raise

# ============================================================================
# AST ANALYSIS FOR PYTHON FILES
# ============================================================================

class DocstringAnalyzer(ast.NodeVisitor):
    """AST visitor to analyze docstrings and type hints"""

    def __init__(self, filepath: str):
        self.filepath = filepath
        self.gaps = []
        self.stats = {
            "total_functions": 0,
            "functions_with_docstrings": 0,
            "total_classes": 0,
            "classes_with_docstrings": 0,
            "total_methods": 0,
            "methods_with_docstrings": 0,
            "functions_with_type_hints": 0,
            "methods_with_type_hints": 0,
        }

    def visit_FunctionDef(self, node: ast.FunctionDef):
        """Analyze function definitions"""
        is_method = isinstance(getattr(node, 'parent', None), ast.ClassDef)

        if is_method:
            self.stats["total_methods"] += 1
        else:
            self.stats["total_functions"] += 1

        # Check for docstring
        has_docstring = ast.get_docstring(node) is not None

        if has_docstring:
            if is_method:
                self.stats["methods_with_docstrings"] += 1
            else:
                self.stats["functions_with_docstrings"] += 1
        else:
            # Missing docstring gap
            self.gaps.append({
                "type": "MISSING_DOCSTRING",
                "severity": "MEDIUM" if node.name.startswith("_") else "HIGH",
                "location": f"{self.filepath}:{node.lineno}",
                "entity": "method" if is_method else "function",
                "name": node.name,
                "recommendation": f"Add docstring to {'method' if is_method else 'function'} '{node.name}'"
            })

        # Check for type hints
        has_return_annotation = node.returns is not None
        has_arg_annotations = any(arg.annotation for arg in node.args.args)

        if has_return_annotation and has_arg_annotations:
            if is_method:
                self.stats["methods_with_type_hints"] += 1
            else:
                self.stats["functions_with_type_hints"] += 1
        else:
            # Missing type hints gap
            missing_parts = []
            if not has_return_annotation and node.name != "__init__":
                missing_parts.append("return type")
            if not has_arg_annotations:
                missing_parts.append("argument types")

            if missing_parts:
                self.gaps.append({
                    "type": "MISSING_TYPE_HINTS",
                    "severity": "LOW" if node.name.startswith("_") else "MEDIUM",
                    "location": f"{self.filepath}:{node.lineno}",
                    "entity": "method" if is_method else "function",
                    "name": node.name,
                    "missing": missing_parts,
                    "recommendation": f"Add {', '.join(missing_parts)} to '{node.name}'"
                })

        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef):
        """Analyze class definitions"""
        self.stats["total_classes"] += 1

        # Check for docstring
        has_docstring = ast.get_docstring(node) is not None

        if has_docstring:
            self.stats["classes_with_docstrings"] += 1
        else:
            # Missing docstring gap
            self.gaps.append({
                "type": "MISSING_CLASS_DOCSTRING",
                "severity": "HIGH",
                "location": f"{self.filepath}:{node.lineno}",
                "entity": "class",
                "name": node.name,
                "recommendation": f"Add docstring to class '{node.name}'"
            })

        # Mark methods as children of this class
        for child in node.body:
            if isinstance(child, ast.FunctionDef):
                child.parent = node

        self.generic_visit(node)


def analyze_python_file(filepath: Path) -> Tuple[Dict[str, int], List[Dict[str, Any]]]:
    """Parse Python file and analyze documentation gaps"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            source = f.read()

        tree = ast.parse(source, filename=str(filepath))
        analyzer = DocstringAnalyzer(str(filepath))
        analyzer.visit(tree)

        return analyzer.stats, analyzer.gaps

    except SyntaxError as e:
        log(f"Syntax error in {filepath}: {e}", "WARNING")
        return {}, []
    except Exception as e:
        log(f"Error analyzing {filepath}: {e}", "WARNING")
        return {}, []


# ============================================================================
# README ANALYSIS
# ============================================================================

def analyze_readme_completeness(base_dir: Path) -> List[Dict[str, Any]]:
    """Check README.md for standard sections and completeness"""
    gaps = []

    readme_path = base_dir / "README.md"

    if not readme_path.exists():
        gaps.append({
            "type": "MISSING_README",
            "severity": "CRITICAL",
            "location": str(base_dir),
            "recommendation": "Create README.md with project overview, installation, usage, and examples"
        })
        return gaps

    # Read README content
    try:
        with open(readme_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Check for standard sections
        expected_sections = [
            ("Installation", r"##\s+Installation"),
            ("Usage", r"##\s+Usage"),
            ("Examples", r"##\s+Examples?"),
            ("API Reference", r"##\s+API\s+Reference"),
            ("Contributing", r"##\s+Contributing"),
            ("License", r"##\s+License"),
        ]

        for section_name, pattern in expected_sections:
            if not re.search(pattern, content, re.IGNORECASE):
                gaps.append({
                    "type": "MISSING_README_SECTION",
                    "severity": "MEDIUM",
                    "location": str(readme_path),
                    "section": section_name,
                    "recommendation": f"Add '{section_name}' section to README.md"
                })

        # Check for code examples
        has_code_blocks = "```" in content

        if not has_code_blocks:
            gaps.append({
                "type": "MISSING_CODE_EXAMPLES",
                "severity": "HIGH",
                "location": str(readme_path),
                "recommendation": "Add code examples to README.md using markdown code blocks"
            })

    except Exception as e:
        log(f"Error analyzing README: {e}", "WARNING")

    return gaps


# ============================================================================
# OUTDATED DOCUMENTATION DETECTION
# ============================================================================

def detect_outdated_documentation(scan_dirs: List[Path]) -> List[Dict[str, Any]]:
    """Detect potential code-docs mismatches by comparing modification times"""
    gaps = []

    for scan_dir in scan_dirs:
        if not scan_dir.exists():
            continue

        # Find all Python files
        py_files = list(scan_dir.rglob("*.py"))

        # Find all doc files
        doc_files = list(scan_dir.rglob("*.md")) + list(scan_dir.rglob("*.txt"))

        # Check if docs exist
        if py_files and not doc_files:
            gaps.append({
                "type": "NO_DOCUMENTATION_FILES",
                "severity": "HIGH",
                "location": str(scan_dir),
                "recommendation": f"Create documentation files (.md) for {len(py_files)} Python files in {scan_dir.name}"
            })
            continue

        # Compare modification times
        for doc_file in doc_files:
            doc_mtime = doc_file.stat().st_mtime

            # Find related Python files (same directory or subdirectories)
            related_py_files = [
                f for f in py_files
                if f.parent == doc_file.parent or str(f.parent).startswith(str(doc_file.parent))
            ]

            # Check if any Python file is newer than documentation
            for py_file in related_py_files:
                py_mtime = py_file.stat().st_mtime

                if py_mtime > doc_mtime:
                    age_days = (py_mtime - doc_mtime) / 86400

                    if age_days > 7:  # 1 week threshold
                        gaps.append({
                            "type": "OUTDATED_DOCUMENTATION",
                            "severity": "MEDIUM" if age_days < 30 else "HIGH",
                            "location": str(doc_file),
                            "code_file": str(py_file),
                            "age_days": round(age_days, 1),
                            "recommendation": f"Update {doc_file.name} (code modified {age_days:.0f} days after docs)"
                        })

    return gaps


# ============================================================================
# GAP PRIORITIZATION
# ============================================================================

def prioritize_gaps(all_gaps: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Rank gaps by severity and impact"""
    severity_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}

    sorted_gaps = sorted(all_gaps, key=lambda g: (
        severity_order.get(g.get("severity", "LOW"), 4),
        g.get("type", "")
    ))

    return sorted_gaps


# ============================================================================
# MAIN SCAN LOGIC
# ============================================================================

def scan_codebase() -> Dict[str, Any]:
    """Scan codebase for documentation gaps"""
    log("Starting codebase documentation scan")

    all_gaps = []
    aggregate_stats = defaultdict(int)

    # Scan Python files
    for scan_dir in SCAN_DIRS:
        if not scan_dir.exists():
            log(f"Scan directory does not exist: {scan_dir}", "WARNING")
            continue

        log(f"Scanning directory: {scan_dir}")

        for py_file in scan_dir.rglob("*.py"):
            stats, gaps = analyze_python_file(py_file)

            # Aggregate stats
            for key, value in stats.items():
                aggregate_stats[key] += value

            # Collect gaps
            all_gaps.extend(gaps)

    # Analyze README
    readme_gaps = analyze_readme_completeness(S23G_DIR)
    all_gaps.extend(readme_gaps)

    # Detect outdated documentation
    outdated_gaps = detect_outdated_documentation(SCAN_DIRS)
    all_gaps.extend(outdated_gaps)

    # Prioritize gaps
    prioritized_gaps = prioritize_gaps(all_gaps)

    # Calculate coverage percentages
    total_functions = aggregate_stats.get("total_functions", 0)
    total_classes = aggregate_stats.get("total_classes", 0)
    total_methods = aggregate_stats.get("total_methods", 0)

    docstring_coverage = 0
    type_hint_coverage = 0

    if (total_functions + total_methods) > 0:
        docstring_coverage = (
            (aggregate_stats.get("functions_with_docstrings", 0) +
             aggregate_stats.get("methods_with_docstrings", 0)) /
            (total_functions + total_methods)
        ) * 100

        type_hint_coverage = (
            (aggregate_stats.get("functions_with_type_hints", 0) +
             aggregate_stats.get("methods_with_type_hints", 0)) /
            (total_functions + total_methods)
        ) * 100

    class_docstring_coverage = 0
    if total_classes > 0:
        class_docstring_coverage = (
            aggregate_stats.get("classes_with_docstrings", 0) / total_classes
        ) * 100

    # Gap breakdown by severity
    gap_counts = defaultdict(int)
    for gap in prioritized_gaps:
        gap_counts[gap.get("severity", "UNKNOWN")] += 1

    results = {
        "scan_timestamp": datetime.now(timezone.utc).isoformat(),
        "directories_scanned": [str(d) for d in SCAN_DIRS if d.exists()],
        "statistics": {
            "total_functions": total_functions,
            "total_classes": total_classes,
            "total_methods": total_methods,
            "docstring_coverage_percent": round(docstring_coverage, 2),
            "class_docstring_coverage_percent": round(class_docstring_coverage, 2),
            "type_hint_coverage_percent": round(type_hint_coverage, 2),
        },
        "gap_summary": {
            "total_gaps": len(prioritized_gaps),
            "critical": gap_counts.get("CRITICAL", 0),
            "high": gap_counts.get("HIGH", 0),
            "medium": gap_counts.get("MEDIUM", 0),
            "low": gap_counts.get("LOW", 0),
        },
        "gaps": prioritized_gaps[:50],  # Top 50 gaps
    }

    log(f"Scan complete: {len(prioritized_gaps)} gaps found")
    log(f"Docstring coverage: {docstring_coverage:.1f}%")
    log(f"Type hint coverage: {type_hint_coverage:.1f}%")

    return results


# ============================================================================
# HEARTBEAT
# ============================================================================

def write_heartbeat(results: Dict[str, Any]):
    """Write Golden Signals heartbeat"""
    try:
        gap_summary = results.get("gap_summary", {})
        stats = results.get("statistics", {})

        heartbeat = {
            "agent": AGENT_NAME,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "status": "ACTIVE",
            "golden_signals": {
                "latency": {
                    "scan_interval_seconds": INTERVAL_SECONDS,
                },
                "traffic": {
                    "total_functions_scanned": stats.get("total_functions", 0),
                    "total_classes_scanned": stats.get("total_classes", 0),
                },
                "errors": {
                    "critical_gaps": gap_summary.get("critical", 0),
                    "high_gaps": gap_summary.get("high", 0),
                },
                "saturation": {
                    "docstring_coverage_percent": stats.get("docstring_coverage_percent", 0),
                    "type_hint_coverage_percent": stats.get("type_hint_coverage_percent", 0),
                },
            },
            "gap_summary": gap_summary,
            "coverage_metrics": stats,
        }

        atomic_write(HEARTBEAT_FILE, heartbeat)
        log("Heartbeat written")

    except Exception as e:
        log(f"Error writing heartbeat: {e}", "ERROR")


# ============================================================================
# COORDINATION FILE OUTPUT
# ============================================================================

def write_coordination_recommendations(results: Dict[str, Any]):
    """Write high-priority recommendations to coordination file"""
    gap_summary = results.get("gap_summary", {})
    gaps = results.get("gaps", [])

    # Only write coordination file if critical or high gaps exist
    critical_gaps = [g for g in gaps if g.get("severity") == "CRITICAL"]
    high_gaps = [g for g in gaps if g.get("severity") == "HIGH"]

    if not critical_gaps and not high_gaps:
        return

    try:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        coord_file = COORDINATION_DIR / f"DOCUMENTATION_GAPS_{timestamp}.json"

        top_recommendations = []

        # Add critical gaps
        for gap in critical_gaps[:5]:
            top_recommendations.append(gap.get("recommendation", "Unknown"))

        # Add high gaps
        for gap in high_gaps[:10]:
            top_recommendations.append(gap.get("recommendation", "Unknown"))

        data = {
            "schema": "v2",
            "task_id": f"doc_gaps_{timestamp}",
            "type": "RECOMMENDATION",
            "action": "REVIEW_DOCUMENTATION_GAPS",
            "priority": "P1_HIGH" if critical_gaps else "P2_MEDIUM",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "from": "DOCUMENTATION_GAP_AGENT",
            "to": "CD_EXECUTIVE",
            "payload": {
                "gap_summary": gap_summary,
                "top_recommendations": top_recommendations,
                "critical_count": len(critical_gaps),
                "high_count": len(high_gaps),
                "coverage_metrics": results.get("statistics", {}),
                "results_file": str(RESULTS_FILE),
            }
        }

        atomic_write(coord_file, data)
        log(f"Coordination file written: {coord_file.name}")

    except Exception as e:
        log(f"Error writing coordination recommendations: {e}", "ERROR")


# ============================================================================
# MAIN LOOP
# ============================================================================

def main():
    """Main agent loop"""
    log(f"🚀 {AGENT_NAME} starting (PID: {os.getpid()})")
    log(f"Interval: {INTERVAL_SECONDS}s ({INTERVAL_SECONDS // 60} minutes)")
    log(f"Log file: {LOG_FILE}")
    log(f"Heartbeat file: {HEARTBEAT_FILE}")
    log(f"Results file: {RESULTS_FILE}")

    cycle = 0

    try:
        while True:
            cycle += 1
            start_time = time.time()

            log(f"--- Cycle {cycle} starting ---")

            try:
                # Scan codebase
                results = scan_codebase()

                # Write results file
                atomic_write(RESULTS_FILE, results)

                # Write heartbeat
                write_heartbeat(results)

                # Write coordination file if critical/high gaps
                write_coordination_recommendations(results)

                log(f"Cycle {cycle} complete")

            except Exception as e:
                log(f"Error in cycle {cycle}: {e}", "ERROR")
                log(traceback.format_exc(), "ERROR")

            # Sleep until next interval
            elapsed = time.time() - start_time
            sleep_time = max(0, INTERVAL_SECONDS - elapsed)

            if sleep_time > 0:
                time.sleep(sleep_time)
            else:
                log(f"WARNING: Cycle {cycle} took {elapsed:.2f}s (exceeds {INTERVAL_SECONDS}s interval)", "WARNING")

    except KeyboardInterrupt:
        log(f"{AGENT_NAME} shutting down gracefully (KeyboardInterrupt)")
    except Exception as e:
        log(f"FATAL ERROR: {e}", "ERROR")
        log(traceback.format_exc(), "ERROR")
        sys.exit(1)


# ============================================================================
# ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    main()
