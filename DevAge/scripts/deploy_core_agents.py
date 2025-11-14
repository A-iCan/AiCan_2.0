#!/usr/bin/env python3
"""
Deploy Core Subagents - [A]iCan Dev Scientific Method
User Override: Execute immediately
"""
import sys
import asyncio
from pathlib import Path

# Add worktree to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'worktrees' / 'V6-GTO-Validation'))

async def deploy_agents():
    """Deploy core agents"""
    print("=" * 70)
    print("DEPLOYING CORE SUBAGENTS")
    print("=" * 70)
    
    try:
        from aican.mlops.agent_deployer import MLOpsAgentDeployer, CoreSubagentDeployer
        
        deployer = MLOpsAgentDeployer()
        core = CoreSubagentDeployer(deployer)
        
        print("\n🚀 Starting deployment...")
        result = await core.deploy_core_subagents()
        
        print(f"\n✅ Deployment Complete!")
        if isinstance(result, dict):
            print(f"   Status: {result.get('status', 'SUCCESS')}")
            deployed = result.get('deployed_agents', [])
            if isinstance(deployed, list):
                print(f"   Deployed Agents: {len(deployed)}")
                for agent in deployed:
                    print(f"   - {agent}")
            elif isinstance(deployed, int):
                print(f"   Deployed Agents Count: {deployed}")
            else:
                print(f"   Deployed: {deployed}")
        else:
            print(f"   Result: {result}")
        
        return result
        
    except ImportError as e:
        print(f"\n❌ Import Error: {e}")
        print("   Trying alternative import paths...")
        
        # Try direct instantiation
        try:
            from aican.agents.bsx_agent import BSXAgent
            agent = BSXAgent()
            print(f"✅ BSXAgent instantiated: {agent.agent_id}")
        except Exception as e2:
            print(f"❌ BSXAgent failed: {e2}")
        
        return None
    except Exception as e:
        print(f"\n❌ Deployment Error: {type(e).__name__}: {str(e)[:200]}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == '__main__':
    result = asyncio.run(deploy_agents())
    if result:
        print("\n✅ Deployment complete!")
    else:
        print("\n⚠️  Deployment incomplete - check errors above")

