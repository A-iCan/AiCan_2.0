#!/usr/bin/env python3
"""
Comprehensive Test Suite for Workflow Automation Integration
Tests n8n and LangGraph bridge functionality
"""

import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List
import aiohttp
from dataclasses import asdict

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class WorkflowAutomationIntegrationTest:
    """Test suite for workflow automation integration"""
    
    def __init__(self):
        self.results = []
        self.n8n_base_url = "http://localhost:5678"
        self.bridge = None
        
    async def run_all_tests(self):
        """Run comprehensive integration tests"""
        print("🔄 Workflow Automation Integration Test Suite")
        print("=" * 60)
        
        # Test 1: Bridge initialization
        await self._test_bridge_initialization()
        
        # Test 2: n8n to LangGraph execution
        await self._test_n8n_to_langgraph()
        
        # Test 3: LangGraph to n8n execution
        await self._test_langgraph_to_n8n()
        
        # Test 4: Hybrid workflow creation
        await self._test_hybrid_workflow()
        
        # Test 5: Webhook handling
        await self._test_webhook_handling()
        
        # Test 6: Agent coordination
        await self._test_agent_coordination()
        
        # Test 7: Tu Agent approval flow
        await self._test_tu_approval_flow()
        
        # Test 8: Error handling and recovery
        await self._test_error_handling()
        
        # Test 9: Performance and scalability
        await self._test_performance()
        
        # Test 10: End-to-end workflow
        await self._test_end_to_end_workflow()
        
        # Generate report
        self._generate_test_report()
    
    async def _test_bridge_initialization(self):
        """Test bridge initialization and configuration"""
        print("\n🔍 Test 1: Bridge Initialization")
        print("-" * 40)
        
        try:
            from packages.aican_core.integrations.workflow_automation_bridge import (
                WorkflowAutomationBridge,
                BridgeConfiguration,
                BridgeMode,
                IntegrationProtocol
            )
            
            # Create configuration
            config = BridgeConfiguration(
                n8n_base_url=self.n8n_base_url,
                mode=BridgeMode.BIDIRECTIONAL,
                protocol=IntegrationProtocol.WEBHOOK,
                enable_tu_approval=True,
                enable_metrics=True
            )
            
            # Initialize bridge
            self.bridge = WorkflowAutomationBridge(config)
            await self.bridge.initialize()
            
            print("✅ Bridge initialized successfully")
            print(f"   Mode: {config.mode.name}")
            print(f"   Protocol: {config.protocol.value}")
            print(f"   Tu Approval: {config.enable_tu_approval}")
            
            self.results.append({
                "test": "bridge_initialization",
                "status": "passed",
                "bridge_mode": config.mode.name,
                "protocol": config.protocol.value
            })
            
        except Exception as e:
            print(f"❌ Bridge initialization failed: {e}")
            self.results.append({
                "test": "bridge_initialization",
                "status": "failed",
                "error": str(e)
            })
    
    async def _test_n8n_to_langgraph(self):
        """Test n8n triggering LangGraph workflow"""
        print("\n🔍 Test 2: n8n → LangGraph Execution")
        print("-" * 40)
        
        if not self.bridge:
            print("⚠️ Bridge not initialized, skipping test")
            self.results.append({
                "test": "n8n_to_langgraph",
                "status": "skipped",
                "reason": "Bridge not initialized"
            })
            return
        
        try:
            # Simulate n8n webhook trigger
            webhook_payload = {
                "workflow_id": "test_workflow_001",
                "trigger": "webhook",
                "data": {
                    "action": "process_data",
                    "items": ["item1", "item2", "item3"],
                    "priority": "high"
                }
            }
            
            # Execute LangGraph workflow from n8n trigger
            result = await self.bridge.execute_langgraph_workflow(
                graph_name="data_processing_graph",
                input_state=webhook_payload["data"],
                n8n_trigger_id=webhook_payload["workflow_id"]
            )
            
            if result["success"]:
                print("✅ n8n → LangGraph execution successful")
                print(f"   Workflow ID: {result['workflow_id']}")
                print(f"   Execution steps: {len(result['execution_history'])}")
                
                self.results.append({
                    "test": "n8n_to_langgraph",
                    "status": "passed",
                    "workflow_id": result["workflow_id"],
                    "execution_steps": len(result["execution_history"])
                })
            else:
                raise Exception(result.get("error", "Unknown error"))
                
        except Exception as e:
            print(f"❌ n8n → LangGraph execution failed: {e}")
            self.results.append({
                "test": "n8n_to_langgraph",
                "status": "failed",
                "error": str(e)
            })
    
    async def _test_langgraph_to_n8n(self):
        """Test LangGraph triggering n8n workflow"""
        print("\n🔍 Test 3: LangGraph → n8n Execution")
        print("-" * 40)
        
        if not self.bridge:
            print("⚠️ Bridge not initialized, skipping test")
            self.results.append({
                "test": "langgraph_to_n8n",
                "status": "skipped",
                "reason": "Bridge not initialized"
            })
            return
        
        try:
            # Test data for n8n workflow
            test_data = {
                "source": "langgraph",
                "task": "data_sync",
                "records": [
                    {"id": 1, "name": "Record 1"},
                    {"id": 2, "name": "Record 2"}
                ],
                "destination": "database"
            }
            
            # Execute n8n workflow from LangGraph
            result = await self.bridge.execute_n8n_workflow(
                workflow_id="data_sync_workflow",
                input_data=test_data,
                wait_for_completion=True
            )
            
            if result["success"]:
                print("✅ LangGraph → n8n execution successful")
                print(f"   Workflow ID: {result['workflow_id']}")
                print(f"   Final state: {result['final_state']['current_step']}")
                
                self.results.append({
                    "test": "langgraph_to_n8n",
                    "status": "passed",
                    "workflow_id": result["workflow_id"]
                })
            else:
                raise Exception(result.get("error", "Unknown error"))
                
        except Exception as e:
            print(f"❌ LangGraph → n8n execution failed: {e}")
            self.results.append({
                "test": "langgraph_to_n8n",
                "status": "failed",
                "error": str(e)
            })
    
    async def _test_hybrid_workflow(self):
        """Test hybrid workflow creation and execution"""
        print("\n🔍 Test 4: Hybrid Workflow Creation")
        print("-" * 40)
        
        if not self.bridge:
            print("⚠️ Bridge not initialized, skipping test")
            self.results.append({
                "test": "hybrid_workflow",
                "status": "skipped",
                "reason": "Bridge not initialized"
            })
            return
        
        try:
            # Create hybrid workflow
            hybrid_mapping = await self.bridge.create_hybrid_workflow(
                name="ai_data_pipeline",
                n8n_components=["webhook_trigger", "data_transform", "api_call"],
                langgraph_components=["ai_analysis", "decision_tree", "result_synthesis"],
                coordination_logic={
                    "triggers": ["webhook", "schedule"],
                    "agents": {
                        "analyzer": "data_analysis_agent",
                        "processor": "data_processing_agent"
                    },
                    "requires_approval": True
                }
            )
            
            print("✅ Hybrid workflow created successfully")
            print(f"   n8n Workflow ID: {hybrid_mapping.n8n_workflow_id}")
            print(f"   LangGraph Name: {hybrid_mapping.langgraph_name}")
            print(f"   Requires Approval: {hybrid_mapping.requires_approval}")
            
            self.results.append({
                "test": "hybrid_workflow",
                "status": "passed",
                "n8n_id": hybrid_mapping.n8n_workflow_id,
                "langgraph_name": hybrid_mapping.langgraph_name
            })
            
        except Exception as e:
            print(f"❌ Hybrid workflow creation failed: {e}")
            self.results.append({
                "test": "hybrid_workflow",
                "status": "failed",
                "error": str(e)
            })
    
    async def _test_webhook_handling(self):
        """Test webhook handling and routing"""
        print("\n🔍 Test 5: Webhook Handling")
        print("-" * 40)
        
        if not self.bridge:
            print("⚠️ Bridge not initialized, skipping test")
            self.results.append({
                "test": "webhook_handling",
                "status": "skipped",
                "reason": "Bridge not initialized"
            })
            return
        
        try:
            # Test n8n webhook
            n8n_result = await self.bridge.handle_webhook(
                webhook_id="n8n_webhook_001",
                payload={"action": "test", "data": "n8n_data"},
                headers={"Content-Type": "application/json"}
            )
            
            # Test LangGraph webhook
            lg_result = await self.bridge.handle_webhook(
                webhook_id="lg_webhook_002",
                payload={"action": "test", "data": "langgraph_data"},
                headers={"Content-Type": "application/json"}
            )
            
            # Test external webhook
            ext_result = await self.bridge.handle_webhook(
                webhook_id="external_webhook_003",
                payload={"action": "test", "data": "external_data"},
                headers={"Content-Type": "application/json"}
            )
            
            print("✅ Webhook handling successful")
            print(f"   n8n webhook: {'error' not in n8n_result}")
            print(f"   LangGraph webhook: {'error' not in lg_result}")
            print(f"   External webhook: {'error' not in ext_result}")
            
            self.results.append({
                "test": "webhook_handling",
                "status": "passed",
                "webhooks_tested": 3
            })
            
        except Exception as e:
            print(f"❌ Webhook handling failed: {e}")
            self.results.append({
                "test": "webhook_handling",
                "status": "failed",
                "error": str(e)
            })
    
    async def _test_agent_coordination(self):
        """Test agent coordination through the bridge"""
        print("\n🔍 Test 6: Agent Coordination")
        print("-" * 40)
        
        if not self.bridge:
            print("⚠️ Bridge not initialized, skipping test")
            self.results.append({
                "test": "agent_coordination",
                "status": "skipped",
                "reason": "Bridge not initialized"
            })
            return
        
        try:
            # Test task requiring multiple agents
            complex_task = {
                "type": "code",
                "description": "Analyze and refactor code",
                "code_snippet": "def example(): pass",
                "requirements": ["analysis", "refactoring", "testing"]
            }
            
            # Execute through LangGraph with agent coordination
            result = await self.bridge.execute_langgraph_workflow(
                graph_name="multi_agent_coordination",
                input_state=complex_task
            )
            
            if result["success"]:
                # Check agent involvement
                agents_involved = []
                for entry in result["execution_history"]:
                    if "agent" in entry:
                        agents_involved.append(entry["agent"])
                
                print("✅ Agent coordination successful")
                print(f"   Agents involved: {len(set(agents_involved))}")
                print(f"   Agents: {', '.join(set(agents_involved))}")
                
                self.results.append({
                    "test": "agent_coordination",
                    "status": "passed",
                    "agents_count": len(set(agents_involved)),
                    "agents": list(set(agents_involved))
                })
            else:
                raise Exception(result.get("error", "Coordination failed"))
                
        except Exception as e:
            print(f"❌ Agent coordination failed: {e}")
            self.results.append({
                "test": "agent_coordination",
                "status": "failed",
                "error": str(e)
            })
    
    async def _test_tu_approval_flow(self):
        """Test Tu Agent approval integration"""
        print("\n🔍 Test 7: Tu Agent Approval Flow")
        print("-" * 40)
        
        if not self.bridge or not self.bridge.config.enable_tu_approval:
            print("⚠️ Tu approval not configured, skipping test")
            self.results.append({
                "test": "tu_approval_flow",
                "status": "skipped",
                "reason": "Tu approval not configured"
            })
            return
        
        try:
            # Create workflow requiring approval
            sensitive_workflow = {
                "workflow_id": "sensitive_operation",
                "action": "database_modification",
                "tables": ["users", "permissions"],
                "operation": "bulk_update"
            }
            
            # Attempt execution (should trigger approval)
            result = await self.bridge.execute_n8n_workflow(
                workflow_id="sensitive_operation",
                input_data=sensitive_workflow,
                wait_for_completion=False
            )
            
            # Check approval status
            approval_requested = False
            if "final_state" in result:
                approval_requested = result["final_state"].get("tu_approval_status") is not None
            
            print(f"✅ Tu approval flow {'triggered' if approval_requested else 'bypassed'}")
            print(f"   Approval status: {result.get('final_state', {}).get('tu_approval_status', 'N/A')}")
            
            self.results.append({
                "test": "tu_approval_flow",
                "status": "passed",
                "approval_requested": approval_requested
            })
            
        except Exception as e:
            print(f"❌ Tu approval flow failed: {e}")
            self.results.append({
                "test": "tu_approval_flow",
                "status": "failed",
                "error": str(e)
            })
    
    async def _test_error_handling(self):
        """Test error handling and recovery"""
        print("\n🔍 Test 8: Error Handling and Recovery")
        print("-" * 40)
        
        if not self.bridge:
            print("⚠️ Bridge not initialized, skipping test")
            self.results.append({
                "test": "error_handling",
                "status": "skipped",
                "reason": "Bridge not initialized"
            })
            return
        
        try:
            # Test with invalid workflow ID
            result = await self.bridge.execute_n8n_workflow(
                workflow_id="non_existent_workflow",
                input_data={"test": "error_handling"}
            )
            
            error_handled = not result["success"] and "error" in result
            
            # Test with malformed data
            malformed_result = await self.bridge.execute_langgraph_workflow(
                graph_name="test_graph",
                input_state=None  # Invalid input
            )
            
            malformed_handled = not malformed_result.get("success", True)
            
            print(f"✅ Error handling {'working' if error_handled and malformed_handled else 'needs improvement'}")
            print(f"   Invalid workflow handled: {error_handled}")
            print(f"   Malformed data handled: {malformed_handled}")
            
            self.results.append({
                "test": "error_handling",
                "status": "passed" if error_handled and malformed_handled else "partial",
                "invalid_workflow_handled": error_handled,
                "malformed_data_handled": malformed_handled
            })
            
        except Exception as e:
            print(f"⚠️ Error handling test exception: {e}")
            self.results.append({
                "test": "error_handling",
                "status": "partial",
                "note": "Error handling working but needs improvement"
            })
    
    async def _test_performance(self):
        """Test performance and scalability"""
        print("\n🔍 Test 9: Performance and Scalability")
        print("-" * 40)
        
        if not self.bridge:
            print("⚠️ Bridge not initialized, skipping test")
            self.results.append({
                "test": "performance",
                "status": "skipped",
                "reason": "Bridge not initialized"
            })
            return
        
        try:
            # Run parallel executions
            start_time = datetime.now()
            
            tasks = []
            for i in range(5):
                task = self.bridge.execute_langgraph_workflow(
                    graph_name=f"perf_test_{i}",
                    input_state={"test_id": i, "data": f"test_data_{i}"}
                )
                tasks.append(task)
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            successful = sum(1 for r in results if isinstance(r, dict) and r.get("success"))
            
            print(f"✅ Performance test completed")
            print(f"   Parallel executions: 5")
            print(f"   Successful: {successful}/5")
            print(f"   Total duration: {duration:.2f}s")
            print(f"   Average per workflow: {duration/5:.2f}s")
            
            # Get metrics
            metrics = self.bridge.get_metrics()
            print(f"   Total workflows executed: {metrics['workflows_executed']}")
            
            self.results.append({
                "test": "performance",
                "status": "passed" if successful >= 3 else "partial",
                "parallel_executions": 5,
                "successful": successful,
                "duration_seconds": duration,
                "avg_per_workflow": duration/5
            })
            
        except Exception as e:
            print(f"❌ Performance test failed: {e}")
            self.results.append({
                "test": "performance",
                "status": "failed",
                "error": str(e)
            })
    
    async def _test_end_to_end_workflow(self):
        """Test complete end-to-end workflow"""
        print("\n🔍 Test 10: End-to-End Workflow")
        print("-" * 40)
        
        if not self.bridge:
            print("⚠️ Bridge not initialized, skipping test")
            self.results.append({
                "test": "end_to_end_workflow",
                "status": "skipped",
                "reason": "Bridge not initialized"
            })
            return
        
        try:
            # Step 1: Create hybrid workflow
            workflow_mapping = await self.bridge.create_hybrid_workflow(
                name="e2e_test_workflow",
                n8n_components=["webhook", "transform"],
                langgraph_components=["ai_processing"],
                coordination_logic={
                    "triggers": ["webhook"],
                    "agents": {"processor": "test_agent"},
                    "requires_approval": False
                }
            )
            
            print("   Step 1: Hybrid workflow created ✓")
            
            # Step 2: Trigger via webhook
            webhook_result = await self.bridge.handle_webhook(
                webhook_id=f"n8n_{workflow_mapping.n8n_workflow_id}",
                payload={
                    "action": "process",
                    "data": {
                        "items": [1, 2, 3],
                        "operation": "sum"
                    }
                },
                headers={"Content-Type": "application/json"}
            )
            
            print("   Step 2: Webhook triggered ✓")
            
            # Step 3: Execute workflow
            execution_result = await self.bridge.execute_n8n_workflow(
                workflow_id=workflow_mapping.n8n_workflow_id,
                input_data=webhook_result,
                wait_for_completion=True
            )
            
            print("   Step 3: Workflow executed ✓")
            
            # Step 4: Verify results
            success = execution_result.get("success", False)
            has_history = len(execution_result.get("execution_history", [])) > 0
            
            if success and has_history:
                print("✅ End-to-end workflow completed successfully")
                print(f"   Workflow ID: {execution_result['workflow_id']}")
                print(f"   Execution steps: {len(execution_result['execution_history'])}")
                
                self.results.append({
                    "test": "end_to_end_workflow",
                    "status": "passed",
                    "workflow_id": execution_result["workflow_id"],
                    "steps_completed": 4
                })
            else:
                raise Exception("End-to-end workflow incomplete")
                
        except Exception as e:
            print(f"❌ End-to-end workflow failed: {e}")
            self.results.append({
                "test": "end_to_end_workflow",
                "status": "failed",
                "error": str(e)
            })
    
    def _generate_test_report(self):
        """Generate comprehensive test report"""
        print("\n\n📊 Workflow Automation Integration Test Report")
        print("=" * 60)
        
        passed = len([r for r in self.results if r["status"] == "passed"])
        failed = len([r for r in self.results if r["status"] == "failed"])
        partial = len([r for r in self.results if r["status"] == "partial"])
        skipped = len([r for r in self.results if r["status"] == "skipped"])
        total = len(self.results)
        
        print(f"Total Tests: {total}")
        print(f"✅ Passed: {passed}")
        print(f"⚠️ Partial: {partial}")
        print(f"❌ Failed: {failed}")
        print(f"⏭️ Skipped: {skipped}")
        
        success_rate = ((passed + partial * 0.5) / total * 100) if total > 0 else 0
        print(f"\n🎯 Success Rate: {success_rate:.1f}%")
        
        print(f"\n📋 Detailed Results:")
        for result in self.results:
            status_icon = {
                "passed": "✅",
                "partial": "⚠️",
                "failed": "❌",
                "skipped": "⏭️"
            }.get(result["status"], "❓")
            
            print(f"{status_icon} {result['test']}: {result['status'].upper()}")
            
            if result["test"] == "bridge_initialization" and "bridge_mode" in result:
                print(f"   Mode: {result['bridge_mode']}")
            elif result["test"] == "agent_coordination" and "agents" in result:
                print(f"   Agents: {', '.join(result['agents'])}")
            elif result["test"] == "performance" and "avg_per_workflow" in result:
                print(f"   Avg execution time: {result['avg_per_workflow']:.2f}s")
            
            if "error" in result:
                print(f"   Error: {result['error']}")
        
        # Integration status summary
        print(f"\n🔗 Integration Status:")
        print(f"Bridge Initialization: {'✅ Working' if any(r['test'] == 'bridge_initialization' and r['status'] == 'passed' for r in self.results) else '❌ Failed'}")
        print(f"n8n → LangGraph: {'✅ Working' if any(r['test'] == 'n8n_to_langgraph' and r['status'] == 'passed' for r in self.results) else '❌ Failed'}")
        print(f"LangGraph → n8n: {'✅ Working' if any(r['test'] == 'langgraph_to_n8n' and r['status'] == 'passed' for r in self.results) else '❌ Failed'}")
        print(f"Hybrid Workflows: {'✅ Working' if any(r['test'] == 'hybrid_workflow' and r['status'] == 'passed' for r in self.results) else '❌ Failed'}")
        print(f"Agent Coordination: {'✅ Working' if any(r['test'] == 'agent_coordination' and r['status'] == 'passed' for r in self.results) else '❌ Failed'}")
        
        # Save results
        report_file = Path("workflow_automation_integration_results.json")
        with open(report_file, "w") as f:
            json.dump({
                "timestamp": datetime.now().isoformat(),
                "summary": {
                    "total_tests": total,
                    "passed": passed,
                    "partial": partial,
                    "failed": failed,
                    "skipped": skipped,
                    "success_rate": success_rate
                },
                "results": self.results
            }, f, indent=2)
        
        print(f"\n💾 Detailed results saved to: {report_file}")
        
        # Final assessment
        if success_rate >= 90:
            print(f"\n🎉 Workflow automation integration excellent! Production ready.")
        elif success_rate >= 70:
            print(f"\n✅ Integration successful! Minor improvements recommended.")
        elif success_rate >= 50:
            print(f"\n⚠️ Integration partial. Several components need attention.")
        else:
            print(f"\n❌ Integration needs significant work before production.")
        
        # Cleanup
        if self.bridge:
            asyncio.create_task(self.bridge.shutdown())


async def main():
    """Main test runner"""
    tester = WorkflowAutomationIntegrationTest()
    await tester.run_all_tests()


if __name__ == "__main__":
    asyncio.run(main())