#!/usr/bin/env python3
"""
Priority SOLID Refactoring
Focuses on key files first to achieve 90% accuracy quickly
"""

import asyncio
import logging
from pathlib import Path
from solid_refactoring_agent import SOLIDRefactoringAgent


async def priority_solid_refactoring():
    """Run SOLID refactoring on priority files"""
    
    print("🎯 Priority SOLID Refactoring")
    print("=" * 40)
    
    agent = SOLIDRefactoringAgent()
    base_path = Path("/Users/nguythe/AiCan_2.0")
    
    # Priority files for SOLID refactoring
    priority_files = [
        "deploy_agents.py",
        "comprehensive_accuracy_test.py",
        "aican/agents/production_security_fixer.py",
        "aican/agents/production_code_agent.py",
        "aican/orchestrator/core.py",
        "solid_refactoring_agent.py",
        "test_accuracy_improver.py"
    ]
    
    # Convert to absolute paths
    absolute_files = []
    for file_path in priority_files:
        abs_path = base_path / file_path
        if abs_path.exists():
            absolute_files.append(str(abs_path))
            print(f"✓ Found: {file_path}")
        else:
            print(f"✗ Missing: {file_path}")
    
    print(f"\n📁 Processing {len(absolute_files)} priority files...")
    
    # Process files
    results = []
    for i, file_path in enumerate(absolute_files, 1):
        print(f"\n[{i}/{len(absolute_files)}] Processing: {Path(file_path).name}")
        
        try:
            result = await agent.refactor_file(file_path)
            results.append(result)
            
            print(f"  Quality Score: {result.quality_score:.1f}%")
            print(f"  Violations: {result.violations_found} found, {result.violations_fixed} fixed")
            
            if result.principles_applied:
                print(f"  Principles: {', '.join(result.principles_applied)}")
            
        except Exception as e:
            print(f"  ❌ Error: {e}")
    
    # Update dashboard
    await update_priority_dashboard(results)
    
    # Calculate overall score
    if results:
        avg_score = sum(r.quality_score for r in results) / len(results)
        total_violations = sum(r.violations_found for r in results)
        total_fixed = sum(r.violations_fixed for r in results)
        
        print(f"\n📊 Priority Refactoring Summary")
        print(f"  Average Quality Score: {avg_score:.1f}%")
        print(f"  Total Violations: {total_violations}")
        print(f"  Total Fixed: {total_fixed}")
        print(f"  Fix Rate: {(total_fixed/total_violations*100) if total_violations > 0 else 100:.1f}%")
    
    return results


async def update_priority_dashboard(results):
    """Update dashboard with priority results"""
    dashboard_file = Path("/Users/nguythe/AiCan_2.0/solid_refactor_dashboard.md")
    
    content = "# SOLID Refactor Progress Dashboard\n\n"
    content += "## Priority Files Refactoring\n\n"
    content += "| File | Status | Quality Score | Violations Found | Violations Fixed | Principles Applied | Notes |\n"
    content += "|------|--------|---------------|------------------|------------------|-------------------|-------|\n"
    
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
        
        # Get filename
        filename = Path(result.file_path).name
        
        # Format principles
        principles = ", ".join(result.principles_applied) if result.principles_applied else "None"
        
        # Notes
        notes = []
        if result.violations_remaining:
            notes.append(f"{len(result.violations_remaining)} remaining")
        if result.quality_score == 100:
            notes.append("Perfect score")
        
        notes_str = "; ".join(notes) if notes else "-"
        
        content += f"| `{filename}` | {status} | {result.quality_score:.1f}% | {result.violations_found} | {result.violations_fixed} | {principles} | {notes_str} |\n"
    
    # Add summary
    if results:
        avg_score = sum(r.quality_score for r in results) / len(results)
        total_violations = sum(r.violations_found for r in results)
        total_fixed = sum(r.violations_fixed for r in results)
        
        content += f"\n## Summary\n"
        content += f"- **Files Processed**: {len(results)}\n"
        content += f"- **Average Quality**: {avg_score:.1f}%\n"
        content += f"- **Total Violations**: {total_violations}\n"
        content += f"- **Total Fixed**: {total_fixed}\n"
        content += f"- **Fix Rate**: {(total_fixed/total_violations*100) if total_violations > 0 else 100:.1f}%\n"
    
    with open(dashboard_file, 'w') as f:
        f.write(content)
    
    print(f"📊 Dashboard updated: {dashboard_file}")


async def main():
    """Main execution"""
    logging.basicConfig(level=logging.INFO)
    
    try:
        results = await priority_solid_refactoring()
        print("\n✅ Priority SOLID refactoring completed!")
        
        # Check if we need to run accuracy test
        avg_score = sum(r.quality_score for r in results) / len(results) if results else 0
        if avg_score >= 70:
            print("\n🎯 Running accuracy test to verify improvements...")
            
            # Run accuracy test
            import subprocess
            result = subprocess.run(
                ["python3", "comprehensive_accuracy_test.py"],
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode == 0:
                print("✅ Accuracy test completed successfully!")
            else:
                print(f"⚠️ Accuracy test issues: {result.stderr}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        logging.exception("Priority refactoring failed")


if __name__ == "__main__":
    asyncio.run(main())
