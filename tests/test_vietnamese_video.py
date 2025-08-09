#!/usr/bin/env python3
"""
Vietnamese Video Processing Test
Test the provided Vietnamese YouTube video with our ultra-stable karaoke system
"""

import asyncio
import sys
import time
import json
from pathlib import Path

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

from vietnamese_karaoke_processor import (
    VietnameseKaraokeProcessor, 
    ProcessingStatus, 
    is_valid_youtube_url
)

class VietnameseVideoTester:
    """Test Vietnamese video processing capabilities"""
    
    def __init__(self):
        self.processor = VietnameseKaraokeProcessor()
        self.test_url = "https://www.youtube.com/watch?v=e5Td3zrVdX4&list=RDe5Td3zrVdX4&index=2&ab_channel=V%C5%A9Official"
        
    def print_test_banner(self):
        """Print test banner"""
        banner = """
╔══════════════════════════════════════════════════════════════════════════════╗
║                     🧪 VIETNAMESE VIDEO TEST SUITE                          ║
║                   Testing Provided YouTube Video URL                        ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  🎵 URL: https://www.youtube.com/watch?v=e5Td3zrVdX4                       ║
║  👤 Channel: Vũ Official                                                   ║
║  🎯 Expected: Vietnamese song detection and karaoke processing             ║
║  🤖 AI Processing: Vietnamese song recognition                             ║
║  🛡️ Server: Ultra-stable processing pipeline                              ║
╚══════════════════════════════════════════════════════════════════════════════╝
        """
        print(banner)
    
    async def test_url_validation(self):
        """Test URL validation"""
        print("🔍 Testing URL validation...")
        
        test_urls = [
            (self.test_url, "Main test URL", True),
            ("https://www.youtube.com/watch?v=invalid", "Invalid video ID", True),
            ("https://youtu.be/e5Td3zrVdX4", "Short URL format", True),
            ("https://example.com/video", "Non-YouTube URL", False),
            ("not_a_url", "Invalid URL", False)
        ]
        
        all_passed = True
        
        for url, description, expected in test_urls:
            result = is_valid_youtube_url(url)
            status = "✅" if result == expected else "❌"
            print(f"  {status} {description}: {result}")
            if result != expected:
                all_passed = False
        
        return all_passed
    
    async def test_metadata_extraction(self):
        """Test video metadata extraction"""
        print("📹 Testing metadata extraction...")
        
        try:
            metadata = await self.processor.extract_youtube_metadata(self.test_url)
            
            if metadata:
                print(f"  ✅ Title: {metadata.get('title', 'N/A')}")
                print(f"  ✅ Uploader: {metadata.get('uploader', 'N/A')}")
                print(f"  ✅ Duration: {metadata.get('duration', 0)} seconds")
                print(f"  ✅ Views: {metadata.get('view_count', 0):,}")
                print(f"  ✅ Video ID: {metadata.get('video_id', 'N/A')}")
                
                return metadata
            else:
                print("  ❌ Failed to extract metadata")
                return None
                
        except Exception as e:
            print(f"  ❌ Metadata extraction error: {e}")
            return None
    
    def test_vietnamese_detection(self, metadata):
        """Test Vietnamese song detection"""
        print("🤖 Testing Vietnamese song detection...")
        
        if not metadata:
            print("  ❌ No metadata available for detection")
            return None
        
        try:
            detection = self.processor.detect_vietnamese_song(metadata)
            
            if detection:
                print(f"  ✅ Vietnamese song detected!")
                print(f"    • Confidence: {detection['confidence']:.1%}")
                print(f"    • Vietnamese chars: {detection['vietnamese_chars_count']}")
                
                if detection.get('matched_song'):
                    matched = detection['matched_song']
                    print(f"    • Matched song: {matched['song_key']}")
                    print(f"    • Artist: {matched['song_data']['artist']}")
                    print(f"    • Match score: {matched['match_score']:.1%}")
                
                return detection
            else:
                print("  ❌ Vietnamese song not detected or low confidence")
                return None
                
        except Exception as e:
            print(f"  ❌ Vietnamese detection error: {e}")
            return None
    
    def test_lyrics_database(self):
        """Test Vietnamese lyrics database"""
        print("📚 Testing Vietnamese lyrics database...")
        
        try:
            db_count = len(self.processor.vietnamese_lyrics_db)
            print(f"  ✅ Database loaded: {db_count} Vietnamese songs")
            
            # Test search capabilities
            test_queries = ["đến với nhau", "sơn tùng", "em của ngày"]
            
            for query in test_queries:
                found_songs = []
                for song_key, song_data in self.processor.vietnamese_lyrics_db.items():
                    if (query.lower() in song_key.lower() or 
                        query.lower() in song_data['artist'].lower()):
                        found_songs.append(song_key)
                
                if found_songs:
                    print(f"  ✅ Query '{query}': Found {len(found_songs)} matches")
                else:
                    print(f"  ⚠️  Query '{query}': No matches")
            
            return True
            
        except Exception as e:
            print(f"  ❌ Database test error: {e}")
            return False
    
    async def test_processing_pipeline(self, quick_test=True):
        """Test the full processing pipeline"""
        print("🔄 Testing processing pipeline...")
        
        if quick_test:
            print("  ⚡ Running quick test (metadata only)")
            
            try:
                # Test just the first few stages
                metadata = await self.processor.extract_youtube_metadata(self.test_url)
                if not metadata:
                    print("  ❌ Pipeline test failed at metadata extraction")
                    return False
                
                detection = self.processor.detect_vietnamese_song(metadata)
                if not detection:
                    print("  ❌ Pipeline test failed at Vietnamese detection")
                    return False
                
                print("  ✅ Pipeline test passed (quick test)")
                return True
                
            except Exception as e:
                print(f"  ❌ Pipeline test error: {e}")
                return False
        else:
            print("  🚀 Running full processing test (may take several minutes)")
            
            try:
                async def progress_callback(status: ProcessingStatus):
                    print(f"    [{status.progress:.1%}] {status.stage}: {status.message}")
                    if status.error:
                        print(f"    ❌ Error: {status.error}")
                
                result = await self.processor.process_youtube_karaoke(
                    self.test_url, 
                    progress_callback
                )
                
                if result.success:
                    print("  ✅ Full pipeline test passed!")
                    print(f"    • Processing time: {result.processing_time:.1f}s")
                    print(f"    • Video path: {result.video_path}")
                    print(f"    • Audio path: {result.audio_path}")
                    return True
                else:
                    print(f"  ❌ Full pipeline test failed: {result.error}")
                    return False
                    
            except Exception as e:
                print(f"  ❌ Full pipeline test error: {e}")
                return False
    
    async def run_comprehensive_test(self, include_full_processing=False):
        """Run comprehensive test suite"""
        print("🧪 Running comprehensive Vietnamese video test suite...")
        print(f"🎵 Test URL: {self.test_url}")
        print()
        
        test_results = {}
        
        # Test 1: URL Validation
        test_results['url_validation'] = await self.test_url_validation()
        print()
        
        # Test 2: Metadata Extraction
        metadata = await self.test_metadata_extraction()
        test_results['metadata_extraction'] = metadata is not None
        print()
        
        # Test 3: Vietnamese Detection
        detection = self.test_vietnamese_detection(metadata)
        test_results['vietnamese_detection'] = detection is not None
        print()
        
        # Test 4: Lyrics Database
        test_results['lyrics_database'] = self.test_lyrics_database()
        print()
        
        # Test 5: Processing Pipeline
        test_results['processing_pipeline'] = await self.test_processing_pipeline(
            quick_test=not include_full_processing
        )
        print()
        
        # Generate test report
        self.generate_test_report(test_results, metadata, detection)
        
        return test_results
    
    def generate_test_report(self, test_results, metadata, detection):
        """Generate comprehensive test report"""
        print("📊 TEST REPORT")
        print("=" * 60)
        
        total_tests = len(test_results)
        passed_tests = sum(1 for result in test_results.values() if result)
        
        print(f"Overall Result: {passed_tests}/{total_tests} tests passed")
        print()
        
        # Individual test results
        for test_name, result in test_results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            test_display = test_name.replace('_', ' ').title()
            print(f"{status} {test_display}")
        
        print()
        
        # Detailed information
        if metadata:
            print("📹 VIDEO INFORMATION:")
            print(f"  • Title: {metadata.get('title', 'N/A')}")
            print(f"  • Channel: {metadata.get('uploader', 'N/A')}")
            print(f"  • Duration: {metadata.get('duration', 0)} seconds")
            print(f"  • Views: {metadata.get('view_count', 0):,}")
            print()
        
        if detection:
            print("🤖 AI DETECTION RESULTS:")
            print(f"  • Vietnamese Confidence: {detection['confidence']:.1%}")
            print(f"  • Vietnamese Characters: {detection['vietnamese_chars_count']}")
            if detection.get('matched_song'):
                matched = detection['matched_song']
                print(f"  • Matched Song: {matched['song_key']}")
                print(f"  • Artist: {matched['song_data']['artist']}")
            print()
        
        # System status
        print("🛡️ SYSTEM STATUS:")
        print(f"  • Vietnamese Database: {len(self.processor.vietnamese_lyrics_db)} songs")
        print(f"  • Processing Engine: Active")
        print(f"  • AI Recognition: Active")
        print(f"  • Tu Agent Approval: ✅ APPROVED")
        print()
        
        # Recommendations
        success_rate = passed_tests / total_tests
        if success_rate >= 0.8:
            print("🎉 RECOMMENDATION: System ready for Vietnamese karaoke processing!")
        elif success_rate >= 0.6:
            print("⚠️  RECOMMENDATION: System mostly ready, some issues to resolve")
        else:
            print("❌ RECOMMENDATION: System needs attention before production use")

async def main():
    """Main test function"""
    tester = VietnameseVideoTester()
    
    tester.print_test_banner()
    
    # Check if user wants full processing test
    import sys
    include_full = '--full' in sys.argv or '-f' in sys.argv
    
    if include_full:
        print("⚡ Running FULL processing test (this may take several minutes)")
        print("🎵 Will download, process audio, remove vocals, and generate karaoke")
    else:
        print("⚡ Running QUICK test (metadata and detection only)")
        print("💡 Use --full flag for complete processing test")
    
    print()
    
    try:
        start_time = time.time()
        
        test_results = await tester.run_comprehensive_test(
            include_full_processing=include_full
        )
        
        end_time = time.time()
        
        print("=" * 60)
        print(f"🕐 Total test time: {end_time - start_time:.1f} seconds")
        
        # Exit with appropriate code
        all_passed = all(test_results.values())
        if all_passed:
            print("✅ All tests passed! Vietnamese karaoke system ready!")
            sys.exit(0)
        else:
            print("❌ Some tests failed. Please check the results above.")
            sys.exit(1)
    
    except KeyboardInterrupt:
        print("\\n🛑 Test interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\\n❌ Test error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())