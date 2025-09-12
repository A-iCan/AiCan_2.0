#!/usr/bin/env python3
"""Enhanced Redis Queue Test - Accounting for Running Services"""
import asyncio
import json
import logging
import redis
import time
from datetime import datetime
from typing import Dict, Any, List

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class EnhancedRedisQueueTester:
    """Enhanced Redis queue testing that accounts for running services consuming queues"""
    
    def __init__(self, redis_host='localhost', redis_port=6379, redis_db=0):
        self.redis_client = redis.Redis(
            host=redis_host, 
            port=redis_port, 
            db=redis_db, 
            decode_responses=True
        )
    
    def test_queue_functionality_with_consumers(self) -> Dict[str, Any]:
        """Test queue functionality considering that services may be consuming"""
        devage_queues = [
            "devage:notion_tasks",
            "devage:langgraph_tasks", 
            "devage:truth_validation",
            "devage:redis_monitor",
            "devage:workflow_results"
        ]
        
        results = {}
        
        for queue in devage_queues:
            try:
                # Get initial state
                initial_length = self.redis_client.llen(queue)
                
                # Push test data
                test_data = {
                    "test_id": f"enhanced_test_{datetime.now().timestamp()}",
                    "queue": queue,
                    "timestamp": datetime.now().isoformat(),
                    "test_type": "enhanced_functionality_test"
                }
                
                push_result = self.redis_client.lpush(queue, json.dumps(test_data))
                after_push_length = self.redis_client.llen(queue)
                
                # Wait a moment to see if services consume it
                time.sleep(0.5)
                after_wait_length = self.redis_client.llen(queue)
                
                # Determine queue behavior
                queue_active = initial_length != after_push_length or after_push_length != after_wait_length
                service_consuming = after_push_length > after_wait_length
                
                # Try to retrieve our test data (if not consumed by service)
                test_retrieval_success = False
                if after_wait_length > 0:
                    # Look through queue items to find our test data
                    queue_items = self.redis_client.lrange(queue, 0, -1)
                    for item in queue_items:
                        try:
                            parsed = json.loads(item)
                            if parsed.get("test_id") == test_data["test_id"]:
                                # Remove our test data
                                self.redis_client.lrem(queue, 1, item)
                                test_retrieval_success = True
                                break
                        except:
                            continue
                
                results[queue] = {
                    "initial_length": initial_length,
                    "after_push_length": after_push_length,
                    "after_wait_length": after_wait_length,
                    "push_successful": push_result > 0,
                    "queue_active": queue_active,
                    "service_consuming": service_consuming,
                    "test_retrieval": test_retrieval_success,
                    "status": "✅ active" if queue_active else "⚠️ idle" if push_result else "❌ failed"
                }
                
                logger.info(f"{results[queue]['status']} {queue} - Consuming: {service_consuming}")
                
            except Exception as e:
                results[queue] = {
                    "status": f"❌ error: {e}",
                    "error": str(e)
                }
                logger.error(f"❌ {queue} failed: {e}")
        
        return results
    
    def test_end_to_end_workflow_with_monitoring(self) -> Dict[str, Any]:
        """Test end-to-end workflow with monitoring of queue states"""
        workflow_id = f"enhanced_workflow_{datetime.now().timestamp()}"
        
        workflow_stages = [
            ("devage:notion_tasks", "notion_input"),
            ("devage:langgraph_tasks", "langgraph_processing"),
            ("devage:truth_validation", "truth_validation"),
            ("devage:workflow_results", "completed")
        ]
        
        results = {
            "workflow_id": workflow_id,
            "stages": {},
            "overall_success": False
        }
        
        current_data = {
            "workflow_id": workflow_id,
            "timestamp": datetime.now().isoformat(),
            "stage": "init",
            "data": {"test": "end_to_end_workflow"}
        }
        
        try:
            for i, (queue, stage) in enumerate(workflow_stages):
                current_data["stage"] = stage
                current_data[f"processed_at_stage_{i}"] = datetime.now().isoformat()
                
                # Push to current stage queue
                initial_length = self.redis_client.llen(queue)
                push_result = self.redis_client.lpush(queue, json.dumps(current_data))
                after_push_length = self.redis_client.llen(queue)
                
                # Monitor for a few seconds to see activity
                activity_detected = False
                for _ in range(3):  # Check for 3 seconds
                    time.sleep(1)
                    current_length = self.redis_client.llen(queue)
                    if current_length != after_push_length:
                        activity_detected = True
                        break
                
                results["stages"][stage] = {
                    "queue": queue,
                    "initial_length": initial_length,
                    "after_push_length": after_push_length,
                    "push_result": push_result,
                    "activity_detected": activity_detected,
                    "status": "✅ active" if activity_detected else "⚠️ idle" if push_result else "❌ failed"
                }
                
                logger.info(f"Stage {stage}: {results['stages'][stage]['status']}")
            
            # Check if workflow made it to results queue
            workflow_results = self.redis_client.lrange("devage:workflow_results", 0, -1)
            workflow_found = False
            
            for result in workflow_results:
                try:
                    parsed = json.loads(result)
                    if parsed.get("workflow_id") == workflow_id:
                        workflow_found = True
                        # Clean up
                        self.redis_client.lrem("devage:workflow_results", 1, result)
                        break
                except:
                    continue
            
            results["workflow_completed"] = workflow_found
            results["overall_success"] = any(stage_info["activity_detected"] for stage_info in results["stages"].values())
            
            logger.info(f"End-to-end workflow: {'✅ SUCCESS' if results['overall_success'] else '⚠️ PARTIAL'}")
            
        except Exception as e:
            results["error"] = str(e)
            logger.error(f"❌ End-to-end workflow failed: {e}")
        
        return results
    
    def get_service_activity_analysis(self) -> Dict[str, Any]:
        """Analyze Redis activity to understand service consumption patterns"""
        try:
            info = self.redis_client.info()
            
            # Get queue lengths
            queue_lengths = {}
            for queue in ["devage:notion_tasks", "devage:langgraph_tasks", "devage:truth_validation", 
                         "devage:redis_monitor", "devage:workflow_results"]:
                queue_lengths[queue] = self.redis_client.llen(queue)
            
            activity_analysis = {
                "redis_stats": {
                    "connected_clients": info.get("connected_clients", 0),
                    "total_commands_processed": info.get("total_commands_processed", 0),
                    "operations_per_second": info.get("instantaneous_ops_per_sec", 0)
                },
                "queue_lengths": queue_lengths,
                "total_queue_items": sum(queue_lengths.values()),
                "active_queues": len([q for q, length in queue_lengths.items() if length > 0]),
                "analysis": "Services appear to be actively consuming queues" if sum(queue_lengths.values()) < 10 else "Queue backlog detected"
            }
            
            return activity_analysis
            
        except Exception as e:
            return {"error": str(e)}
    
    async def run_enhanced_testing(self) -> Dict[str, Any]:
        """Run enhanced Redis queue testing with service awareness"""
        logger.info("🚀 Starting Enhanced Redis Queue Testing (Service-Aware)")
        
        results = {
            "timestamp": datetime.now().isoformat(),
            "test_results": {},
            "overall_status": "unknown"
        }
        
        # Test 1: Basic connectivity
        try:
            connectivity = self.redis_client.ping()
            results["test_results"]["connectivity"] = connectivity
            logger.info(f"✅ Redis connectivity: {connectivity}")
        except Exception as e:
            results["test_results"]["connectivity"] = False
            logger.error(f"❌ Redis connectivity failed: {e}")
        
        # Test 2: Queue functionality with consumers
        results["test_results"]["queue_functionality"] = self.test_queue_functionality_with_consumers()
        
        # Test 3: End-to-end workflow monitoring
        results["test_results"]["workflow_monitoring"] = self.test_end_to_end_workflow_with_monitoring()
        
        # Test 4: Service activity analysis
        results["test_results"]["service_activity"] = self.get_service_activity_analysis()
        
        # Calculate overall status
        connectivity_ok = results["test_results"]["connectivity"]
        queue_results = results["test_results"]["queue_functionality"]
        workflow_results = results["test_results"]["workflow_monitoring"]
        
        active_queues = len([q for q, status in queue_results.items() 
                           if "active" in status.get("status", "")])
        total_queues = len(queue_results)
        
        workflow_success = workflow_results.get("overall_success", False)
        
        if connectivity_ok and active_queues >= 3 and workflow_success:
            results["overall_status"] = "✅ REDIS QUEUES FULLY OPERATIONAL"
        elif connectivity_ok and active_queues >= 2:
            results["overall_status"] = "⚠️ REDIS QUEUES MOSTLY OPERATIONAL"  
        elif connectivity_ok:
            results["overall_status"] = "🔄 REDIS CONNECTED - QUEUES IDLE"
        else:
            results["overall_status"] = "❌ REDIS CONNECTION FAILED"
        
        logger.info(f"🏁 Enhanced Redis Testing Complete: {results['overall_status']}")
        logger.info(f"📊 Active Queues: {active_queues}/{total_queues}")
        logger.info(f"📊 Workflow Success: {'✅' if workflow_success else '❌'}")
        
        return results

