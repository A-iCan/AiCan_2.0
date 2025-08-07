#!/usr/bin/env python3
"""
Deployment CLI - Command line interface for the deployment agent.
"""

import asyncio
import click
import json
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

# Import moved to avoid circular dependency

@click.group()
def cli():
    """Deployment Agent CLI"""
    pass

@cli.command()
@click.option('--project-path', default='/Users/nguythe/AiCan_2.0', help='Project path to deploy')
@click.option('--web/--no-web', default=True, help='Deploy web assets')
@click.option('--workflows/--no-workflows', default=True, help='Deploy workflows')
@click.option('--config', help='Custom deployment config file')
def deploy(project_path, web, workflows, config):
    """Deploy project to production"""
    
    async def run_deploy():
        from aican.agents.deployment_agent import DeploymentAgent
        agent = DeploymentAgent(config_path=config)
        
        deployment_request = {
            "deploy_web": web,
            "deploy_workflows": workflows,
            "project_path": project_path,
            "workflow_data": {
                "name": "aican_production_workflow",
                "nodes": [],
                "connections": {}
            }
        }
        
        try:
            results = await agent.deploy_all(deployment_request)
            click.echo(f"✅ Deployment completed successfully!")
            click.echo(f"📊 Results: {len(results)} deployments")
            
            for result in results:
                click.echo(f"  - {result.deployment_id}: {result.status}")
                if result.url:
                    click.echo(f"    URL: {result.url}")
                    
        except Exception as e:
            click.echo(f"❌ Deployment failed: {e}")
            sys.exit(1)
    
    asyncio.run(run_deploy())

@cli.command()
def simulate_rollback():
    """Simulate rollback procedures"""
    
    async def run_simulation():
        from aican.agents.deployment_agent import DeploymentAgent
        agent = DeploymentAgent()
        results = await agent.simulate_rollback()
        
        click.echo("🔄 Rollback Simulation Results:")
        for test in results["tests"]:
            status_icon = "✅" if test["status"] == "success" else "❌"
            click.echo(f"  {status_icon} {test['config']} ({test['type']}): {test['message']}")
    
    asyncio.run(run_simulation())

@cli.command()
def audit_logs():
    """Perform deployment log audit"""
    
    async def run_audit():
        from aican.agents.deployment_agent import DeploymentAgent
        agent = DeploymentAgent()
        results = await agent.audit_logs()
        
        click.echo("📋 Deployment Log Audit:")
        click.echo(f"  Total deployments: {results['total_deployments']}")
        click.echo(f"  Successful: {results['successful_deployments']}")
        click.echo(f"  Failed: {results['failed_deployments']}")
        click.echo(f"  Issues found: {len(results['issues'])}")
        
        if results['issues']:
            click.echo("\n🚨 Issues:")
            for issue in results['issues'][:5]:  # Show first 5 issues
                click.echo(f"  - {issue}")
    
    asyncio.run(run_audit())

@cli.command()
@click.option('--deployment-id', required=True, help='Deployment ID to rollback')
def rollback(deployment_id):
    """Rollback a specific deployment"""
    
    async def run_rollback():
        from aican.agents.deployment_agent import DeploymentAgent
        agent = DeploymentAgent()
        
        # Find deployment in history
        log_file = Path(agent.log_path) / f"deployment_{deployment_id}.json"
        
        if not log_file.exists():
            click.echo(f"❌ Deployment {deployment_id} not found")
            sys.exit(1)
            
        with open(log_file, 'r') as f:
            deployment_data = json.load(f)
            
        rollback_plan = deployment_data.get('rollback_plan', {})
        
        if not rollback_plan:
            click.echo(f"❌ No rollback plan found for {deployment_id}")
            sys.exit(1)
            
        try:
            await agent._execute_rollback(rollback_plan)
            click.echo(f"✅ Rollback completed for {deployment_id}")
            
        except Exception as e:
            click.echo(f"❌ Rollback failed: {e}")
            sys.exit(1)
    
    asyncio.run(run_rollback())

@cli.command()
def status():
    """Show deployment agent status"""
    
    from aican.agents.deployment_agent import DeploymentAgent
    agent = DeploymentAgent()
    
    click.echo("🚀 Deployment Agent Status:")
    click.echo(f"  Config file: {agent.config_path}")
    click.echo(f"  Log directory: {agent.log_path}")
    click.echo(f"  Configured targets: {len(agent.configs)}")
    
    for name, config in agent.configs.items():
        click.echo(f"    - {name} ({config.type}): {config.environment}")

if __name__ == "__main__":
    cli()
