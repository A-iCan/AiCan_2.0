#!/usr/bin/env python3
"""Quick status check for the autonomous code improver"""

import asyncio
import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from aican.agents.tu_agent_supervisor import create_tu_agent_supervisor
from aican.agents.autonomous_code_improver import get_code_improver


async def check_status():
    """Check the current status of the code improver"""
    
    # Create Tu Agent
    tu_agent = create_tu_agent_supervisor()
    await tu_agent.initialize()
    
    # Get code improver
    improver = await get_code_improver(tu_agent)
    
    # Get status
    status = improver.get_status()
    
    print("🤖 Autonomous Code Improver Status")
    print("=" * 70)
    
    print(f"\n📊 Statistics:")
    stats = status['statistics']
    print(f"  Files analyzed: {stats['files_analyzed']}")
    print(f"  Improvements suggested: {stats['improvements_suggested']}")
    print(f"  Improvements applied: {stats['improvements_applied']}")
    print(f"  Quality score improvements: +{stats['quality_score_improvements']:.2f}")
    print(f"  Security issues fixed: {stats['security_issues_fixed']}")
    print(f"  Performance optimizations: {stats['performance_optimizations']}")
    
    print(f"\n📈 Code Quality Summary:")
    quality = status['code_quality_summary']
    if quality.get('total_files'):
        print(f"  Total files: {quality['total_files']}")
        print(f"  Average quality score: {quality['average_quality_score']:.2f}")
        print(f"  Average security score: {quality['average_security_score']:.2f}")
        print(f"  Files needing improvement: {quality['files_needing_improvement']}")
        print(f"  Critical issues: {quality['critical_issues']}")
    
    print(f"\n⚡ Active Tasks:")
    print(f"  In progress: {status['active_tasks']}")
    print(f"  Pending: {status['pending_tasks']}")
    print(f"  Completed: {status['completed_tasks']}")
    
    # Tu Agent metrics
    tu_metrics = tu_agent.get_approval_metrics()
    print(f"\n🤖 Tu Agent Metrics:")
    print(f"  Total requests: {tu_metrics['metrics']['total_requests']}")
    print(f"  Approved: {tu_metrics['metrics']['approved_requests']}")
    print(f"  Rejected: {tu_metrics['metrics']['rejected_requests']}")
    print(f"  Average response time: {tu_metrics['metrics']['average_response_time']:.2f}s")
    
    print(f"\n📝 Recent Improvements:")
    for imp in status['recent_improvements'][-5:]:
        print(f"  • {imp['file_path'].split('/')[-1]}: {imp['improvement_type']} "
              f"(score improvement target: {imp['target_score'] - imp['original_score']:.2f})")


if __name__ == "__main__":
    asyncio.run(check_status())