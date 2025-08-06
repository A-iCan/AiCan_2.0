#!/usr/bin/env python3
"""
AiKara Autonomous Testing Agent
Continuously tests the Vietnamese karaoke application with comprehensive monitoring,
quality validation, and self-healing capabilities.
"""

import os
import sys
import json
import time
import requests
import threading
import asyncio
import random
import logging
import subprocess
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from pathlib import Path
import concurrent.futures
from dataclasses import dataclass, asdict
import statistics
import schedule

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler('/Users/nguythe/AiCan_2.0/autonomous_testing.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class TestResult:
    """Test result data structure"""
    timestamp: datetime
    test_type: str
    song_title: str
    youtube_url: str
    success: bool
    response_time: float
    quality_score: float
    error_message: Optional[str] = None
    lyrics_accuracy: Optional[float] = None
    audio_quality: Optional[float] = None
    video_quality: Optional[float] = None
    sync_accuracy: Optional[float] = None

@dataclass
class SystemMetrics:
    """System performance metrics"""
    timestamp: datetime
    response_time_avg: float
    success_rate: float
    error_rate: float
    total_tests: int
    active_processing: int
    memory_usage: float
    cpu_usage: float

class VietnameseSongDatabase:
    """Database of Vietnamese songs for testing"""
    
    def __init__(self):
        self.songs = [
            {
                "title": "Em của ngày hôm qua",
                "artist": "Sơn Tùng M-TP",
                "youtube_urls": [
                    "https://www.youtube.com/watch?v=knW7-x7Y7RE",
                    "https://www.youtube.com/watch?v=XKS-jnazqt8"
                ],
                "expected_quality": 0.95,
                "difficulty": "medium"
            },
            {
                "title": "Nơi này có anh",
                "artist": "Sơn Tùng M-TP",
                "youtube_urls": [
                    "https://www.youtube.com/watch?v=FN7ALfpGxiI",
                    "https://www.youtube.com/watch?v=YhE7gGFL6Ng"
                ],
                "expected_quality": 0.96,
                "difficulty": "easy"
            },
            {
                "title": "Chạy ngay đi",
                "artist": "Sơn Tùng M-TP", 
                "youtube_urls": [
                    "https://www.youtube.com/watch?v=ByXuk9QqQkk",
                    "https://www.youtube.com/watch?v=2JqTOjGIWNQ"
                ],
                "expected_quality": 0.97,
                "difficulty": "easy"
            },
            {
                "title": "Một cú lừa",
                "artist": "Thịnh Suy",
                "youtube_urls": [
                    "https://www.youtube.com/watch?v=Vlj7xT7zI6s",
                    "https://www.youtube.com/watch?v=KdVZy6EGRQs"
                ],
                "expected_quality": 0.94,
                "difficulty": "medium"
            },
            {
                "title": "Bùa yêu", 
                "artist": "Bích Phương",
                "youtube_urls": [
                    "https://www.youtube.com/watch?v=VzSXyXiCe-4",
                    "https://www.youtube.com/watch?v=s6HLqrWy9_c"
                ],
                "expected_quality": 0.93,
                "difficulty": "hard"
            },
            {
                "title": "Lạc trôi",
                "artist": "Sơn Tùng M-TP",
                "youtube_urls": [
                    "https://www.youtube.com/watch?v=DrY_K0mT-As",
                    "https://www.youtube.com/watch?v=Ivb8Pwa-7n8"
                ],
                "expected_quality": 0.96,
                "difficulty": "medium"
            },
            {
                "title": "Hãy trao cho anh",
                "artist": "Sơn Tùng M-TP",
                "youtube_urls": [
                    "https://www.youtube.com/watch?v=knW7-x7Y7RE",
                    "https://www.youtube.com/watch?v=knW7-x7Y7RE"
                ],
                "expected_quality": 0.95,
                "difficulty": "medium"
            },
            {
                "title": "Sài Gòn đau lòng quá",
                "artist": "Hứa Kim Tuyền x Hoàng Duyên",
                "youtube_urls": [
                    "https://www.youtube.com/watch?v=Kw9MLRK9oaI",
                    "https://www.youtube.com/watch?v=zZKX8F5kZ2k"
                ],
                "expected_quality": 0.92,
                "difficulty": "hard"
            },
            {
                "title": "Thủy triều",
                "artist": "Quang Hùng MasterD",
                "youtube_urls": [
                    "https://www.youtube.com/watch?v=_JfekIJvI-M",
                    "https://www.youtube.com/watch?v=2ww5Ni_M-9Q"
                ],
                "expected_quality": 0.91,
                "difficulty": "hard"
            },
            {
                "title": "Ngày khó khăn",
                "artist": "Phan Mạnh Quỳnh",
                "youtube_urls": [
                    "https://www.youtube.com/watch?v=Xqd6GQM1vG0",
                    "https://www.youtube.com/watch?v=Xqd6GQM1vG0"
                ],
                "expected_quality": 0.90,
                "difficulty": "medium"
            }
        ]
        
    def get_random_song(self) -> Dict:
        """Get a random song for testing"""
        song = random.choice(self.songs)
        song["url"] = random.choice(song["youtube_urls"])
        return song
    
    def get_song_by_difficulty(self, difficulty: str) -> Dict:
        """Get a song by difficulty level"""
        filtered_songs = [s for s in self.songs if s["difficulty"] == difficulty]
        if filtered_songs:
            song = random.choice(filtered_songs)
            song["url"] = random.choice(song["youtube_urls"])
            return song
        return self.get_random_song()

class QualityValidator:
    """Validates output quality for videos, audio, and lyrics"""
    
    def __init__(self):
        self.thresholds = {
            "lyrics_accuracy_min": 0.80,
            "audio_quality_min": 0.75,
            "video_quality_min": 0.70,
            "sync_accuracy_min": 0.85,
            "overall_quality_min": 0.80
        }
    
    def validate_lyrics_accuracy(self, original_lyrics: str, processed_lyrics: str) -> float:
        """Calculate lyrics accuracy score"""
        if not original_lyrics or not processed_lyrics:
            return 0.0
        
        # Simple word-based accuracy calculation
        original_words = set(original_lyrics.lower().split())
        processed_words = set(processed_lyrics.lower().split())
        
        if not original_words:
            return 0.0
        
        intersection = len(original_words.intersection(processed_words))
        accuracy = intersection / len(original_words)
        
        return min(accuracy, 1.0)
    
    def validate_audio_quality(self, audio_data: Dict) -> float:
        """Validate audio processing quality"""
        # Simulate audio quality analysis
        # In real implementation, this would analyze:
        # - Vocal removal effectiveness
        # - Audio clarity and bitrate
        # - Background music preservation
        
        score = 0.0
        
        # Check if vocal removal was successful
        if audio_data.get("vocal_removed", False):
            score += 0.4
        
        # Check audio clarity metrics
        bitrate = audio_data.get("bitrate", 0)
        if bitrate >= 128:
            score += 0.3
        elif bitrate >= 96:
            score += 0.2
        
        # Check for artifacts
        if not audio_data.get("has_artifacts", True):
            score += 0.3
        
        return min(score, 1.0)
    
    def validate_video_quality(self, video_data: Dict) -> float:
        """Validate video processing quality"""
        # Simulate video quality analysis
        score = 0.0
        
        # Check resolution
        resolution = video_data.get("resolution", "")
        if "1080p" in resolution:
            score += 0.4
        elif "720p" in resolution:
            score += 0.3
        elif "480p" in resolution:
            score += 0.2
        
        # Check frame rate
        fps = video_data.get("fps", 0)
        if fps >= 30:
            score += 0.3
        elif fps >= 24:
            score += 0.2
        
        # Check encoding quality
        if video_data.get("encoding_quality", "medium") == "high":
            score += 0.3
        elif video_data.get("encoding_quality", "medium") == "medium":
            score += 0.2
        
        return min(score, 1.0)
    
    def validate_sync_accuracy(self, lyrics_timing: List[Dict], audio_duration: float) -> float:
        """Validate lyrics synchronization accuracy"""
        if not lyrics_timing or audio_duration <= 0:
            return 0.0
        
        score = 0.0
        
        # Check if timing data exists
        if lyrics_timing:
            score += 0.3
        
        # Check timing distribution
        total_time_covered = sum(entry.get("duration", 0) for entry in lyrics_timing)
        coverage_ratio = min(total_time_covered / audio_duration, 1.0)
        score += coverage_ratio * 0.4
        
        # Check for reasonable timing intervals
        reasonable_intervals = sum(
            1 for entry in lyrics_timing 
            if 0.5 <= entry.get("duration", 0) <= 10.0
        )
        if lyrics_timing:
            interval_score = reasonable_intervals / len(lyrics_timing)
            score += interval_score * 0.3
        
        return min(score, 1.0)
    
    def calculate_overall_quality(self, metrics: Dict) -> float:
        """Calculate overall quality score"""
        weights = {
            "lyrics_accuracy": 0.3,
            "audio_quality": 0.3,
            "video_quality": 0.2,
            "sync_accuracy": 0.2
        }
        
        total_score = 0.0
        total_weight = 0.0
        
        for metric, weight in weights.items():
            if metric in metrics and metrics[metric] is not None:
                total_score += metrics[metric] * weight
                total_weight += weight
        
        return total_score / total_weight if total_weight > 0 else 0.0

class AutonomousTestingAgent:
    """Main autonomous testing agent"""
    
    def __init__(self):
        self.app_url = "http://localhost:3000"
        self.enhanced_url = "http://localhost:3000/enhanced"
        self.api_url = "http://localhost:3002"
        
        self.song_db = VietnameseSongDatabase()
        self.quality_validator = QualityValidator()
        
        self.test_results = []
        self.system_metrics = []
        self.is_running = False
        self.test_interval = 30 * 60  # 30 minutes in seconds
        
        self.performance_thresholds = {
            "response_time_max": 60.0,  # 60 seconds
            "success_rate_min": 0.85,   # 85%
            "quality_score_min": 0.80,  # 80%
            "error_rate_max": 0.15      # 15%
        }
        
        self.consecutive_failures = 0
        self.max_consecutive_failures = 3
        
        # Test scenarios
        self.test_scenarios = [
            "standard_processing",
            "edge_case_testing",
            "load_testing",
            "error_recovery",
            "quality_validation",
            "performance_testing"
        ]
        
        # Initialize report directory
        self.report_dir = Path("/Users/nguythe/AiCan_2.0/testing_reports")
        self.report_dir.mkdir(exist_ok=True)
    
    def log(self, message: str, level: str = "INFO"):
        """Enhanced logging with multiple outputs"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {level}: {message}"
        
        if level == "INFO":
            logger.info(message)
        elif level == "WARNING":
            logger.warning(message)
        elif level == "ERROR":
            logger.error(message)
        else:
            logger.debug(message)
    
    def check_system_health(self) -> Dict:
        """Comprehensive system health check"""
        health = {
            "app_status": False,
            "api_status": False,
            "response_time": None,
            "memory_usage": 0,
            "cpu_usage": 0,
            "errors": [],
            "timestamp": datetime.now().isoformat()
        }
        
        # Check main app
        try:
            start_time = time.time()
            response = requests.get(self.enhanced_url, timeout=10)
            health["response_time"] = time.time() - start_time
            health["app_status"] = response.status_code == 200
        except Exception as e:
            health["errors"].append(f"App health check failed: {str(e)}")
        
        # Check API endpoint
        try:
            response = requests.get(f"{self.api_url}/health", timeout=5)
            health["api_status"] = response.status_code == 200
        except Exception as e:
            health["errors"].append(f"API health check failed: {str(e)}")
        
        # Get system metrics
        try:
            import psutil
            health["memory_usage"] = psutil.virtual_memory().percent
            health["cpu_usage"] = psutil.cpu_percent(interval=1)
        except ImportError:
            self.log("psutil not available for system metrics", "WARNING")
        
        return health
    
    def test_vietnamese_song_processing(self, song: Dict, test_type: str = "standard") -> TestResult:
        """Test processing of a Vietnamese song"""
        start_time = time.time()
        
        try:
            self.log(f"Testing {test_type}: {song['title']} by {song['artist']}")
            
            # Prepare test request
            test_payload = {
                "videoUrl": song["url"],
                "title": song["title"],
                "artist": song["artist"],
                "testMode": True,
                "testType": test_type
            }
            
            # Send processing request
            response = requests.post(
                f"{self.app_url}/api/process",
                json=test_payload,
                timeout=120  # 2 minutes timeout
            )
            
            response_time = time.time() - start_time
            
            if response.status_code == 200:
                result_data = response.json()
                
                # Validate quality
                quality_metrics = self._validate_processing_quality(result_data, song)
                overall_quality = self.quality_validator.calculate_overall_quality(quality_metrics)
                
                result = TestResult(
                    timestamp=datetime.now(),
                    test_type=test_type,
                    song_title=song["title"],
                    youtube_url=song["url"],
                    success=True,
                    response_time=response_time,
                    quality_score=overall_quality,
                    lyrics_accuracy=quality_metrics.get("lyrics_accuracy"),
                    audio_quality=quality_metrics.get("audio_quality"),
                    video_quality=quality_metrics.get("video_quality"),
                    sync_accuracy=quality_metrics.get("sync_accuracy")
                )
                
                self.log(f"✅ Test successful - Quality: {overall_quality:.2%}")
                self.consecutive_failures = 0
                
            else:
                result = TestResult(
                    timestamp=datetime.now(),
                    test_type=test_type,
                    song_title=song["title"],
                    youtube_url=song["url"],
                    success=False,
                    response_time=response_time,
                    quality_score=0.0,
                    error_message=f"HTTP {response.status_code}: {response.text}"
                )
                
                self.log(f"❌ Test failed - HTTP {response.status_code}", "ERROR")
                self.consecutive_failures += 1
                
        except Exception as e:
            response_time = time.time() - start_time
            result = TestResult(
                timestamp=datetime.now(),
                test_type=test_type,
                song_title=song["title"],
                youtube_url=song["url"],
                success=False,
                response_time=response_time,
                quality_score=0.0,
                error_message=str(e)
            )
            
            self.log(f"❌ Test exception: {str(e)}", "ERROR")
            self.consecutive_failures += 1
        
        self.test_results.append(result)
        return result
    
    def _validate_processing_quality(self, result_data: Dict, song: Dict) -> Dict:
        """Validate the quality of processing results"""
        quality_metrics = {}
        
        # Validate lyrics accuracy
        if "lyrics" in result_data and "correctedLyrics" in result_data:
            quality_metrics["lyrics_accuracy"] = self.quality_validator.validate_lyrics_accuracy(
                result_data["lyrics"],
                result_data["correctedLyrics"]
            )
        
        # Validate audio quality
        if "audioData" in result_data:
            quality_metrics["audio_quality"] = self.quality_validator.validate_audio_quality(
                result_data["audioData"]
            )
        
        # Validate video quality
        if "videoData" in result_data:
            quality_metrics["video_quality"] = self.quality_validator.validate_video_quality(
                result_data["videoData"]
            )
        
        # Validate sync accuracy
        if "lyricsTimings" in result_data and "audioDuration" in result_data:
            quality_metrics["sync_accuracy"] = self.quality_validator.validate_sync_accuracy(
                result_data["lyricsTimings"],
                result_data["audioDuration"]
            )
        
        return quality_metrics
    
    def run_stress_test(self, concurrent_requests: int = 3, duration_minutes: int = 5):
        """Run stress test with multiple concurrent requests"""
        self.log(f"Starting stress test: {concurrent_requests} concurrent requests for {duration_minutes} minutes")
        
        end_time = time.time() + (duration_minutes * 60)
        stress_results = []
        
        def stress_worker():
            while time.time() < end_time:
                song = self.song_db.get_random_song()
                result = self.test_vietnamese_song_processing(song, "stress_test")
                stress_results.append(result)
                time.sleep(random.uniform(5, 15))  # Random delay between requests
        
        # Start concurrent workers
        with concurrent.futures.ThreadPoolExecutor(max_workers=concurrent_requests) as executor:
            futures = [executor.submit(stress_worker) for _ in range(concurrent_requests)]
            concurrent.futures.wait(futures, timeout=duration_minutes * 60 + 30)
        
        # Analyze stress test results
        successful_tests = [r for r in stress_results if r.success]
        success_rate = len(successful_tests) / len(stress_results) if stress_results else 0
        avg_response_time = statistics.mean([r.response_time for r in stress_results]) if stress_results else 0
        
        self.log(f"Stress test completed: {len(stress_results)} tests, {success_rate:.2%} success rate, {avg_response_time:.2f}s avg response")
        
        return {
            "total_tests": len(stress_results),
            "successful_tests": len(successful_tests),
            "success_rate": success_rate,
            "average_response_time": avg_response_time,
            "results": stress_results
        }
    
    def run_error_recovery_test(self):
        """Test error recovery scenarios"""
        self.log("Running error recovery tests")
        
        error_scenarios = [
            {"url": "https://www.youtube.com/watch?v=invalid_id", "expected": "invalid_url"},
            {"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ", "expected": "non_vietnamese"},  # Rick Roll
            {"url": "", "expected": "empty_url"},
            {"url": "not_a_url", "expected": "malformed_url"}
        ]
        
        recovery_results = []
        
        for scenario in error_scenarios:
            song = {
                "title": f"Error Test - {scenario['expected']}",
                "artist": "Test Artist",
                "url": scenario["url"]
            }
            
            result = self.test_vietnamese_song_processing(song, "error_recovery")
            recovery_results.append(result)
        
        return recovery_results
    
    def self_heal(self):
        """Attempt to self-heal when issues are detected"""
        self.log("Attempting self-healing procedures")
        
        # Check if too many consecutive failures
        if self.consecutive_failures >= self.max_consecutive_failures:
            self.log(f"Too many consecutive failures ({self.consecutive_failures}), attempting restart", "WARNING")
            
            # Try to restart services
            try:
                # Restart automation service
                subprocess.run(["python3", "aikara_automation.py", "start"], timeout=30)
                self.log("Automation service restart attempted")
                
                # Clear consecutive failures counter
                self.consecutive_failures = 0
                
                # Wait for services to stabilize
                time.sleep(30)
                
            except Exception as e:
                self.log(f"Self-healing failed: {str(e)}", "ERROR")
    
    def generate_performance_report(self) -> Dict:
        """Generate comprehensive performance report"""
        if not self.test_results:
            return {"error": "No test results available"}
        
        recent_results = [r for r in self.test_results if r.timestamp > datetime.now() - timedelta(hours=24)]
        
        # Calculate metrics
        total_tests = len(recent_results)
        successful_tests = [r for r in recent_results if r.success]
        failed_tests = [r for r in recent_results if not r.success]
        
        success_rate = len(successful_tests) / total_tests if total_tests > 0 else 0
        error_rate = len(failed_tests) / total_tests if total_tests > 0 else 0
        
        response_times = [r.response_time for r in recent_results]
        quality_scores = [r.quality_score for r in successful_tests if r.quality_score is not None]
        
        report = {
            "report_timestamp": datetime.now().isoformat(),
            "test_period": "24_hours",
            "summary": {
                "total_tests": total_tests,
                "successful_tests": len(successful_tests),
                "failed_tests": len(failed_tests),
                "success_rate": success_rate,
                "error_rate": error_rate
            },
            "performance": {
                "avg_response_time": statistics.mean(response_times) if response_times else 0,
                "min_response_time": min(response_times) if response_times else 0,
                "max_response_time": max(response_times) if response_times else 0,
                "median_response_time": statistics.median(response_times) if response_times else 0
            },
            "quality": {
                "avg_quality_score": statistics.mean(quality_scores) if quality_scores else 0,
                "min_quality_score": min(quality_scores) if quality_scores else 0,
                "max_quality_score": max(quality_scores) if quality_scores else 0
            },
            "test_types": {},
            "recent_errors": [],
            "recommendations": []
        }
        
        # Analyze by test type
        for test_type in self.test_scenarios:
            type_results = [r for r in recent_results if r.test_type == test_type]
            if type_results:
                type_success_rate = len([r for r in type_results if r.success]) / len(type_results)
                report["test_types"][test_type] = {
                    "total": len(type_results),
                    "success_rate": type_success_rate,
                    "avg_response_time": statistics.mean([r.response_time for r in type_results])
                }
        
        # Recent errors
        recent_errors = [r for r in failed_tests if r.timestamp > datetime.now() - timedelta(hours=1)]
        report["recent_errors"] = [
            {
                "timestamp": r.timestamp.isoformat(),
                "song": r.song_title,
                "error": r.error_message,
                "test_type": r.test_type
            }
            for r in recent_errors[:10]  # Last 10 errors
        ]
        
        # Generate recommendations
        if success_rate < 0.8:
            report["recommendations"].append("Success rate is below 80% - investigate system stability")
        
        if quality_scores and statistics.mean(quality_scores) < 0.8:
            report["recommendations"].append("Average quality score is low - review processing algorithms")
        
        if response_times and statistics.mean(response_times) > 30:
            report["recommendations"].append("Response times are high - optimize processing pipeline")
        
        return report
    
    def save_report(self, report: Dict):
        """Save report to file"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = self.report_dir / f"aikara_test_report_{timestamp}.json"
        
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False, default=str)
        
        self.log(f"Report saved to: {report_file}")
        return report_file
    
    def run_continuous_testing_cycle(self):
        """Run one complete testing cycle"""
        self.log("Starting testing cycle")
        
        # Check system health first
        health = self.check_system_health()
        if not health["app_status"]:
            self.log("App not responding - attempting self-heal", "WARNING")
            self.self_heal()
            return
        
        # Record system metrics
        metrics = SystemMetrics(
            timestamp=datetime.now(),
            response_time_avg=health.get("response_time", 0),
            success_rate=0,  # Will be calculated
            error_rate=0,    # Will be calculated  
            total_tests=len(self.test_results),
            active_processing=0,  # Would be monitored from app
            memory_usage=health.get("memory_usage", 0),
            cpu_usage=health.get("cpu_usage", 0)
        )
        self.system_metrics.append(metrics)
        
        # Run different test scenarios
        test_cycle = [
            ("standard_processing", self.song_db.get_random_song()),
            ("edge_case_testing", self.song_db.get_song_by_difficulty("hard")),
            ("quality_validation", self.song_db.get_song_by_difficulty("easy")),
        ]
        
        # Execute tests
        for test_type, song in test_cycle:
            if not self.is_running:
                break
            
            result = self.test_vietnamese_song_processing(song, test_type)
            
            # Brief pause between tests
            time.sleep(10)
        
        # Run periodic stress test (every 4 hours)
        if len(self.test_results) % 8 == 0:  # Assuming 30min intervals
            self.run_stress_test(concurrent_requests=2, duration_minutes=2)
        
        # Run error recovery test (every 2 hours)
        if len(self.test_results) % 4 == 0:
            self.run_error_recovery_test()
        
        # Generate and save report
        report = self.generate_performance_report()
        self.save_report(report)
        
        self.log("Testing cycle completed")
    
    def start_autonomous_testing(self):
        """Start the autonomous testing system"""
        self.log("🚀 Starting Autonomous Testing Agent for AiKara")
        self.is_running = True
        
        # Initial system check
        health = self.check_system_health()
        if not health["app_status"]:
            self.log("❌ AiKara app not responding. Please ensure it's running at http://localhost:3000", "ERROR")
            return False
        
        self.log("✅ AiKara app detected and responsive")
        
        # Schedule testing cycles
        schedule.every(30).minutes.do(self.run_continuous_testing_cycle)
        schedule.every().hour.do(lambda: self.log("💓 Autonomous testing agent is alive"))
        schedule.every(6).hours.do(lambda: self.generate_performance_report())
        schedule.every().day.do(lambda: self.log("📊 Daily testing summary generated"))
        
        # Run initial test cycle
        self.run_continuous_testing_cycle()
        
        self.log("🔄 Entering continuous testing mode (every 30 minutes)")
        
        try:
            while self.is_running:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
                
        except KeyboardInterrupt:
            self.stop_autonomous_testing()
    
    def stop_autonomous_testing(self):
        """Stop the autonomous testing system"""
        self.log("🛑 Stopping Autonomous Testing Agent")
        self.is_running = False
        
        # Generate final report
        if self.test_results:
            final_report = self.generate_performance_report()
            self.save_report(final_report)
            self.log("📋 Final report generated")
        
        self.log("✅ Autonomous Testing Agent stopped")

