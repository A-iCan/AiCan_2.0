#!/usr/bin/env python3
"""
S² Relay Integration for Flight Booking System
Integrates flight booking with existing AiCan Relay infrastructure
"""

import asyncio
import json
import logging
import aiohttp
from typing import Dict, Any, Optional
from datetime import datetime
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class S2RelayIntegrator:
    """Integrates Flight Booking System with S² Relay Infrastructure"""
    
    def __init__(self):
        self.relay_url = os.getenv('AICAN_RELAY_URL', 'http://localhost:5200')
        self.flight_api_url = os.getenv('FLIGHT_API_URL', 'http://flight-booking-service:80')
        self.auth_token = os.getenv('AICAN_AUTH_TOKEN', '')
        
    async def register_flight_booking_with_relay(self) -> Dict[str, Any]:
        """Register flight booking service with S² Relay"""
        try:
            logger.info("🔗 Registering Flight Booking System with S² Relay")
            
            registration_payload = {
                "service_name": "flight-booking-system",
                "service_type": "enterprise-application",
                "version": "1.0.0",
                "endpoints": {
                    "search": f"{self.flight_api_url}/api/flights/search",
                    "book": f"{self.flight_api_url}/api/bookings",
                    "payment": f"{self.flight_api_url}/api/payments",
                    "health": f"{self.flight_api_url}/api/health"
                },
                "capabilities": [
                    "real-time-flight-search",
                    "secure-payment-processing",
                    "booking-management",
                    "enterprise-monitoring"
                ],
                "sre_metrics": {
                    "latency_target": "200ms",
                    "availability_target": "99.9%",
                    "error_rate_target": "0.1%"
                },
                "integration_timestamp": datetime.now().isoformat()
            }
            
            async with aiohttp.ClientSession() as session:
                headers = {"X-AICAN-TOKEN": self.auth_token or "change-me"}
                
                async with session.post(
                    f"{self.relay_url}/api/services/register",
                    json=registration_payload,
                    headers=headers
                ) as response:
                    
                    if response.status == 200:
                        result = await response.json()
                        logger.info("✅ Flight booking registered with S² Relay")
                        return {"status": "success", "data": result}
                    else:
                        error_text = await response.text()
                        logger.error(f"❌ Registration failed: {error_text}")
                        return {"status": "error", "message": error_text}
                        
        except Exception as e:
            logger.error(f"❌ S² Relay integration error: {e}")
            return {"status": "error", "message": str(e)}
    
    async def setup_relay_orchestration(self) -> Dict[str, Any]:
        """Setup orchestration workflows through S² Relay"""
        try:
            logger.info("🎼 Setting up S² Relay orchestration for flight booking")
            
            workflows = [
                {
                    "workflow_name": "flight-search-workflow",
                    "description": "Orchestrated flight search with caching and fallbacks",
                    "steps": [
                        {"step": "validate_search_params", "service": "flight-booking-system"},
                        {"step": "check_cache", "service": "redis-cache"},
                        {"step": "search_flights", "service": "flight-booking-system"},
                        {"step": "filter_results", "service": "flight-booking-system"},
                        {"step": "cache_results", "service": "redis-cache"}
                    ],
                    "timeout": "10s",
                    "retry_policy": "exponential_backoff"
                },
                {
                    "workflow_name": "booking-payment-workflow", 
                    "description": "Secure booking and payment processing workflow",
                    "steps": [
                        {"step": "validate_booking", "service": "flight-booking-system"},
                        {"step": "fraud_check", "service": "fraud-detection"},
                        {"step": "process_payment", "service": "flight-booking-system"},
                        {"step": "confirm_booking", "service": "flight-booking-system"},
                        {"step": "send_confirmation", "service": "notification-service"}
                    ],
                    "timeout": "30s",
                    "compensating_actions": True
                }
            ]
            
            async with aiohttp.ClientSession() as session:
                headers = {"X-AICAN-TOKEN": self.auth_token or "change-me"}
                
                for workflow in workflows:
                    async with session.post(
                        f"{self.relay_url}/api/workflows/register",
                        json=workflow,
                        headers=headers
                    ) as response:
                        
                        if response.status == 200:
                            logger.info(f"✅ Workflow registered: {workflow['workflow_name']}")
                        else:
                            error_text = await response.text()
                            logger.error(f"❌ Workflow registration failed: {error_text}")
                            
            return {"status": "success", "message": "Orchestration workflows registered"}
            
        except Exception as e:
            logger.error(f"❌ Orchestration setup error: {e}")
            return {"status": "error", "message": str(e)}
    
    async def configure_relay_monitoring(self) -> Dict[str, Any]:
        """Configure monitoring integration with S² Relay"""
        try:
            logger.info("📊 Configuring S² Relay monitoring integration")
            
            monitoring_config = {
                "service": "flight-booking-system",
                "metrics": {
                    "business_kpis": [
                        "booking_conversion_rate",
                        "payment_success_rate",
                        "search_to_booking_funnel",
                        "revenue_per_hour"
                    ],
                    "technical_metrics": [
                        "api_response_time",
                        "database_query_time", 
                        "payment_gateway_latency",
                        "error_rate_by_endpoint"
                    ],
                    "sre_golden_signals": [
                        "latency_p99",
                        "request_rate",
                        "error_rate", 
                        "saturation_cpu_memory"
                    ]
                },
                "alerting": {
                    "critical_alerts": [
                        "payment_failure_rate_high",
                        "booking_system_down",
                        "database_connection_failure"
                    ],
                    "warning_alerts": [
                        "high_response_time",
                        "low_conversion_rate",
                        "memory_usage_high"
                    ]
                },
                "dashboards": [
                    "flight_booking_overview",
                    "payment_processing_status",
                    "business_metrics_realtime"
                ]
            }
            
            async with aiohttp.ClientSession() as session:
                headers = {"X-AICAN-TOKEN": self.auth_token or "change-me"}
                
                async with session.post(
                    f"{self.relay_url}/api/monitoring/configure",
                    json=monitoring_config,
                    headers=headers
                ) as response:
                    
                    if response.status == 200:
                        result = await response.json()
                        logger.info("✅ Monitoring configured with S² Relay")
                        return {"status": "success", "data": result}
                    else:
                        error_text = await response.text()
                        logger.error(f"❌ Monitoring configuration failed: {error_text}")
                        return {"status": "error", "message": error_text}
                        
        except Exception as e:
            logger.error(f"❌ Monitoring configuration error: {e}")
            return {"status": "error", "message": str(e)}
    
    async def test_integration_health(self) -> Dict[str, Any]:
        """Test the health of S² Relay integration"""
        try:
            logger.info("🏥 Testing S² Relay integration health")
            
            health_checks = []
            
            # Test relay connectivity
            async with aiohttp.ClientSession() as session:
                try:
                    async with session.get(f"{self.relay_url}/health") as response:
                        if response.status == 200:
                            health_checks.append({
                                "check": "relay_connectivity",
                                "status": "healthy",
                                "response_time": response.headers.get('X-Response-Time', 'N/A')
                            })
                        else:
                            health_checks.append({
                                "check": "relay_connectivity", 
                                "status": "unhealthy",
                                "error": f"HTTP {response.status}"
                            })
                except Exception as e:
                    health_checks.append({
                        "check": "relay_connectivity",
                        "status": "unhealthy", 
                        "error": str(e)
                    })
                
                # Test flight API connectivity
                try:
                    async with session.get(f"{self.flight_api_url}/api/health") as response:
                        if response.status == 200:
                            health_checks.append({
                                "check": "flight_api_connectivity",
                                "status": "healthy",
                                "response_time": response.headers.get('X-Response-Time', 'N/A')
                            })
                        else:
                            health_checks.append({
                                "check": "flight_api_connectivity",
                                "status": "unhealthy",
                                "error": f"HTTP {response.status}"
                            })
                except Exception as e:
                    health_checks.append({
                        "check": "flight_api_connectivity",
                        "status": "unhealthy",
                        "error": str(e)
                    })
            
            # Calculate overall health
            healthy_checks = sum(1 for check in health_checks if check["status"] == "healthy")
            total_checks = len(health_checks)
            health_percentage = (healthy_checks / total_checks) * 100
            
            overall_status = "healthy" if health_percentage >= 80 else "degraded" if health_percentage >= 50 else "unhealthy"
            
            return {
                "status": "success",
                "overall_health": overall_status,
                "health_percentage": health_percentage,
                "checks": health_checks,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ Health check error: {e}")
            return {"status": "error", "message": str(e)}
    
    async def execute_full_integration(self) -> Dict[str, Any]:
        """Execute complete S² Relay integration"""
        logger.info("🚀 Starting complete S² Relay integration")
        
        results = {
            "integration_started": datetime.now().isoformat(),
            "steps": {}
        }
        
        # Step 1: Register service
        registration_result = await self.register_flight_booking_with_relay()
        results["steps"]["registration"] = registration_result
        
        # Step 2: Setup orchestration
        orchestration_result = await self.setup_relay_orchestration()
        results["steps"]["orchestration"] = orchestration_result
        
        # Step 3: Configure monitoring
        monitoring_result = await self.configure_relay_monitoring()
        results["steps"]["monitoring"] = monitoring_result
        
        # Step 4: Health check
        health_result = await self.test_integration_health()
        results["steps"]["health_check"] = health_result
        
        # Determine overall success
        successful_steps = sum(1 for step in results["steps"].values() if step.get("status") == "success")
        total_steps = len(results["steps"])
        success_rate = (successful_steps / total_steps) * 100
        
        results["integration_completed"] = datetime.now().isoformat()
        results["overall_status"] = "success" if success_rate >= 75 else "partial" if success_rate >= 50 else "failed"
        results["success_rate"] = success_rate
        
        logger.info(f"🎯 S² Relay integration completed: {success_rate}% success rate")
        
        return results

async def main():
    """Main integration execution"""
    integrator = S2RelayIntegrator()
    
    logger.info("🔄 Executing S² Relay integration for Flight Booking System")
    
    # Execute full integration
    results = await integrator.execute_full_integration()
    
    # Print results
    print("\n" + "="*80)
    print("🔗 S² RELAY INTEGRATION RESULTS")
    print("="*80)
    print(f"Overall Status: {results['overall_status'].upper()}")
    print(f"Success Rate: {results['success_rate']:.1f}%")
    print(f"Started: {results['integration_started']}")
    print(f"Completed: {results['integration_completed']}")
    print("\nStep Details:")
    
    for step_name, step_result in results["steps"].items():
        status_emoji = "✅" if step_result.get("status") == "success" else "❌"
        print(f"  {status_emoji} {step_name.title().replace('_', ' ')}: {step_result.get('status', 'unknown')}")
        
        if step_result.get("message"):
            print(f"     Message: {step_result['message']}")
        if step_result.get("error"):
            print(f"     Error: {step_result['error']}")
    
    # Save results
    results_file = f"/Users/nguythe/AiCan_2.0/flight-booking-system/integration/s2-integration-results.json"
    with open(results_file, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"\n📄 Results saved to: {results_file}")
    print("="*80)
    
    return results

if __name__ == "__main__":
    asyncio.run(main())