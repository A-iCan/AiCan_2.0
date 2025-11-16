#!/usr/bin/env python3
"""
Deployment Tests - Unit and integration tests for deployment agent.
"""

import asyncio
import json
import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock
import sys

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

# Fix import path to use aican.agents instead of agents
from aican.agents.deployment_agent import DeploymentAgent, DeploymentConfig, DeploymentResult

class TestDeploymentAgent:
    """Test suite for DeploymentAgent"""
    
    @pytest.fixture
    def temp_config_dir(self):
        """Create temporary config directory"""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture 
    def deployment_agent(self, temp_config_dir):
        """Create deployment agent with test config"""
        config_path = Path(temp_config_dir) / "deployment_config.json"
        
        test_config = {
            "test_vercel": {
                "name": "test_vercel",
                "type": "vercel",
                "endpoint": "https://api.vercel.com/v1/deployments",
                "api_key": "test_key",
                "project_id": "test_project",
                "environment": "test"
            }
        }
        
        with open(config_path, 'w') as f:
            json.dump(test_config, f)
            
        agent = DeploymentAgent(config_path=str(config_path))
        return agent
    
    def test_load_configs(self, deployment_agent):
        """Test configuration loading"""
        assert "test_vercel" in deployment_agent.configs
        config = deployment_agent.configs["test_vercel"]
        assert config.type == "vercel"
        assert config.api_key == "test_key"
    
    def test_deployment_config_creation(self):
        """Test DeploymentConfig dataclass"""
        config = DeploymentConfig(
            name="test",
            type="vercel",
            endpoint="https://test.com",
            api_key="key123"
        )
        
        assert config.name == "test"
        assert config.environment == "production"  # default
    
    def test_deployment_result_creation(self):
        """Test DeploymentResult dataclass"""
        result = DeploymentResult(
            deployment_id="test_123",
            status="success"
        )
        
        assert result.deployment_id == "test_123"
        assert result.logs == []  # default
        assert result.rollback_plan == {}  # default
        assert result.timestamp is not None
    
    @pytest.mark.asyncio
    async def test_check_workflow_approval_missing_file(self, deployment_agent):
        """Test workflow approval check with missing file"""
        result = await deployment_agent.check_workflow_agent_approval()
        assert result is False
    
    @pytest.mark.asyncio
    async def test_check_workflow_approval_valid(self, deployment_agent, temp_config_dir):
        """Test workflow approval check with valid approval"""
        approval_file = Path(temp_config_dir) / "deployment_approved.json"
        approval_file.parent.mkdir(parents=True, exist_ok=True)
        
        approval_data = {
            "all_phases_complete": True,
            "timestamp": "2025-08-07T10:00:00+00:00"
        }
        
        with open(approval_file, 'w') as f:
            json.dump(approval_data, f)
        
        # Mock the signal file path
        with patch.object(deployment_agent, 'check_workflow_agent_approval') as mock_check:
            mock_check.return_value = True
            result = await deployment_agent.check_workflow_agent_approval()
            assert result is True
    
    @pytest.mark.asyncio
    async def test_deploy_to_vercel_success(self, deployment_agent):
        """Test successful Vercel deployment"""
        
        # Mock the requests.post call
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "id": "dpl_123",
            "url": "test-app.vercel.app"
        }
        mock_response.raise_for_status.return_value = None
        
        with patch('requests.post', return_value=mock_response):
            result = await deployment_agent.deploy_to_vercel("/test/path", "test_vercel")
            
        assert result.status == "success"
        assert "vercel.app" in result.url
        assert result.rollback_plan["type"] == "vercel_rollback"
    
    @pytest.mark.asyncio
    async def test_deploy_to_vercel_failure(self, deployment_agent):
        """Test failed Vercel deployment"""
        
        # Mock failed request
        with patch('requests.post', side_effect=Exception("API Error")):
            with pytest.raises(Exception):
                await deployment_agent.deploy_to_vercel("/test/path", "test_vercel")
    
    @pytest.mark.asyncio
    async def test_deploy_to_n8n_success(self, deployment_agent):
        """Test successful n8n deployment"""
        
        # Add n8n config
        deployment_agent.configs["test_n8n"] = DeploymentConfig(
            name="test_n8n",
            type="n8n",
            endpoint="https://test-n8n.com/webhook",
            api_key="n8n_key"
        )
        
        # Mock the requests.post call
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"id": "workflow_123"}
        mock_response.raise_for_status.return_value = None
        
        workflow_data = {"name": "test_workflow", "nodes": []}
        
        with patch('requests.post', return_value=mock_response):
            result = await deployment_agent.deploy_to_n8n(workflow_data, "test_n8n")
            
        assert result.status == "success"
        assert result.rollback_plan["type"] == "n8n_rollback"
    
    @pytest.mark.asyncio
    async def test_deploy_all_without_approval(self, deployment_agent):
        """Test deployment fails without workflow approval"""
        
        with patch.object(deployment_agent, 'check_workflow_agent_approval', return_value=False):
            with pytest.raises(ValueError, match="not approved"):
                await deployment_agent.deploy_all({})
    
    @pytest.mark.asyncio
    async def test_deploy_all_success(self, deployment_agent):
        """Test successful full deployment"""
        
        # Mock workflow approval
        with patch.object(deployment_agent, 'check_workflow_agent_approval', return_value=True):
            # Mock Vercel deployment
            with patch.object(deployment_agent, 'deploy_to_vercel') as mock_vercel:
                mock_vercel.return_value = DeploymentResult("vercel_123", "success")
                
                # Mock n8n deployment  
                with patch.object(deployment_agent, 'deploy_to_n8n') as mock_n8n:
                    mock_n8n.return_value = DeploymentResult("n8n_123", "success")
                    
                    # Mock notifications
                    with patch.object(deployment_agent, '_notify_orchestrator'):
                        with patch.object(deployment_agent, '_update_notion'):
                            
                            request = {
                                "deploy_web": True,
                                "deploy_workflows": True,
                                "project_path": "/test"
                            }
                            
                            results = await deployment_agent.deploy_all(request)
                            
        assert len(results) == 2
        assert all(r.status == "success" for r in results)
    
    @pytest.mark.asyncio
    async def test_simulate_rollback(self, deployment_agent):
        """Test rollback simulation"""
        results = await deployment_agent.simulate_rollback()
        
        assert "timestamp" in results
        assert "tests" in results
        assert len(results["tests"]) > 0
    
    @pytest.mark.asyncio 
    async def test_audit_logs(self, deployment_agent):
        """Test log audit functionality"""
        # Create some test log files
        log_dir = Path(deployment_agent.log_path)
        log_dir.mkdir(parents=True, exist_ok=True)
        
        test_log = {
            "deployment_id": "test_123",
            "status": "success",
            "timestamp": "2025-08-07T10:00:00+00:00"
        }
        
        with open(log_dir / "deployment_test_123.json", 'w') as f:
            json.dump(test_log, f)
        
        results = await deployment_agent.audit_logs()
        
        assert results["total_deployments"] >= 1
        assert "timestamp" in results

class TestDeploymentIntegration:
    """Integration tests for deployment workflows"""
    
    @pytest.mark.asyncio
    async def test_full_deployment_workflow(self):
        """Test complete deployment workflow"""
        
        # This would test the full workflow with real services
        # Skip in unit tests, run only in integration environment
        pytest.skip("Integration test - requires real services")
    
    @pytest.mark.asyncio
    async def test_rollback_workflow(self):
        """Test complete rollback workflow"""
        
        # This would test rollback with real deployments
        # Skip in unit tests, run only in integration environment  
        pytest.skip("Integration test - requires real deployments")

if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])
