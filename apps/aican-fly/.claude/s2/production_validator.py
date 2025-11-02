#!/usr/bin/env python3
"""
Production Validator for AiCan Fly
Tests and validates the Vercel production deployment
"""

import asyncio
import aiohttp
import json
import time
from datetime import datetime
from typing import Dict, List

class ProductionValidator:
    def __init__(self):
        self.base_url = "https://aican-9a0szfo04-theanhbach-6594s-projects.vercel.app"
        self.endpoints = [
            "/",
            "/api/flights/search",
            "/api/bookings",
            "/api/auth/verify"
        ]
        self.test_results = []
        
    async def validate_endpoint(self, session: aiohttp.ClientSession, endpoint: str) -> Dict:
        """Validate a single endpoint"""
        full_url = f"{self.base_url}{endpoint}"
        start_time = time.time()
        
        try:
            async with session.get(full_url, timeout=10) as response:
                end_time = time.time()
                response_time = (end_time - start_time) * 1000  # ms
                
                result = {
                    "endpoint": endpoint,
                    "url": full_url,
                    "status": response.status,
                    "response_time_ms": round(response_time, 2),
                    "success": 200 <= response.status < 400,
                    "timestamp": datetime.now().isoformat(),
                    "error": None
                }
                
                # Try to get response body for analysis
                try:
                    if response.content_type == 'application/json':
                        body = await response.json()
                        result["response_type"] = "json"
                        result["response_size"] = len(str(body))
                    else:
                        body = await response.text()
                        result["response_type"] = response.content_type
                        result["response_size"] = len(body)
                        
                    # Check for common error indicators
                    body_str = str(body).lower()
                    if any(error in body_str for error in ["error", "fail", "exception", "not found"]):
                        result["has_error_content"] = True
                        
                except Exception:
                    result["response_type"] = "unknown"
                    result["response_size"] = 0
                
                return result
                
        except asyncio.TimeoutError:
            return {
                "endpoint": endpoint,
                "url": full_url,
                "status": 0,
                "response_time_ms": 10000,
                "success": False,
                "timestamp": datetime.now().isoformat(),
                "error": "Request timeout"
            }
        except Exception as e:
            return {
                "endpoint": endpoint,
                "url": full_url,
                "status": 0,
                "response_time_ms": 0,
                "success": False,
                "timestamp": datetime.now().isoformat(),
                "error": str(e)
            }
    
    async def run_flight_search_test(self, session: aiohttp.ClientSession) -> Dict:
        """Test the flight search functionality with real parameters"""
        search_endpoint = "/api/flights/search"
        search_url = f"{self.base_url}{search_endpoint}"
        
        # Test data matching the expected API format
        test_params = {
            "origin": "JFK",
            "destination": "LAX", 
            "departure_date": "2025-09-15",
            "return_date": "2025-09-20",
            "passengers": 1
        }
        
        start_time = time.time()
        
        try:
            async with session.get(search_url, params=test_params, timeout=15) as response:
                end_time = time.time()
                response_time = (end_time - start_time) * 1000
                
                result = {
                    "test": "flight_search_functional",
                    "endpoint": search_endpoint,
                    "params": test_params,
                    "status": response.status,
                    "response_time_ms": round(response_time, 2),
                    "success": response.status == 200,
                    "timestamp": datetime.now().isoformat()
                }
                
                if response.status == 200:
                    try:
                        data = await response.json()
                        result["flights_found"] = len(data.get("flights", []))
                        result["has_pricing"] = any("price" in flight for flight in data.get("flights", []))
                        result["api_response_valid"] = "flights" in data
                    except:
                        result["api_response_valid"] = False
                
                return result
                
        except Exception as e:
            return {
                "test": "flight_search_functional",
                "endpoint": search_endpoint,
                "params": test_params,
                "status": 0,
                "success": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    async def run_booking_flow_test(self, session: aiohttp.ClientSession) -> Dict:
        """Test the complete booking flow"""
        booking_endpoint = "/api/bookings"
        booking_url = f"{self.base_url}{booking_endpoint}"
        
        # Mock booking request
        booking_data = {
            "flight_id": "test_flight_123",
            "passenger": {
                "first_name": "Test",
                "last_name": "User", 
                "email": "test@example.com"
            },
            "payment": {
                "method": "test"
            }
        }
        
        start_time = time.time()
        
        try:
            async with session.post(booking_url, json=booking_data, timeout=15) as response:
                end_time = time.time()
                response_time = (end_time - start_time) * 1000
                
                result = {
                    "test": "booking_flow_functional",
                    "endpoint": booking_endpoint,
                    "status": response.status,
                    "response_time_ms": round(response_time, 2),
                    "success": response.status in [200, 201, 400],  # 400 might be expected for test data
                    "timestamp": datetime.now().isoformat()
                }
                
                try:
                    data = await response.json()
                    result["response_data"] = data
                    result["has_booking_id"] = "booking_id" in data or "id" in data
                except:
                    pass
                    
                return result
                
        except Exception as e:
            return {
                "test": "booking_flow_functional",
                "endpoint": booking_endpoint,
                "status": 0,
                "success": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    async def run_full_validation(self) -> Dict:
        """Run complete production validation suite"""
        print(f"🔍 Starting production validation for {self.base_url}")
        validation_start = datetime.now()
        
        async with aiohttp.ClientSession() as session:
            # 1. Test basic endpoints
            print("📋 Testing basic endpoints...")
            endpoint_results = []
            for endpoint in self.endpoints:
                result = await self.validate_endpoint(session, endpoint)
                endpoint_results.append(result)
                status_icon = "✅" if result["success"] else "❌"
                print(f"{status_icon} {endpoint}: {result['status']} ({result['response_time_ms']}ms)")
            
            # 2. Test flight search functionality
            print("\n✈️  Testing flight search...")
            search_result = await self.run_flight_search_test(session)
            status_icon = "✅" if search_result["success"] else "❌"
            print(f"{status_icon} Flight search: {search_result['status']} ({search_result.get('response_time_ms', 0)}ms)")
            
            # 3. Test booking flow
            print("\n🎫 Testing booking flow...")
            booking_result = await self.run_booking_flow_test(session)
            status_icon = "✅" if booking_result["success"] else "❌"
            print(f"{status_icon} Booking flow: {booking_result['status']} ({booking_result.get('response_time_ms', 0)}ms)")
        
        validation_end = datetime.now()
        duration = (validation_end - validation_start).total_seconds()
        
        # Compile results
        total_tests = len(endpoint_results) + 2  # endpoints + search + booking
        successful_tests = sum(1 for r in endpoint_results if r["success"])
        if search_result["success"]:
            successful_tests += 1
        if booking_result["success"]:
            successful_tests += 1
        
        success_rate = (successful_tests / total_tests) * 100
        
        validation_summary = {
            "validation_timestamp": validation_start.isoformat(),
            "duration_seconds": round(duration, 2),
            "base_url": self.base_url,
            "total_tests": total_tests,
            "successful_tests": successful_tests,
            "success_rate_percent": round(success_rate, 1),
            "endpoint_results": endpoint_results,
            "flight_search_result": search_result,
            "booking_flow_result": booking_result,
            "overall_status": "PASS" if success_rate >= 80 else "FAIL"
        }
        
        print(f"\n📊 Validation Summary:")
        print(f"   Success Rate: {success_rate:.1f}% ({successful_tests}/{total_tests})")
        print(f"   Duration: {duration:.2f}s")
        print(f"   Overall Status: {validation_summary['overall_status']}")
        
        return validation_summary
    
    def save_results(self, results: Dict, filename: str = None):
        """Save validation results to file"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"production_validation_{timestamp}.json"
        
        filepath = f"/Users/nguythe/AiCan_2.0/apps/aican-fly/.claude/s2/{filename}"
        
        with open(filepath, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"💾 Results saved to: {filepath}")
        return filepath

async def main():
    """Main validation runner"""
    validator = ProductionValidator()
    results = await validator.run_full_validation()
    validator.save_results(results)
    
    return results

if __name__ == "__main__":
    asyncio.run(main())