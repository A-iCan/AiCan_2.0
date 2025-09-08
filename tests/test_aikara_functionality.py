#!/usr/bin/env python3
"""
AiKara Functionality Test Suite
Tests core AiKara features and integration
"""

import json
import logging
import time
from typing import Any, Dict, List

import requests

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AiKaraTestSuite:
    """Comprehensive test suite for AiKara functionality"""

    def __init__(self, base_url="http://localhost:3002"):
        self.base_url = base_url
        self.test_results = []

    def log_test(self, name: str, passed: bool, details: str = "") -> bool:
        """Log test result"""
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status}: {name}{' - ' + details if details else ''}")
        self.test_results.append(
            {
                "name": name,
                "passed": passed,
                "details": details,
                "timestamp": time.time(),
            }
        )
        return passed

    def test_server_health(self) -> bool:
        """Test server health endpoint"""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=5)
            if response.status_code == 200:
                data = response.json()
                healthy = data.get("status") == "healthy"
                return self.log_test(
                    "Server Health", healthy, f"Status: {data.get('status')}"
                )
            else:
                return self.log_test(
                    "Server Health", False, f"HTTP {response.status_code}"
                )
        except Exception as e:
            return self.log_test("Server Health", False, str(e))

    def test_server_status(self) -> bool:
        """Test server status endpoint"""
        try:
            response = requests.get(f"{self.base_url}/status", timeout=5)
            if response.status_code == 200:
                data = response.json()
                has_features = "features" in data and len(data["features"]) > 0
                has_endpoints = "endpoints" in data and len(data["endpoints"]) > 0
                service_running = data.get("status") == "running"

                all_good = has_features and has_endpoints and service_running
                return self.log_test(
                    "Server Status",
                    all_good,
                    f"Features: {len(data.get('features', []))}, "
                    f"Endpoints: {len(data.get('endpoints', {}))}",
                )
            else:
                return self.log_test(
                    "Server Status", False, f"HTTP {response.status_code}"
                )
        except Exception as e:
            return self.log_test("Server Status", False, str(e))

    def test_lyrics_correction(self) -> bool:
        """Test Vietnamese lyrics correction"""
        test_cases = [
            {
                "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "description": "Standard YouTube URL",
            },
            {
                "url": "https://youtube.com/watch?v=test123",
                "description": "YouTube without www",
            },
        ]

        passed_tests = 0
        for test_case in test_cases:
            try:
                response = requests.post(
                    f"{self.base_url}/correct-lyrics",
                    json={"url": test_case["url"]},
                    headers={"Content-Type": "application/json"},
                    timeout=10,
                )

                if response.status_code == 200:
                    data = response.json()

                    # Validate response structure
                    required_fields = [
                        "success",
                        "song_title",
                        "confidence",
                        "corrected_lyrics",
                    ]
                    has_required = all(field in data for field in required_fields)

                    # Validate data types
                    valid_success = isinstance(data.get("success"), bool)
                    valid_confidence = isinstance(data.get("confidence"), (int, float))
                    valid_lyrics = isinstance(data.get("corrected_lyrics"), list)

                    if (
                        has_required
                        and valid_success
                        and valid_confidence
                        and valid_lyrics
                    ):
                        passed_tests += 1
                        print(f"  ✅ {test_case['description']}: Success")
                    else:
                        print(
                            f"  ❌ {test_case['description']}: Invalid response structure"
                        )
                else:
                    print(
                        f"  ❌ {test_case['description']}: HTTP {response.status_code}"
                    )

            except Exception as e:
                print(f"  ❌ {test_case['description']}: Error - {e}")

        success = passed_tests == len(test_cases)
        return self.log_test(
            "Lyrics Correction",
            success,
            f"{passed_tests}/{len(test_cases)} tests passed",
        )

    def test_karaoke_processing(self) -> bool:
        """Test karaoke processing functionality"""
        try:
            test_data = {
                "url": "https://www.youtube.com/watch?v=test_video",
                "quality": "high",
            }

            start_time = time.time()
            response = requests.post(
                f"{self.base_url}/process-karaoke",
                json=test_data,
                headers={"Content-Type": "application/json"},
                timeout=15,
            )
            processing_time = time.time() - start_time

            if response.status_code == 200:
                data = response.json()

                # Validate response structure
                required_fields = ["success", "karaoke_url", "quality_metrics"]
                has_required = all(field in data for field in required_fields)

                # Validate quality metrics
                metrics = data.get("quality_metrics", {})
                has_metrics = all(
                    metric in metrics
                    for metric in [
                        "vocal_suppression",
                        "signal_quality",
                        "sync_accuracy",
                    ]
                )

                # Check processing time is reasonable
                reasonable_time = processing_time < 5  # Should be fast for demo

                all_valid = has_required and has_metrics and reasonable_time
                return self.log_test(
                    "Karaoke Processing",
                    all_valid,
                    f"Time: {processing_time:.2f}s, Metrics: {len(metrics)}",
                )
            else:
                return self.log_test(
                    "Karaoke Processing", False, f"HTTP {response.status_code}"
                )

        except Exception as e:
            return self.log_test("Karaoke Processing", False, str(e))

    def test_url_validation(self) -> bool:
        """Test URL validation functionality"""
        test_urls = [
            ("https://youtube.com/watch?v=valid", True, "Valid YouTube URL"),
            (
                "https://www.youtube.com/watch?v=valid",
                True,
                "Valid www.youtube.com URL",
            ),
            ("https://evil.com/steal-data", False, "Invalid domain"),
            ("javascript:alert('xss')", False, "JavaScript URL"),
            ("not-a-url", False, "Invalid URL format"),
        ]

        passed_tests = 0
        for url, should_pass, description in test_urls:
            try:
                response = requests.post(
                    f"{self.base_url}/correct-lyrics",
                    json={"url": url},
                    headers={"Content-Type": "application/json"},
                    timeout=5,
                )

                request_passed = response.status_code == 200

                if should_pass == request_passed:
                    passed_tests += 1
                    print(f"  ✅ {description}: Expected result")
                else:
                    print(
                        f"  ❌ {description}: Unexpected result (status: {response.status_code})"
                    )

            except Exception as e:
                if not should_pass:
                    passed_tests += 1
                    print(f"  ✅ {description}: Correctly rejected")
                else:
                    print(f"  ❌ {description}: Unexpected error - {e}")

        success = passed_tests == len(test_urls)
        return self.log_test(
            "URL Validation", success, f"{passed_tests}/{len(test_urls)} tests passed"
        )

    def test_vietnamese_features(self) -> bool:
        """Test Vietnamese-specific features"""
        try:
            # Test Vietnamese lyrics processing
            vietnamese_test = {
                "url": "https://youtube.com/watch?v=vietnamese_song",
                "language": "vi",
            }

            response = requests.post(
                f"{self.base_url}/correct-lyrics",
                json=vietnamese_test,
                headers={"Content-Type": "application/json"},
                timeout=10,
            )

            if response.status_code == 200:
                data = response.json()

                # Check for Vietnamese content
                has_vietnamese = False
                lyrics = data.get("corrected_lyrics", [])

                for lyric in lyrics:
                    text = lyric.get("text", "")
                    # Check for Vietnamese characters
                    vietnamese_chars = "àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ"
                    if any(char in text.lower() for char in vietnamese_chars):
                        has_vietnamese = True
                        break

                # Check language tag
                language_correct = data.get("language") == "vi"

                success = has_vietnamese or language_correct
                return self.log_test(
                    "Vietnamese Features",
                    success,
                    f"Vietnamese text: {has_vietnamese}, Language: {data.get('language')}",
                )
            else:
                return self.log_test(
                    "Vietnamese Features", False, f"HTTP {response.status_code}"
                )

        except Exception as e:
            return self.log_test("Vietnamese Features", False, str(e))

    def test_cors_support(self) -> bool:
        """Test CORS support for web app integration"""
        try:
            # Test preflight request
            response = requests.options(
                f"{self.base_url}/correct-lyrics",
                headers={
                    "Origin": "https://aikara-web-app.vercel.app",
                    "Access-Control-Request-Method": "POST",
                    "Access-Control-Request-Headers": "Content-Type",
                },
                timeout=5,
            )

            cors_headers_present = (
                "Access-Control-Allow-Origin" in response.headers
                and "Access-Control-Allow-Methods" in response.headers
            )

            return self.log_test(
                "CORS Support",
                cors_headers_present,
                f"Status: {response.status_code}, Headers: {cors_headers_present}",
            )

        except Exception as e:
            return self.log_test("CORS Support", False, str(e))

    def run_all_tests(self) -> Dict[str, Any]:
        """Run all tests and return results"""
        print("🧪 Starting AiKara Functionality Tests")
        print("=" * 50)

        # Run all test methods
        tests = [
            self.test_server_health,
            self.test_server_status,
            self.test_lyrics_correction,
            self.test_karaoke_processing,
            self.test_url_validation,
            self.test_vietnamese_features,
            self.test_cors_support,
        ]

        for test in tests:
            try:
                test()
            except Exception as e:
                logger.error(f"Test {test.__name__} failed with exception: {e}")
                self.log_test(test.__name__, False, f"Exception: {e}")
            print()  # Add spacing between tests

        # Calculate results
        passed = sum(1 for result in self.test_results if result["passed"])
        total = len(self.test_results)
        percentage = (passed / total) * 100 if total > 0 else 0

        # Summary
        print("=" * 50)
        print(f"📊 Test Results: {passed}/{total} tests passed ({percentage:.0f}%)")

        if percentage >= 90:
            print("🎉 AIKARA TESTS PASSED - System is functioning properly!")
            status = "excellent"
        elif percentage >= 70:
            print("⚠️  AIKARA TESTS PARTIAL - Most features working")
            status = "good"
        else:
            print("❌ AIKARA TESTS FAILED - Critical issues found")
            status = "poor"

        return {
            "total_tests": total,
            "passed_tests": passed,
            "percentage": percentage,
            "status": status,
            "results": self.test_results,
            "timestamp": time.time(),
        }


def main():
    """Main test runner"""
    tester = AiKaraTestSuite()
    results = tester.run_all_tests()

    # Save results to file
    with open("aikara_test_results.json", "w") as f:
        json.dump(results, f, indent=2)

    print(f"\n📄 Test results saved to: aikara_test_results.json")

    return results["status"] == "excellent"


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
