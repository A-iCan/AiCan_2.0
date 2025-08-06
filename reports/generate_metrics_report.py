#!/usr/bin/env python3
"""
Generate Code Quality Metrics Report
Creates comprehensive reports from collected metrics
"""

import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path
import argparse

sys.path.append(str(Path(__file__).parent))

from aican.monitoring.metrics_collector import get_metrics_reporter


def generate_reports(output_format: str = "all"):
    """Generate metrics reports"""
    
    reporter = get_metrics_reporter()
    
    print("📊 Code Quality Metrics Report")
    print("=" * 70)
    print(f"Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Generate summary report
    summary = reporter.generate_summary_report()
    
    print("📈 System Summary:")
    print(f"  Total files monitored: {summary['total_files']}")
    print(f"  Average quality score: {summary['average_quality']:.2f}")
    print(f"  Average security score: {summary['average_security']:.2f}")
    print(f"  Average performance score: {summary['average_performance']:.2f}")
    print(f"  Total issues detected: {summary['total_issues']}")
    print(f"  Weekly improvements: {summary['weekly_improvements']}")
    print(f"  Average improvement per file: +{summary['average_improvement']:.2f}")
    print()
    
    # Quality trend
    if summary.get("quality_trend"):
        print("📊 Quality Trend (Past Week):")
        for item in summary["quality_trend"]:
            print(f"  {item['date']}: {item['score']:.2f}")
        print()
    
    # Top improved files
    if summary.get("top_improved_files"):
        print("🏆 Top Improved Files:")
        for i, file_info in enumerate(summary["top_improved_files"][:5], 1):
            print(f"  {i}. {file_info['file']}: +{file_info['improvement']:.2f} "
                  f"({file_info['count']} improvements)")
        print()
    
    # Language distribution
    if summary.get("language_distribution"):
        print("💻 Language Distribution:")
        for lang in summary["language_distribution"]:
            print(f"  {lang['language']}: {lang['files']} files "
                  f"(avg score: {lang['avg_score']:.2f})")
        print()
    
    # Generate outputs based on format
    if output_format in ["json", "all"]:
        # Save JSON report
        with open("metrics_report.json", "w") as f:
            json.dump(summary, f, indent=2)
        print("✅ JSON report saved to: metrics_report.json")
    
    if output_format in ["csv", "all"]:
        # Export to CSV
        reporter.export_to_csv("code_metrics.csv")
        print("✅ CSV data exported to: code_metrics.csv")
    
    if output_format in ["charts", "all"]:
        # Generate charts
        reporter.generate_charts("metrics_reports")
        print("✅ Charts saved to: metrics_reports/")
    
    print("\n🎉 Report generation complete!")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description="Generate code quality metrics report")
    parser.add_argument(
        "--format",
        choices=["json", "csv", "charts", "all"],
        default="all",
        help="Output format for the report"
    )
    parser.add_argument(
        "--file",
        help="Generate detailed report for a specific file"
    )
    
    args = parser.parse_args()
    
    if args.file:
        # Generate file-specific report
        reporter = get_metrics_reporter()
        file_report = reporter.generate_file_report(args.file)
        
        if "error" in file_report:
            print(f"❌ {file_report['error']}")
        else:
            print(f"\n📄 Report for: {file_report['file_path']}")
            print("=" * 70)
            
            metrics = file_report["current_metrics"]
            print(f"Overall Score: {metrics['overall_score']:.2f}")
            print(f"Security Score: {metrics['security_score']:.2f}")
            print(f"Performance Score: {metrics['performance_score']:.2f}")
            print(f"Documentation Score: {metrics['documentation_score']:.2f}")
            print(f"Complexity: {metrics['complexity']}")
            print(f"Lines of Code: {metrics['lines_of_code']}")
            print(f"\nImprovement over time: +{file_report['improvement_over_time']:.2f}")
            
            if file_report.get("recent_improvements"):
                print("\nRecent Improvements:")
                for imp in file_report["recent_improvements"][:5]:
                    print(f"  • {imp['type']}: {imp['before']:.2f} → {imp['after']:.2f}")
                    print(f"    {imp['description']}")
    else:
        # Generate system-wide report
        generate_reports(args.format)


if __name__ == "__main__":
    main()