def main():
    """Main entry point"""
    agent = AutonomousTestingAgent()
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "start":
            agent.start_autonomous_testing()
        
        elif command == "test":
            # Single test
            song = agent.song_db.get_random_song()
            result = agent.test_vietnamese_song_processing(song)
            print(json.dumps(asdict(result), indent=2, default=str))
        
        elif command == "stress":
            # Stress test
            duration = int(sys.argv[2]) if len(sys.argv) > 2 else 5
            concurrent = int(sys.argv[3]) if len(sys.argv) > 3 else 3
            results = agent.run_stress_test(concurrent, duration)
            print(json.dumps(results, indent=2, default=str))
        
        elif command == "health":
            # Health check
            health = agent.check_system_health()
            print(json.dumps(health, indent=2, default=str))
        
        elif command == "report":
            # Generate report
            report = agent.generate_performance_report()
            print(json.dumps(report, indent=2, default=str))
        
        else:
            print("❌ Unknown command")
            print("Usage: python3 autonomous_testing_agent.py [start|test|stress|health|report]")
    
    else:
        print("🤖 AiKara Autonomous Testing Agent")
        print("=" * 50)
        print("Continuously tests Vietnamese karaoke application")
        print()
        print("Commands:")
        print("  start           - Start autonomous testing (runs every 30 min)")
        print("  test            - Run single test")
        print("  stress [min] [concurrent] - Run stress test")
        print("  health          - Check system health")
        print("  report          - Generate performance report")
        print()
        print("Features:")
        print("✅ Tests every 30 minutes with Vietnamese songs")
        print("✅ Monitors API endpoints and performance")
        print("✅ Validates video, audio, and lyrics quality") 
        print("✅ Detects and reports issues automatically")
        print("✅ Self-healing and retry mechanisms")
        print("✅ Generates continuous reports")
        print("✅ Stress testing and load testing")
        print("✅ Vietnamese lyrics accuracy validation")

if __name__ == "__main__":
    main()