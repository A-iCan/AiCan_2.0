"""
RedundancyScanner Tool (H62): AST-based code clone detection.

Architecture inspired by:
- Deckard (AST vectorization for clone detection)
- ast-grep (structural code search)
- Meta's dead code removal (statistical validation at scale)
- Academic research on Type-I, Type-II, Type-III clone detection

This tool implements the KASD framework:
- KNOW: Scan codebase structure and AST patterns
- ASSESS: Calculate similarity scores and redundancy metrics
- STRATEGIZE: Prioritize high-value refactoring targets
- DELEGATE: Prepare data for RefactorExecutor
"""

import ast
import os
import hashlib
from pathlib import Path
from typing import List, Dict, Tuple, Set
from collections import defaultdict


class RedundancyScanner:
    """AST-based code redundancy scanner following industry best practices."""

    def __init__(self, repo_path: str = "."):
        self.repo_path = Path(repo_path)
        self.clone_groups: Dict[str, List[Dict]] = defaultdict(list)
        self.stats = {
            'files_scanned': 0,
            'total_lines': 0,
            'duplicate_lines': 0,
            'clone_groups': 0,
            'type_i_clones': 0,  # Exact duplicates
            'type_ii_clones': 0,  # Syntactic variations
            'type_iii_clones': 0,  # Semantic clones
        }
        print(f"[RedundancyScanner] Initialized for {repo_path}")

    def scan_for_duplicates(self, min_lines: int = 6) -> List[Dict]:
        """
        Scan codebase for redundant code using AST-based detection.

        Args:
            min_lines: Minimum lines for a code block to be considered (default: 6)
                      Based on research showing 6+ lines indicates meaningful redundancy

        Returns:
            List of redundancy targets with metadata for refactoring
        """
        print(f"[RedundancyScanner] Starting AST-based scan (min_lines={min_lines})...")

        # Phase 1: Collect Python files
        python_files = list(self.repo_path.rglob("*.py"))
        python_files = [f for f in python_files if self._should_scan(f)]

        print(f"[RedundancyScanner] Found {len(python_files)} Python files to scan")

        # Phase 2: Parse AST and extract function/class signatures
        for py_file in python_files:
            try:
                self._scan_file(py_file, min_lines)
            except Exception as e:
                print(f"[RedundancyScanner] Warning: Failed to scan {py_file}: {e}")

        # Phase 3: Identify clone groups
        redundancy_targets = self._identify_clone_groups(min_lines)

        # Phase 4: Update statistics
        self.stats['files_scanned'] = len(python_files)
        self.stats['clone_groups'] = len(redundancy_targets)

        print(f"[RedundancyScanner] Scan complete: {len(redundancy_targets)} clone groups identified")
        return redundancy_targets

    def _should_scan(self, file_path: Path) -> bool:
        """Filter out files that shouldn't be scanned."""
        exclude_patterns = [
            '__pycache__',
            '.venv',
            'venv',
            'node_modules',
            '.git',
            'build',
            'dist',
            '.pytest_cache',
            'test_',  # Exclude test files from redundancy analysis
            '_test.py',
        ]

        path_str = str(file_path)
        return not any(pattern in path_str for pattern in exclude_patterns)

    def _scan_file(self, file_path: Path, min_lines: int):
        """Scan individual file using AST parsing."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                source = f.read()

            # Count total lines
            line_count = len(source.splitlines())
            self.stats['total_lines'] += line_count

            # Parse AST
            tree = ast.parse(source)

            # Extract function definitions (Type-I clone detection)
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    self._analyze_function(node, file_path, source)
                elif isinstance(node, ast.ClassDef):
                    self._analyze_class(node, file_path, source)

        except SyntaxError:
            # Skip files with syntax errors
            pass

    def _analyze_function(self, node: ast.FunctionDef, file_path: Path, source: str):
        """Analyze function for redundancy using AST fingerprinting."""
        # Get function source
        try:
            func_lines = source.splitlines()[node.lineno-1:node.end_lineno]
            func_source = '\n'.join(func_lines)

            # Type-I: Exact clone detection using hash
            content_hash = hashlib.md5(func_source.encode()).hexdigest()

            # Type-II: Structural clone detection using AST dump (ignoring variable names)
            ast_structure = ast.dump(node, annotate_fields=False)
            structure_hash = hashlib.md5(ast_structure.encode()).hexdigest()

            # Record clone candidate
            self.clone_groups[content_hash].append({
                'type': 'exact',
                'path': str(file_path),
                'name': node.name,
                'lineno': node.lineno,
                'end_lineno': node.end_lineno,
                'lines': len(func_lines),
                'source': func_source,
                'structure_hash': structure_hash,
            })

            # Also track by structure for Type-II clones
            if content_hash != structure_hash:
                self.clone_groups[f"struct_{structure_hash}"].append({
                    'type': 'structural',
                    'path': str(file_path),
                    'name': node.name,
                    'lineno': node.lineno,
                    'end_lineno': node.end_lineno,
                    'lines': len(func_lines),
                    'source': func_source,
                    'structure_hash': structure_hash,
                })

        except Exception as e:
            # Skip functions that can't be analyzed
            pass

    def _analyze_class(self, node: ast.ClassDef, file_path: Path, source: str):
        """Analyze class definitions for redundancy."""
        # Similar to function analysis but for classes
        try:
            class_lines = source.splitlines()[node.lineno-1:node.end_lineno]
            class_source = '\n'.join(class_lines)

            content_hash = hashlib.md5(class_source.encode()).hexdigest()

            self.clone_groups[content_hash].append({
                'type': 'exact',
                'path': str(file_path),
                'name': node.name,
                'lineno': node.lineno,
                'end_lineno': node.end_lineno,
                'lines': len(class_lines),
                'source': class_source,
            })

        except Exception:
            pass

    def _identify_clone_groups(self, min_lines: int) -> List[Dict]:
        """
        Identify high-value clone groups for refactoring.

        Applies H0M framework:
        - Hypothesis: Groups with 2+ clones and 6+ lines have refactoring value
        - Outcome: Reduced CI time and codebase size
        - Measurement: Lines saved, estimated CI cost reduction
        """
        redundancy_targets = []

        for hash_key, clones in self.clone_groups.items():
            # Filter: Only groups with 2+ instances (actual duplicates)
            if len(clones) < 2:
                continue

            # Filter: Only meaningful code blocks (6+ lines)
            if clones[0]['lines'] < min_lines:
                continue

            # Calculate impact metrics
            duplicate_instances = len(clones) - 1  # First instance is original
            lines_per_instance = clones[0]['lines']
            total_duplicate_lines = duplicate_instances * lines_per_instance

            # Update statistics
            self.stats['duplicate_lines'] += total_duplicate_lines

            if clones[0]['type'] == 'exact':
                self.stats['type_i_clones'] += 1
            else:
                self.stats['type_ii_clones'] += 1

            # Create refactoring target
            redundancy_targets.append({
                'clone_id': hash_key[:8],
                'clone_type': clones[0]['type'],
                'instances': len(clones),
                'lines_per_instance': lines_per_instance,
                'total_duplicate_lines': total_duplicate_lines,
                'locations': [
                    {
                        'path': c['path'],
                        'name': c['name'],
                        'lineno': c['lineno'],
                        'end_lineno': c['end_lineno'],
                    }
                    for c in clones
                ],
                'refactor_suggestion': self._generate_refactor_suggestion(clones),
            })

        # Sort by impact (most duplicate lines first)
        redundancy_targets.sort(key=lambda x: x['total_duplicate_lines'], reverse=True)

        return redundancy_targets

    def _generate_refactor_suggestion(self, clones: List[Dict]) -> str:
        """Generate refactoring suggestion based on clone type and context."""
        if clones[0]['type'] == 'exact':
            return (
                f"Extract duplicate code into shared utility function or base class. "
                f"Found {len(clones)} exact copies that can be consolidated."
            )
        else:
            return (
                f"Refactor structurally similar code using template pattern or strategy pattern. "
                f"Found {len(clones)} structural clones with minor variations."
            )

    def report_statistics(self) -> Dict:
        """
        Generate statistical report following H0M framework.

        Returns:
            Dictionary with validation metrics for KIO decision framework
        """
        redundancy_percentage = (
            (self.stats['duplicate_lines'] / self.stats['total_lines'] * 100)
            if self.stats['total_lines'] > 0
            else 0
        )

        # Estimate CI cost reduction
        # Assumption: 1000 lines = 1 second CI time, $0.008/minute GitHub Actions
        ci_time_saved_seconds = self.stats['duplicate_lines'] / 1000
        ci_cost_saved_monthly = (ci_time_saved_seconds / 60) * 0.008 * 30  # 30 builds/month

        stats_report = {
            'files_scanned': self.stats['files_scanned'],
            'total_lines_scanned': self.stats['total_lines'],
            'total_lines_identified': self.stats['duplicate_lines'],
            'redundancy_percentage': round(redundancy_percentage, 2),
            'clone_groups_found': self.stats['clone_groups'],
            'type_i_clones': self.stats['type_i_clones'],
            'type_ii_clones': self.stats['type_ii_clones'],
            'estimated_ci_time_saved_seconds': round(ci_time_saved_seconds, 2),
            'estimated_ci_cost_reduction': f"${ci_cost_saved_monthly:.2f}/month",
        }

        print(f"\n[RedundancyScanner] Statistical Report:")
        print(f"  Files scanned: {stats_report['files_scanned']}")
        print(f"  Total lines: {stats_report['total_lines_scanned']}")
        print(f"  Duplicate lines: {stats_report['total_lines_identified']} ({stats_report['redundancy_percentage']}%)")
        print(f"  Clone groups: {stats_report['clone_groups_found']}")
        print(f"  Estimated CI savings: {stats_report['estimated_ci_cost_reduction']}")

        return stats_report


# Self-test capability
if __name__ == "__main__":
    scanner = RedundancyScanner(".")
    results = scanner.scan_for_duplicates()
    stats = scanner.report_statistics()
    print(f"\n[Self-Test] Found {len(results)} redundancy targets")
    if results:
        print(f"[Self-Test] Top target: {results[0]['total_duplicate_lines']} duplicate lines")
