#!/usr/bin/env python3
"""
Comprehensive SOLID Refactoring System
Systematically applies SOLID principles to entire codebase
"""

import asyncio
import logging
import json
import os
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any
from solid_refactoring_agent import SOLIDRefactoringAgent


class ComprehensiveSOLIDRefactorer:
    """
    Manages comprehensive SOLID refactoring across entire codebase
    """
    
    def __init__(self):
        self.agent = SOLIDRefactoringAgent()
        self.logger = logging.getLogger("ComprehensiveSOLIDRefactorer")
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.dashboard_file = self.base_path / "solid_refactor_dashboard.md"
        self.results_file = self.base_path / "solid_refactor_results.json"
    
    async def refactor_entire_codebase(self):
        """Refactor entire codebase for SOLID compliance"""
        self.logger.info("Starting comprehensive SOLID refactoring...")
        
        # Get all Python files
        python_files = self._get_all_python_files()
        self.logger.info(f"Found {len(python_files)} Python files to process")
        
        # Process files in batches to avoid overwhelming system
        batch_size = 10
        all_results = []
        
        for i in range(0, len(python_files), batch_size):
            batch = python_files[i:i + batch_size]
            self.logger.info(f"Processing batch {i//batch_size + 1}/{(len(python_files) + batch_size - 1)//batch_size}")
            
            batch_results = await self.agent.batch_refactor(batch)
            all_results.extend(batch_results)
            
            # Update dashboard after each batch
            await self._update_dashboard(all_results)
            
            # Save intermediate results
            await self._save_results(all_results)
            
            # Brief pause between batches
            await asyncio.sleep(1)
        
        # Generate final report
        report = self._generate_final_report(all_results)
        self.logger.info("SOLID refactoring complete!")
        
        return all_results, report
    
    def _get_all_python_files(self) -> List[str]:
        """Get all Python files in the repository"""
        python_files = []
        
        # Exclude certain directories
        excluded_dirs = {
            '__pycache__', '.git', '.venv', 'venv', 'env', 
            'node_modules', '.pytest_cache', 'build', 'dist'
        }
        
        for root, dirs, files in os.walk(self.base_path):
            # Remove excluded directories from traversal
            dirs[:] = [d for d in dirs if d not in excluded_dirs]
            
            for file in files:
                if file.endswith('.py'):
                    file_path = os.path.join(root, file)
                    python_files.append(file_path)
        
        return sorted(python_files)
    
    async def _update_dashboard(self, results: List[Any]):
        """Update the SOLID refactoring dashboard"""
        dashboard_content = "# SOLID Refactor Progress Dashboard\n\n"
        dashboard_content += "| File | Status | Quality Score | Violations Found | Violations Fixed | Principles Applied | Notes |\n"
        dashboard_content += "|------|--------|---------------|------------------|------------------|-------------------|-------|\n"
        
        for result in results:
            # Determine status
            if result.quality_score >= 90:
                status = "✅ Complete"
            elif result.quality_score >= 70:
                status = "⚠️ Partial"
            elif result.quality_score > 0:
                status = "🔄 In Progress"
            else:
                status = "❌ Failed"
            
            # Get relative path
            rel_path = os.path.relpath(result.file_path, self.base_path)
            
            # Format principles applied
            principles = ", ".join(result.principles_applied) if result.principles_applied else "None"
            
            # Create notes
            notes = []
            if result.violations_remaining:
                notes.append(f"{len(result.violations_remaining)} remaining")
            if result.quality_score == 100:
                notes.append("Perfect score")
            
            notes_str = "; ".join(notes) if notes else "-"
            
            dashboard_content += f"| `{rel_path}` | {status} | {result.quality_score:.1f}% | {result.violations_found} | {result.violations_fixed} | {principles} | {notes_str} |\n"
        
        # Add summary statistics
        total_files = len(results)
        avg_quality = sum(r.quality_score for r in results) / total_files if total_files > 0 else 0
        total_violations = sum(r.violations_found for r in results)
        total_fixed = sum(r.violations_fixed for r in results)
        
        dashboard_content += f"\n## Summary Statistics\n\n"
        dashboard_content += f"- **Total Files Processed**: {total_files}\n"
        dashboard_content += f"- **Average Quality Score**: {avg_quality:.1f}%\n"
        dashboard_content += f"- **Total Violations Found**: {total_violations}\n"
        dashboard_content += f"- **Total Violations Fixed**: {total_fixed}\n"
        dashboard_content += f"- **Fix Rate**: {(total_fixed/total_violations*100):.1f}% ({total_fixed}/{total_violations})\n"
        dashboard_content += f"- **Last Updated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        
        # Files by status
        complete_files = sum(1 for r in results if r.quality_score >= 90)
        partial_files = sum(1 for r in results if 70 <= r.quality_score < 90)
        in_progress_files = sum(1 for r in results if 0 < r.quality_score < 70)
        failed_files = sum(1 for r in results if r.quality_score == 0)
        
        dashboard_content += f"\n## Status Breakdown\n\n"
        dashboard_content += f"- ✅ **Complete** (≥90%): {complete_files} files\n"
        dashboard_content += f"- ⚠️ **Partial** (70-89%): {partial_files} files\n"
        dashboard_content += f"- 🔄 **In Progress** (1-69%): {in_progress_files} files\n"
        dashboard_content += f"- ❌ **Failed** (0%): {failed_files} files\n"
        
        # Principle breakdown
        principle_stats = {}
        for result in results:
            for principle in result.principles_applied:
                principle_stats[principle] = principle_stats.get(principle, 0) + 1
        
        if principle_stats:
            dashboard_content += f"\n## SOLID Principles Applied\n\n"
            for principle, count in sorted(principle_stats.items()):
                dashboard_content += f"- **{principle}**: {count} files\n"
        
        # Write dashboard
        with open(self.dashboard_file, 'w', encoding='utf-8') as f:
            f.write(dashboard_content)
        
        self.logger.info(f"Dashboard updated: {self.dashboard_file}")
    
    async def _save_results(self, results: List[Any]):
        """Save detailed results to JSON file"""
        results_data = {
            'timestamp': datetime.now().isoformat(),
            'total_files': len(results),
            'results': []
        }
        
        for result in results:
            result_data = {
                'file_path': result.file_path,
                'quality_score': result.quality_score,
                'violations_found': result.violations_found,
                'violations_fixed': result.violations_fixed,
                'principles_applied': result.principles_applied,
                'violations_remaining': [
                    {
                        'principle': v.principle,
                        'severity': v.severity,
                        'line_number': v.line_number,
                        'description': v.description,
                        'suggestion': v.suggestion
                    }
                    for v in result.violations_remaining
                ],
                'timestamp': result.timestamp.isoformat()
            }
            results_data['results'].append(result_data)
        
        with open(self.results_file, 'w', encoding='utf-8') as f:
            json.dump(results_data, f, indent=2)
        
        self.logger.info(f"Results saved: {self.results_file}")
    
    def _generate_final_report(self, results: List[Any]) -> str:
        """Generate final comprehensive report"""
        total_files = len(results)
        avg_quality = sum(r.quality_score for r in results) / total_files if total_files > 0 else 0
        total_violations = sum(r.violations_found for r in results)
        total_fixed = sum(r.violations_fixed for r in results)
        
        # Quality distribution
        perfect_files = sum(1 for r in results if r.quality_score == 100)
        excellent_files = sum(1 for r in results if 90 <= r.quality_score < 100)
        good_files = sum(1 for r in results if 70 <= r.quality_score < 90)
        needs_work = sum(1 for r in results if r.quality_score < 70)
        
        report = f"""
# SOLID Refactoring Final Report

## Executive Summary

The comprehensive SOLID refactoring process has been completed for the AiCan 2.0 codebase.

### Overall Statistics
- **Total Files Processed**: {total_files}
- **Average Quality Score**: {avg_quality:.1f}%
- **Total SOLID Violations Found**: {total_violations}
- **Total Violations Fixed**: {total_fixed}
- **Overall Fix Rate**: {(total_fixed/total_violations*100) if total_violations > 0 else 100:.1f}%

### Quality Distribution
- 🏆 **Perfect (100%)**: {perfect_files} files
- ✅ **Excellent (90-99%)**: {excellent_files} files  
- ⚠️ **Good (70-89%)**: {good_files} files
- 🔧 **Needs Work (<70%)**: {needs_work} files

### SOLID Principles Impact
"""
        
        # Principle breakdown
        principle_stats = {}
        for result in results:
            for principle in result.principles_applied:
                principle_stats[principle] = principle_stats.get(principle, 0) + 1
        
        if principle_stats:
            for principle, count in sorted(principle_stats.items()):
                percentage = (count / total_files) * 100
                report += f"- **{principle}**: Applied to {count} files ({percentage:.1f}%)\n"
        
        # Top issues remaining
        remaining_by_principle = {}
        for result in results:
            for violation in result.violations_remaining:
                key = violation.principle
                if key not in remaining_by_principle:
                    remaining_by_principle[key] = 0
                remaining_by_principle[key] += 1
        
        if remaining_by_principle:
            report += f"\n### Remaining Work by Principle\n"
            for principle, count in sorted(remaining_by_principle.items(), key=lambda x: x[1], reverse=True):
                report += f"- **{principle}**: {count} violations remaining\n"
        
        # Recommendations
        report += f"\n### Recommendations\n"
        
        if avg_quality >= 90:
            report += "🎉 **Excellent work!** The codebase shows strong SOLID compliance.\n"
        elif avg_quality >= 70:
            report += "✅ **Good progress!** Continue addressing remaining violations.\n"
        else:
            report += "⚠️ **More work needed.** Focus on high-impact violations first.\n"
        
        if needs_work > 0:
            report += f"- Priority: Address {needs_work} files with quality scores below 70%\n"
        
        if 'SRP' in remaining_by_principle and remaining_by_principle['SRP'] > 10:
            report += "- Focus on Single Responsibility Principle violations\n"
        
        if 'DIP' in remaining_by_principle and remaining_by_principle['DIP'] > 5:
            report += "- Implement dependency injection patterns\n"
        
        report += f"\n---\n*Report generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n"
        
        return report
    
    async def refactor_specific_files(self, file_patterns: List[str]):
        """Refactor specific files matching patterns"""
        all_files = self._get_all_python_files()
        
        # Filter files based on patterns
        filtered_files = []
        for pattern in file_patterns:
            matching_files = [f for f in all_files if pattern in f]
            filtered_files.extend(matching_files)
        
        # Remove duplicates
        filtered_files = list(set(filtered_files))
        
        self.logger.info(f"Processing {len(filtered_files)} files matching patterns: {file_patterns}")
        
        results = await self.agent.batch_refactor(filtered_files)
        await self._update_dashboard(results)
        await self._save_results(results)
        
        return results


async def main():
    """Main execution function"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    refactorer = ComprehensiveSOLIDRefactorer()
    
    print("🚀 Starting Comprehensive SOLID Refactoring")
    print("=" * 60)
    
    try:
        # Start comprehensive refactoring
        results, report = await refactorer.refactor_entire_codebase()
        
        print("\n✅ SOLID Refactoring Complete!")
        print("=" * 60)
        print(report)
        
        # Save final report
        report_file = Path("/Users/nguythe/AiCan_2.0/SOLID_REFACTORING_FINAL_REPORT.md")
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report)
        
        print(f"\n📄 Final report saved: {report_file}")
        print(f"📊 Dashboard updated: {refactorer.dashboard_file}")
        print(f"💾 Detailed results: {refactorer.results_file}")
        
    except Exception as e:
        print(f"\n❌ Error during refactoring: {e}")
        logging.exception("Refactoring failed")


if __name__ == "__main__":
    asyncio.run(main())
