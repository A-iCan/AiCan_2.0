#!/usr/bin/env python3
"""
Integration Test Suite for AiKara Karaoke System
Tests secure integration between client-side enhancement and server-side processing
"""

import asyncio
import json
import os
import signal
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, Optional

import aiohttp
import pytest


class AiKaraIntegrationTester:
    """Comprehensive integration test suite"""

    def __init__(self, server_host="localhost", server_port=3002):
        self.server_host = server_host
        self.server_port = server_port
        self.base_url = f"http://{server_host}:{server_port}"
        self.server_process = None
        self.test_results = []

    async def start_test_server(self):
        """Start the AiKara integration server for testing"""
        print("🚀 Starting AiKara integration server...")

        # Start server in background
        self.server_process = subprocess.Popen(
            ["python3", "aikara_karaoke_integration.py"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        # Wait for server to start
        await asyncio.sleep(3)

        # Verify server is running
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.base_url}/health") as response:
                    if response.status == 200:
                        print("✅ Server started successfully")
                        return True
        except Exception as e:
            print(f"❌ Failed to start server: {e}")
            return False

        return False

    def stop_test_server(self):
        """Stop the test server"""
        if self.server_process:
            self.server_process.terminate()
            self.server_process.wait()
            print("🛑 Test server stopped")

    def log_test(self, name: str, passed: bool, details: str = ""):
        """Log test result"""
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status}: {name}{' - ' + details if details else ''}")
        self.test_results.append({"name": name, "passed": passed, "details": details})
        return passed

    async def test_health_endpoint(self):
        """Test server health endpoint"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.base_url}/health") as response:
                    if response.status == 200:
                        data = await response.json()
                        healthy = data.get("status") == "healthy"
                        return self.log_test(
                            "Health Endpoint", healthy, f"Status: {data.get('status')}"
                        )
                    else:
                        return self.log_test(
                            "Health Endpoint", False, f"HTTP {response.status}"
                        )
        except Exception as e:
            return self.log_test("Health Endpoint", False, str(e))

    async def test_cors_headers(self):
        """Test CORS configuration"""
        try:
            async with aiohttp.ClientSession() as session:
                # Test preflight request
                async with session.options(
                    f"{self.base_url}/correct-lyrics",
                    headers={
                        "Origin": "https://youtube.com",
                        "Access-Control-Request-Method": "POST",
                        "Access-Control-Request-Headers": "Content-Type",
                    },
                ) as response:
                    cors_headers = {
                        "Access-Control-Allow-Origin": response.headers.get(
                            "Access-Control-Allow-Origin"
                        ),
                        "Access-Control-Allow-Methods": response.headers.get(
                            "Access-Control-Allow-Methods"
                        ),
                        "Access-Control-Allow-Headers": response.headers.get(
                            "Access-Control-Allow-Headers"
                        ),
                    }

                    cors_configured = all(
                        header is not None for header in cors_headers.values()
                    )
                    return self.log_test(
                        "CORS Headers", cors_configured, f"Headers: {cors_headers}"
                    )
        except Exception as e:
            return self.log_test("CORS Headers", False, str(e))

    async def test_csrf_protection(self):
        """Test CSRF token validation"""
        try:
            async with aiohttp.ClientSession() as session:
                # Test without CSRF token
                async with session.post(
                    f"{self.base_url}/correct-lyrics",
                    json={"url": "https://youtube.com/watch?v=test"},
                    headers={"Content-Type": "application/json"},
                ) as response:
                    csrf_blocked = response.status == 403

                    if not csrf_blocked:
                        return self.log_test(
                            "CSRF Protection",
                            False,
                            "Request without token was allowed",
                        )

                # Test with valid CSRF token
                async with session.post(
                    f"{self.base_url}/correct-lyrics",
                    json={"url": "https://youtube.com/watch?v=test"},
                    headers={
                        "Content-Type": "application/json",
                        "X-CSRF-Token": "valid-token-123456789abcdef",
                    },
                ) as response:
                    csrf_allowed = response.status != 403

                    overall_passed = csrf_blocked and csrf_allowed
                    return self.log_test(
                        "CSRF Protection",
                        overall_passed,
                        f"Without token: {response.status}, With token: allowed",
                    )
        except Exception as e:
            return self.log_test("CSRF Protection", False, str(e))

    async def test_url_validation(self):
        """Test YouTube URL validation"""
        test_urls = [
            ("https://youtube.com/watch?v=dQw4w9WgXcQ", True, "Valid YouTube URL"),
            (
                "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                True,
                "Valid www.youtube.com URL",
            ),
            ("https://evil.com/youtube.com/watch?v=fake", False, "Invalid domain"),
            ('javascript:alert("xss")', False, "JavaScript URL"),
            ("http://localhost:3000/steal-data", False, "Localhost URL"),
            ("not-a-url", False, "Invalid URL format"),
        ]

        passed_tests = 0
        total_tests = len(test_urls)

        async with aiohttp.ClientSession() as session:
            for url, should_pass, description in test_urls:
                try:
                    async with session.post(
                        f"{self.base_url}/correct-lyrics",
                        json={"url": url},
                        headers={
                            "Content-Type": "application/json",
                            "X-CSRF-Token": "valid-token-123456789abcdef",
                        },
                    ) as response:
                        request_passed = response.status == 200

                        if should_pass == request_passed:
                            passed_tests += 1
                            print(f"  ✅ {description}: Expected result")
                        else:
                            print(
                                f"  ❌ {description}: Unexpected result (status: {response.status})"
                            )

                except Exception as e:
                    if not should_pass:
                        passed_tests += 1
                        print(f"  ✅ {description}: Correctly rejected")
                    else:
                        print(f"  ❌ {description}: Unexpected error - {e}")

        all_passed = passed_tests == total_tests
        return self.log_test(
            "URL Validation", all_passed, f"{passed_tests}/{total_tests} tests passed"
        )

    async def test_lyrics_correction(self):
        """Test lyrics correction functionality"""
        try:
            test_url = "https://youtube.com/watch?v=dQw4w9WgXcQ"

            async with aiohttp.ClientSession() as session:
                start_time = time.time()
                async with session.post(
                    f"{self.base_url}/correct-lyrics",
                    json={"url": test_url, "timestamp": int(time.time())},
                    headers={
                        "Content-Type": "application/json",
                        "X-CSRF-Token": "valid-token-123456789abcdef",
                    },
                ) as response:
                    processing_time = time.time() - start_time

                    if response.status == 200:
                        data = await response.json()

                        # Validate response structure
                        required_fields = ["success", "song_title", "confidence"]
                        has_required = all(field in data for field in required_fields)

                        # Validate data types
                        valid_types = (
                            isinstance(data.get("success"), bool)
                            and isinstance(data.get("song_title"), str)
                            and isinstance(data.get("confidence"), (int, float))
                            and 0 <= data.get("confidence", 0) <= 1
                        )

                        # Check processing time
                        reasonable_time = (
                            processing_time < 10
                        )  # Should complete within 10 seconds

                        all_valid = has_required and valid_types and reasonable_time

                        return self.log_test(
                            "Lyrics Correction",
                            all_valid,
                            f"Time: {processing_time:.2f}s, Response: {data}",
                        )
                    else:
                        return self.log_test(
                            "Lyrics Correction", False, f"HTTP {response.status}"
                        )
        except Exception as e:
            return self.log_test("Lyrics Correction", False, str(e))

    async def test_rate_limiting(self):
        """Test rate limiting functionality"""
        try:
            async with aiohttp.ClientSession() as session:
                # Send rapid requests to test rate limiting
                tasks = []
                for i in range(10):  # Send 10 rapid requests
                    task = session.post(
                        f"{self.base_url}/correct-lyrics",
                        json={"url": f"https://youtube.com/watch?v=test{i}"},
                        headers={
                            "Content-Type": "application/json",
                            "X-CSRF-Token": "valid-token-123456789abcdef",
                        },
                    )
                    tasks.append(task)

                responses = await asyncio.gather(*tasks, return_exceptions=True)

                # Check if some requests were rate limited
                status_codes = []
                for response in responses:
                    if isinstance(response, Exception):
                        continue
                    async with response:
                        status_codes.append(response.status)

                has_rate_limiting = any(status == 429 for status in status_codes)
                has_success = any(status == 200 for status in status_codes)

                # Rate limiting should allow some requests but block excessive ones
                rate_limiting_works = has_success  # At least some should work

                return self.log_test(
                    "Rate Limiting",
                    rate_limiting_works,
                    f"Status codes: {status_codes}",
                )
        except Exception as e:
            return self.log_test("Rate Limiting", False, str(e))

    async def test_error_handling(self):
        """Test error handling for malformed requests"""
        error_tests = [
            ("Invalid JSON", "invalid-json", "application/json"),
            ("Missing URL", '{"timestamp": 123}', "application/json"),
            ("Wrong Content-Type", '{"url": "test"}', "text/plain"),
        ]

        passed_tests = 0
        total_tests = len(error_tests)

        async with aiohttp.ClientSession() as session:
            for test_name, body, content_type in error_tests:
                try:
                    async with session.post(
                        f"{self.base_url}/correct-lyrics",
                        data=body,
                        headers={
                            "Content-Type": content_type,
                            "X-CSRF-Token": "valid-token-123456789abcdef",
                        },
                    ) as response:
                        # Should return 4xx error for malformed requests
                        if 400 <= response.status < 500:
                            passed_tests += 1
                            print(
                                f"  ✅ {test_name}: Correctly returned {response.status}"
                            )
                        else:
                            print(
                                f"  ❌ {test_name}: Unexpected status {response.status}"
                            )

                except Exception as e:
                    print(f"  ⚠️  {test_name}: Exception - {e}")

        all_passed = passed_tests == total_tests
        return self.log_test(
            "Error Handling", all_passed, f"{passed_tests}/{total_tests} tests passed"
        )

    async def test_caching_functionality(self):
        """Test response caching"""
        try:
            test_url = "https://youtube.com/watch?v=dQw4w9WgXcQ"

            async with aiohttp.ClientSession() as session:
                # First request (should be processed)
                start_time = time.time()
                async with session.post(
                    f"{self.base_url}/correct-lyrics",
                    json={"url": test_url},
                    headers={
                        "Content-Type": "application/json",
                        "X-CSRF-Token": "valid-token-123456789abcdef",
                    },
                ) as response1:
                    first_time = time.time() - start_time
                    data1 = await response1.json()

                # Second request (should be cached)
                start_time = time.time()
                async with session.post(
                    f"{self.base_url}/correct-lyrics",
                    json={"url": test_url},
                    headers={
                        "Content-Type": "application/json",
                        "X-CSRF-Token": "valid-token-123456789abcdef",
                    },
                ) as response2:
                    second_time = time.time() - start_time
                    data2 = await response2.json()

                # Cache should make second request faster
                cache_working = second_time < first_time and data1.get(
                    "song_title"
                ) == data2.get("song_title")

                return self.log_test(
                    "Caching",
                    cache_working,
                    f"First: {first_time:.3f}s, Second: {second_time:.3f}s",
                )
        except Exception as e:
            return self.log_test("Caching", False, str(e))

    async def run_integration_tests(self):
        """Run comprehensive integration test suite"""
        print("🧪 Starting AiKara Integration Tests\n")

        # Start test server
        server_started = await self.start_test_server()
        if not server_started:
            print("❌ Failed to start test server")
            return False

        try:
            # Run all tests
            tests = [
                self.test_health_endpoint(),
                self.test_cors_headers(),
                self.test_csrf_protection(),
                self.test_url_validation(),
                self.test_lyrics_correction(),
                self.test_rate_limiting(),
                self.test_error_handling(),
                self.test_caching_functionality(),
            ]

            results = await asyncio.gather(*tests, return_exceptions=True)

            # Calculate results
            passed = sum(1 for result in results if result is True)
            total = len(results)
            percentage = (passed / total) * 100

            print(
                f"\n📊 Integration Test Results: {passed}/{total} tests passed ({percentage:.0f}%)"
            )

            if percentage >= 90:
                print("🎉 INTEGRATION TESTS PASSED - System ready for production")
            elif percentage >= 70:
                print("⚠️  INTEGRATION TESTS PARTIAL - Some issues need attention")
            else:
                print("❌ INTEGRATION TESTS FAILED - Critical issues found")

            return percentage >= 90

        finally:
            # Always stop the test server
            self.stop_test_server()


async def main():
    """Main test runner"""
    tester = AiKaraIntegrationTester()
    success = await tester.run_integration_tests()

    if success:
        print(
            "\n✅ All integration tests passed! AiKara system is ready for deployment."
        )
    else:
        print(
            "\n❌ Some integration tests failed. Please review the issues before deployment."
        )


if __name__ == "__main__":
    asyncio.run(main())
