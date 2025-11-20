#!/usr/bin/env python3
"""
Adversarial Repository Analysis - Scientific Assessment
Authority: SOP v25.2 § 0.0 Anti-Hallucination Protocol
Purpose: Determine what to KEEP, INTEGRATE, or OMIT based on evidence
"""

import os
import subprocess
from pathlib import Path
from collections import defaultdict
from datetime import datetime
import json

class AdversarialAnalyzer:
    """Scientific repository analysis with NNP scoring"""

    def __init__(self, repo_path: str = "/Users/nguythe/AiCan_2.0"):
        self.repo_path = Path(repo_path)
        self.results = {
            "timestamp": datetime.now().isoformat(),
            "structure_vs_behavior": {},
            "file_proliferation": {},
            "process_verification": {},
            "nnp_scores": {},
            "recommendations": {
                "KEEP": [],
                "INTEGRATE": [],
                "OMIT": []
            }
        }

    def analyze_file_proliferation(self):
        """Count files by pattern to detect duplication"""
        patterns = {
            "deploy": "*deploy*.py",
            "orchestrator": "*orchestrat*.py",
            "agent": "*agent*.py",
            "test": "test_*.py",
            "status": "*status*.json",
            "deployment_results": "*deployment*.json"
        }

        counts = {}
        for name, pattern in patterns.items():
            files = list(self.repo_path.rglob(pattern))
            counts[name] = {
                "total": len(files),
                "empty": len([f for f in files if f.stat().st_size == 0]),
                "unique_names": len(set(f.name for f in files))
            }

        self.results["file_proliferation"] = counts
        return counts

    def analyze_structure_vs_behavior(self):
        """Critical test: Do files that exist actually DO anything?"""

        # Count total Python files
        all_py = list(self.repo_path.rglob("*.py"))
        total_files = len(all_py)

        # Count empty files
        empty_files = [f for f in all_py if f.stat().st_size == 0]

        # Count files with actual code (>100 lines, has functions/classes)
        substantial_files = []
        for f in all_py:
            if f.stat().st_size < 100:
                continue
            try:
                content = f.read_text(errors='ignore')
                if ('def ' in content or 'class ' in content) and len(content.split('\n')) > 50:
                    substantial_files.append(f)
            except:
                pass

        # Check actual running processes
        try:
            result = subprocess.run(
                ['ps', 'aux'],
                capture_output=True,
                text=True
            )
            python_procs = [line for line in result.stdout.split('\n')
                          if 'python' in line.lower() and 'grep' not in line]
            running_processes = len(python_procs)
        except:
            running_processes = 0

        self.results["structure_vs_behavior"] = {
            "total_python_files": total_files,
            "empty_files": len(empty_files),
            "substantial_files": len(substantial_files),
            "running_processes": running_processes,
            "structure_percent": 100.0,
            "behavior_percent": (running_processes / total_files * 100) if total_files > 0 else 0
        }

        return self.results["structure_vs_behavior"]

    def verify_claimed_deployments(self):
        """Adversarial check: Are 'deployed' systems actually running?"""

        # Find all deployment status files
        status_files = list(self.repo_path.rglob("*deployment*.json"))

        verified_deployments = {
            "total_status_files": len(status_files),
            "actual_running": 0,
            "claims_vs_reality": []
        }

        # Sample a few status files to check claims
        for status_file in status_files[:5]:  # Check first 5
            try:
                data = json.loads(status_file.read_text())

                # Look for common claim patterns
                deployed_count = 0
                if isinstance(data, dict):
                    # Count various claim patterns
                    if 'agents_deployed' in data:
                        deployed_count = data.get('agents_deployed', 0)
                    elif 'deployment_count' in data:
                        deployed_count = data.get('deployment_count', 0)

                    verified_deployments["claims_vs_reality"].append({
                        "file": status_file.name,
                        "claimed": deployed_count,
                        "verified": 0  # Would need ps aux check for each
                    })
            except:
                pass

        self.results["process_verification"] = verified_deployments
        return verified_deployments

    def calculate_nnp_scores(self):
        """Calculate NNP for major repository components"""

        structure = self.results.get("structure_vs_behavior", {})

        # Repository Overall NNP
        total_files = structure.get("total_python_files", 1)
        substantial = structure.get("substantial_files", 0)
        running = structure.get("running_processes", 0)

        # NNP = (Positive Evidence - Negative Evidence) / Total Evidence
        # Positive: Substantial files, running processes
        # Negative: Empty files, non-functional files

        positive = substantial * 0.3 + running * 10  # Weight running processes heavily
        negative = (total_files - substantial) * 0.1

        repo_nnp = (positive - negative) / total_files if total_files > 0 else 0
        repo_nnp = max(0, min(1, repo_nnp))  # Clamp to [0, 1]

        self.results["nnp_scores"] = {
            "repository_overall": {
                "nnp": round(repo_nnp, 3),
                "classification": self._classify_nnp(repo_nnp),
                "positive_evidence": round(positive, 2),
                "negative_evidence": round(negative, 2),
                "total_evidence": total_files
            }
        }

        return self.results["nnp_scores"]

    def _classify_nnp(self, score: float) -> str:
        """Classify NNP score into KEEP/INTEGRATE/OMIT"""
        if score >= 0.70:
            return "KEEP"
        elif score >= 0.40:
            return "INTEGRATE"
        else:
            return "OMIT"

    def generate_recommendations(self):
        """Generate actionable recommendations based on analysis"""

        proliferation = self.results.get("file_proliferation", {})
        structure = self.results.get("structure_vs_behavior", {})

        # OMIT: Empty files, massive duplication
        if structure.get("empty_files", 0) > 100:
            self.results["recommendations"]["OMIT"].append({
                "category": "Empty Files",
                "count": structure["empty_files"],
                "action": "Delete all 0-byte Python files",
                "command": "find /Users/nguythe/AiCan_2.0 -name '*.py' -size 0 -delete"
            })

        # OMIT: Excessive deployment scripts
        if proliferation.get("deploy", {}).get("total", 0) > 10:
            self.results["recommendations"]["OMIT"].append({
                "category": "Deployment Script Proliferation",
                "count": proliferation["deploy"]["total"],
                "action": f"Consolidate to 1-2 canonical deployment scripts",
                "rationale": f"{proliferation['deploy']['total']} deployment scripts is excessive"
            })

        # OMIT: Excessive orchestrators
        if proliferation.get("orchestrator", {}).get("total", 0) > 10:
            self.results["recommendations"]["OMIT"].append({
                "category": "Orchestrator Proliferation",
                "count": proliferation["orchestrator"]["total"],
                "action": "Consolidate to single orchestration system",
                "rationale": f"{proliferation['orchestrator']['total']} orchestrators compete, causing confusion"
            })

        # INTEGRATE: Status files (useful but need verification)
        if proliferation.get("status", {}).get("total", 0) > 50:
            self.results["recommendations"]["INTEGRATE"].append({
                "category": "Status Files",
                "count": proliferation["status"]["total"],
                "action": "Archive historical status files, keep only active deployments",
                "rationale": "Historical data valuable but needs pruning"
            })

        # KEEP: Substantial files with actual code
        self.results["recommendations"]["KEEP"].append({
            "category": "Substantial Python Files",
            "count": structure.get("substantial_files", 0),
            "action": "Preserve all files >50 lines with classes/functions",
            "rationale": "Core implementation code"
        })

        return self.results["recommendations"]

    def run_full_analysis(self):
        """Execute all analysis phases"""
        print("🔬 ADVERSARIAL REPOSITORY ANALYSIS")
        print("=" * 70)
        print(f"Timestamp: {self.results['timestamp']}")
        print()

        print("Phase 1: File Proliferation Analysis...")
        proliferation = self.analyze_file_proliferation()
        for name, data in proliferation.items():
            print(f"  {name}: {data['total']} total, {data['empty']} empty")
        print()

        print("Phase 2: Structure vs. Behavior...")
        structure = self.analyze_structure_vs_behavior()
        print(f"  Total Python files: {structure['total_python_files']}")
        print(f"  Substantial files: {structure['substantial_files']}")
        print(f"  Running processes: {structure['running_processes']}")
        print(f"  Behavior %: {structure['behavior_percent']:.2f}%")
        print()

        print("Phase 3: Deployment Verification...")
        verification = self.verify_claimed_deployments()
        print(f"  Status files: {verification['total_status_files']}")
        print()

        print("Phase 4: NNP Scoring...")
        nnp = self.calculate_nnp_scores()
        for component, score_data in nnp.items():
            print(f"  {component}: NNP={score_data['nnp']} ({score_data['classification']})")
        print()

        print("Phase 5: Recommendations...")
        recommendations = self.generate_recommendations()
        for classification, items in recommendations.items():
            print(f"\n  {classification} ({len(items)} recommendations):")
            for item in items[:3]:  # Show first 3
                print(f"    - {item['category']}: {item['action']}")

        # Save full report
        report_path = self.repo_path / "docs" / "ADVERSARIAL_REPO_ANALYSIS.json"
        report_path.parent.mkdir(exist_ok=True)
        report_path.write_text(json.dumps(self.results, indent=2))
        print(f"\n📊 Full report: {report_path}")

        return self.results

if __name__ == "__main__":
    analyzer = AdversarialAnalyzer()
    results = analyzer.run_full_analysis()
