"""
Enhanced deployment utilities for Tu Agent.

This module provides comprehensive deployment functions with enhanced configuration,
monitoring, and error handling for production use.
"""

import asyncio
import json
from datetime import datetime
from typing import Dict, Any, Optional, List

from aican.state.models import create_initial_state

from .config import Config, TuAgentError, LoggerMixin
from .core import create_tu_agent


class TuDeploymentManager(LoggerMixin):
    """
    Advanced deployment manager for Tu Agent workflows.
    
    Provides enhanced deployment capabilities with monitoring,
    error recovery, and comprehensive reporting.
    """
    
    def __init__(self, default_config: Optional[Dict[str, Any]] = None):
        """
        Initialize deployment manager.
        
        Args:
            default_config: Default configuration for deployments
        """
        self.default_config = default_config or {}
        self.deployment_history: List[Dict[str, Any]] = []
        self.active_deployments: Dict[str, Dict[str, Any]] = {}
    
    async def deploy_workflow(self, 
                            task_description: str,
                            workflow_type: str = "auto",
                            config: Optional[Dict[str, Any]] = None,
                            deployment_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Deploy Tu workflow with comprehensive monitoring.
        
        Args:
            task_description: Description of the task to execute
            workflow_type: Type of workflow ("auto" for automatic detection)
            config: Optional configuration overrides
            deployment_id: Optional custom deployment ID
        
        Returns:
            Comprehensive deployment results
        """
        start_time = datetime.now()
        deployment_id = deployment_id or f"deploy_{int(start_time.timestamp())}"
        
        # Merge configurations
        merged_config = {**self.default_config, **(config or {})}
        
        # Track deployment
        deployment_info = {
            "deployment_id": deployment_id,
            "task_description": task_description,
            "workflow_type": workflow_type,
            "config": merged_config,
            "start_time": start_time,
            "status": "initializing"
        }
        self.active_deployments[deployment_id] = deployment_info
        
        try:
            self.logger.info(f"Starting deployment {deployment_id}: {task_description[:100]}...")
            
            # Create Tu Agent with configuration
            tu = create_tu_agent(custom_config=merged_config)
            
            # Create enhanced state
            initial_state = create_initial_state(deployment_id, task_description)
            
            # Execute workflow with timeout
            deployment_info["status"] = "executing"
            result = await asyncio.wait_for(
                tu.execute(initial_state),
                timeout=merged_config.get("timeout", Config.MAX_WORKFLOW_TIMEOUT)
            )
            
            # Calculate execution metrics
            execution_time = (datetime.now() - start_time).total_seconds()
            deployment_info["end_time"] = datetime.now()
            deployment_info["execution_time"] = execution_time
            deployment_info["status"] = "completed" if result["success"] else "failed"
            
            # Get comprehensive status
            comprehensive_status = await tu.get_comprehensive_status()
            
            # Build deployment result
            deployment_result = {
                "deployment_status": "success" if result["success"] else "partial",
                "deployment_id": deployment_id,
                "workflow_results": result,
                "tu_agent_version": "2.0_modular",
                "execution_time": execution_time,
                "configuration_used": merged_config,
                "modular_features": [
                    "Modular architecture",
                    "Enhanced error handling",
                    "Secure credential management",
                    "Intelligent caching",
                    "Performance optimization",
                    "Rate limiting",
                    "Input validation", 
                    "Real-time monitoring",
                    "Notion real-time sync",
                    "N8N workflow automation",
                    "Multi-agent orchestration"
                ],
                "performance_metrics": comprehensive_status,
                "deployment_info": deployment_info
            }
            
            self.logger.info(f"Deployment {deployment_id} completed successfully in {execution_time:.2f}s")
            return deployment_result
            
        except asyncio.TimeoutError:
            deployment_info["status"] = "timeout"
            deployment_info["end_time"] = datetime.now()
            deployment_info["execution_time"] = (datetime.now() - start_time).total_seconds()
            
            result = {
                "deployment_status": "timeout",
                "deployment_id": deployment_id,
                "error": "Workflow execution timed out",
                "execution_time": deployment_info["execution_time"],
                "deployment_info": deployment_info
            }
            
            self.logger.error(f"Deployment {deployment_id} timed out")
            return result
            
        except Exception as e:
            deployment_info["status"] = "error"
            deployment_info["end_time"] = datetime.now()
            deployment_info["execution_time"] = (datetime.now() - start_time).total_seconds()
            deployment_info["error"] = str(e)
            
            result = {
                "deployment_status": "error",
                "deployment_id": deployment_id,
                "error": str(e),
                "error_type": type(e).__name__,
                "execution_time": deployment_info["execution_time"],
                "deployment_info": deployment_info
            }
            
            self.logger.error(f"Deployment {deployment_id} failed: {e}")
            return result
            
        finally:
            # Move to history
            if deployment_id in self.active_deployments:
                self.deployment_history.append(self.active_deployments.pop(deployment_id))
    
    def get_deployment_status(self, deployment_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a specific deployment."""
        # Check active deployments
        if deployment_id in self.active_deployments:
            return self.active_deployments[deployment_id]
        
        # Check history
        for deployment in self.deployment_history:
            if deployment["deployment_id"] == deployment_id:
                return deployment
        
        return None
    
    def get_deployment_summary(self) -> Dict[str, Any]:
        """Get summary of all deployments."""
        total_deployments = len(self.deployment_history) + len(self.active_deployments)
        successful_deployments = len([d for d in self.deployment_history if d.get("status") == "completed"])
        
        return {
            "total_deployments": total_deployments,
            "successful_deployments": successful_deployments,
            "failed_deployments": len([d for d in self.deployment_history if d.get("status") == "failed"]),
            "active_deployments": len(self.active_deployments),
            "success_rate": successful_deployments / max(1, total_deployments),
            "average_execution_time": sum(d.get("execution_time", 0) for d in self.deployment_history) / max(1, len(self.deployment_history)),
            "last_deployment": self.deployment_history[-1] if self.deployment_history else None
        }


# Global deployment manager instance
_deployment_manager = TuDeploymentManager()


# Convenience functions for backward compatibility and ease of use
async def deploy_tu_workflow(task_description: str,
                           workflow_type: str = "auto", 
                           config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Deploy Tu workflow with enhanced configuration and monitoring.
    
    This is the main entry point for Tu Agent workflow deployment,
    providing comprehensive error handling and performance monitoring.
    
    Args:
        task_description: Description of the task to execute
        workflow_type: Type of workflow ("auto" for automatic detection)
        config: Optional configuration overrides
    
    Returns:
        Comprehensive deployment results
    """
    return await _deployment_manager.deploy_workflow(
        task_description=task_description,
        workflow_type=workflow_type,
        config=config
    )


def get_deployment_manager() -> TuDeploymentManager:
    """
    Get the global deployment manager instance.
    
    Returns:
        Global deployment manager
    """
    return _deployment_manager


async def quick_deploy(task: str, **kwargs) -> Dict[str, Any]:
    """
    Quick deployment function for simple use cases.
    
    Args:
        task: Task description
        **kwargs: Additional configuration options
    
    Returns:
        Deployment results
    """
    return await deploy_tu_workflow(task, config=kwargs if kwargs else None)


# Example usage and testing function
async def main():
    """Example deployment with comprehensive monitoring."""
    try:
        result = await deploy_tu_workflow(
            "Deploy comprehensive development workflow with enhanced Notion integration",
            "comprehensive"
        )
        print(json.dumps(result, indent=2, default=str))
    except Exception as e:
        print(f"Deployment failed: {e}")


if __name__ == "__main__":
    asyncio.run(main())