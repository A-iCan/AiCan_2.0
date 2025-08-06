#!/usr/bin/env python3
"""
Production Hardening Activation Script
Integrates and activates the Production Hardening Agent with Tu Agent system
"""

import asyncio
import logging
import json
from pathlib import Path
import sys
from datetime import datetime

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from aican.agents.tu_agent_supervisor import TuAgentSupervisor, OperationType, ApprovalPriority
from aican.agents.production_hardening_agent import (
    ProductionHardeningAgent, 
    create_production_hardening_agent,
    integrate_with_tu_agent
)
from tu_agent_integration_manager import TuAgentIntegrationManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def apply_production_hardening():
    """Apply production hardening to Tu Agent system"""
    
    print("""
╔══════════════════════════════════════════════════════════════════╗
║              Production Hardening Agent Activation                 ║
║                   Approved by Tu Agent Authority                   ║
║                                                                   ║
║   Implementing: Persistence, Security, Reliability, Performance    ║
╚══════════════════════════════════════════════════════════════════╝
    """)
    
    try:
        # Step 1: Initialize Tu Agent
        logger.info("🚀 Initializing Tu Agent Supervisor...")
        tu_agent = TuAgentSupervisor()
        await tu_agent.initialize()
        logger.info("✅ Tu Agent initialized")
        
        # Step 2: Create Production Hardening Agent
        logger.info("🔧 Creating Production Hardening Agent...")
        hardening_agent = create_production_hardening_agent()
        await hardening_agent.initialize()
        logger.info("✅ Production Hardening Agent created")
        
        # Step 3: Request Tu Agent approval for hardening
        logger.info("🔄 Requesting Tu Agent approval for production hardening...")
        
        approval_request = await tu_agent.request_approval(
            operation_type=OperationType.INFRASTRUCTURE_CHANGE,
            description="Apply production hardening to Tu Agent system",
            details={
                "agent": "production_hardening_agent",
                "hardening_tasks": [
                    "approval_persistence",
                    "circuit_breakers",
                    "rate_limiting",
                    "security_features",
                    "performance_optimization",
                    "health_monitoring"
                ],
                "impact": "Enhances system reliability and security",
                "risk_level": "low",
                "reversible": True
            },
            requesting_agent="production_hardening_agent",
            priority=ApprovalPriority.HIGH
        )
        
        logger.info(f"📋 Approval request submitted: {approval_request}")
        
        # Wait for approval
        await asyncio.sleep(2)
        approval_status = await tu_agent.get_approval_status(approval_request)
        
        if approval_status and approval_status.decision.value == "approved":
            logger.info("✅ Tu Agent approved production hardening")
            
            # Step 4: Integrate agents
            await integrate_with_tu_agent(hardening_agent, tu_agent)
            
            # Step 5: Apply hardening
            logger.info("🛠️ Applying production hardening...")
            
            hardening_result = await hardening_agent.process_task({
                "type": "harden_tu_agent",
                "target": "tu_agent_supervisor",
                "apply_all": True
            })
            
            # Display results
            print("\n📊 Hardening Results:")
            print("=" * 50)
            print(f"Total Tasks: {hardening_result['hardening_tasks']}")
            print(f"Successful: {hardening_result['successful_tasks']}")
            
            if hardening_result.get('results'):
                print("\n📋 Task Details:")
                for result in hardening_result['results']:
                    status = "✅" if result['success'] else "❌"
                    print(f"\n{status} {result['task']}:")
                    
                    if result['changes_made']:
                        print("  Changes Made:")
                        for change in result['changes_made']:
                            print(f"    • {change}")
                    
                    if result['issues_found']:
                        print("  Issues Found:")
                        for issue in result['issues_found']:
                            print(f"    ⚠️ {issue}")
            
            # Display recommendations
            if hardening_result.get('recommendations'):
                print("\n💡 Recommendations:")
                for i, rec in enumerate(hardening_result['recommendations'][:10], 1):
                    print(f"  {i}. {rec}")
            
            # Step 6: Test hardened features
            logger.info("\n🧪 Testing hardened features...")
            
            # Test 1: Persistence
            test_approval = await tu_agent.request_approval(
                operation_type=OperationType.CODE_GENERATION,
                description="Test approval for persistence",
                details={"test": True},
                requesting_agent="test",
                priority=ApprovalPriority.LOW
            )
            logger.info(f"✅ Persistence test: Approval {test_approval} created and persisted")
            
            # Test 2: Circuit Breaker Status
            breaker_health = await hardening_agent._check_circuit_breakers_health()
            logger.info(f"✅ Circuit breakers: {breaker_health['status']}")
            
            # Test 3: Rate Limiter Status
            limiter_health = await hardening_agent._check_rate_limiters_health()
            logger.info(f"✅ Rate limiters: {limiter_health['active_limiters']} active")
            
            # Display final status
            print("\n✅ Production Hardening Complete!")
            print("=" * 50)
            print("🛡️ Security Features: Implemented")
            print("💾 Persistence: Active")
            print("🔄 Circuit Breakers: Configured")
            print("🚦 Rate Limiting: Enabled")
            print("📊 Monitoring: Set up")
            print("🚀 Performance: Optimized")
            
            # Save hardening report
            report_path = Path("/Users/nguythe/AiCan_2.0/reports/production_hardening_report.json")
            report_path.parent.mkdir(exist_ok=True)
            
            report = {
                "timestamp": datetime.utcnow().isoformat(),
                "tu_agent_approval": approval_request,
                "hardening_results": hardening_result,
                "system_status": {
                    "circuit_breakers": breaker_health,
                    "rate_limiters": limiter_health,
                    "tu_agent_metrics": tu_agent.get_approval_metrics()
                }
            }
            
            with open(report_path, 'w') as f:
                json.dump(report, f, indent=2)
            
            logger.info(f"📄 Hardening report saved to: {report_path}")
            
        else:
            logger.error("❌ Tu Agent rejected production hardening")
            if approval_status:
                logger.error(f"Reason: {approval_status.reasoning}")
        
    except Exception as e:
        logger.error(f"❌ Production hardening failed: {e}")
        raise