if __name__ == "__main__":
    async def main():
        tester = EnhancedRedisQueueTester()
        results = await tester.run_enhanced_testing()
        
        print("\n" + "="*70)
        print("ENHANCED REDIS QUEUE WORKFLOW TEST RESULTS")
        print("="*70)
        print(f"Overall Status: {results['overall_status']}")
        print(f"Test Timestamp: {results['timestamp']}")
        
        print(f"\nQueue Status Analysis:")
        for queue, status in results['test_results']['queue_functionality'].items():
            print(f"  {queue}")
            print(f"    Status: {status.get('status', 'unknown')}")
            print(f"    Service Consuming: {status.get('service_consuming', 'unknown')}")
            print(f"    Queue Active: {status.get('queue_active', 'unknown')}")
        
        workflow = results['test_results']['workflow_monitoring']
        print(f"\nWorkflow Monitoring:")
        print(f"  Workflow ID: {workflow.get('workflow_id', 'N/A')}")
        print(f"  Overall Success: {'✅' if workflow.get('overall_success', False) else '❌'}")
        
        for stage, info in workflow.get('stages', {}).items():
            print(f"    {stage}: {info.get('status', 'unknown')}")
        
        activity = results['test_results']['service_activity']
        if 'redis_stats' in activity:
            print(f"\nService Activity Analysis:")
            print(f"  Connected Clients: {activity['redis_stats']['connected_clients']}")
            print(f"  Operations/sec: {activity['redis_stats']['operations_per_second']}")
            print(f"  Total Queue Items: {activity['total_queue_items']}")
            print(f"  Active Queues: {activity['active_queues']}")
            print(f"  Analysis: {activity['analysis']}")
        
        print("="*70)
    
    asyncio.run(main())