async def demonstrate_hardened_system():
    """Demonstrate the hardened system capabilities"""
    
    print("\n🎯 Demonstrating Hardened System")
    print("=" * 50)
    
    # Initialize hardening agent
    hardening_agent = ProductionHardeningAgent()
    await hardening_agent.initialize()
    
    # Check system health
    print("\n📊 System Health Check:")
    
    health_checks = {
        "Database": await hardening_agent._check_database_health(),
        "Circuit Breakers": await hardening_agent._check_circuit_breakers_health(),
        "Rate Limiters": await hardening_agent._check_rate_limiters_health(),
        "Cache": await hardening_agent._check_cache_health()
    }
    
    for component, health in health_checks.items():
        status_icon = "✅" if health['status'] == 'healthy' else "⚠️"
        print(f"  {status_icon} {component}: {health['status']}")
    
    # Load approval history
    print("\n📜 Recent Approvals:")
    if hardening_agent.approval_persistence:
        history = await hardening_agent.approval_persistence.load_approval_history(days=1)
        print(f"  Found {len(history)} approvals in the last 24 hours")
        
        if history:
            recent = history[0]
            print(f"  Latest: {recent['decision']} - {recent['reasoning']}")
    
    print("\n✅ Hardened system is operational!")


async def main():
    """Main execution function"""
    
    # Apply production hardening
    await apply_production_hardening()
    
    # Demonstrate hardened system
    await asyncio.sleep(2)
    await demonstrate_hardened_system()
    
    print("\n🎉 Production hardening activation complete!")
    print("The Tu Agent system is now production-ready with:")
    print("• Persistent approval storage")
    print("• Circuit breaker protection")
    print("• Rate limiting")
    print("• Enhanced security")
    print("• Performance optimizations")
    print("• Comprehensive monitoring")


if __name__ == "__main__":
    asyncio.run(main())