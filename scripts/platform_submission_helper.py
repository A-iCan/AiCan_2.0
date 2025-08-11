#!/usr/bin/env python3
"""
Platform submission helper tools for podcast deployment.
Provides utilities for Apple Podcasts, Spotify, and YouTube submission workflows.
"""

from __future__ import annotations

import json
import sys
import webbrowser
from pathlib import Path
from typing import Dict, Any, Optional, List
from urllib.parse import quote


class PlatformSubmissionHelper:
    """Helper tools for podcast platform submission workflows."""
    
    def __init__(self):
        self.platforms = {
            "apple": {
                "name": "Apple Podcasts",
                "connect_url": "https://podcastsconnect.apple.com",
                "test_url": "https://podcasts.apple.com/us/podcast/test"
            },
            "spotify": {
                "name": "Spotify for Podcasters", 
                "connect_url": "https://podcasters.spotify.com",
                "dashboard_url": "https://podcasters.spotify.com/pod/dashboard"
            },
            "youtube": {
                "name": "YouTube Studio",
                "connect_url": "https://studio.youtube.com",
                "podcast_url": "https://studio.youtube.com/channel/podcasts"
            }
        }
    
    def validate_rss_feed(self, rss_url: str) -> Dict[str, Any]:
        """
        Validate RSS feed for podcast platform compliance.
        
        Checks common requirements across Apple, Spotify, and YouTube.
        """
        import requests
        from xml.etree import ElementTree as ET
        
        try:
            # Fetch RSS feed
            response = requests.get(rss_url, timeout=30)
            response.raise_for_status()
            
            # Parse XML
            root = ET.fromstring(response.content)
            channel = root.find('.//channel')
            
            if channel is None:
                return {"valid": False, "error": "No channel element found in RSS"}
            
            # Required elements
            required_elements = {
                "title": channel.find('title'),
                "description": channel.find('description'),
                "language": channel.find('language'),
                "link": channel.find('link')
            }
            
            # iTunes-specific elements
            itunes_ns = {"itunes": "http://www.itunes.com/dtds/podcast-1.0.dtd"}
            itunes_elements = {
                "itunes_author": channel.find('itunes:author', itunes_ns),
                "itunes_category": channel.find('itunes:category', itunes_ns),
                "itunes_image": channel.find('itunes:image', itunes_ns),
                "itunes_explicit": channel.find('itunes:explicit', itunes_ns)
            }
            
            # Episode validation
            items = channel.findall('item')
            episode_count = len(items)
            
            has_enclosures = False
            if items:
                first_item = items[0]
                enclosure = first_item.find('enclosure')
                has_enclosures = enclosure is not None
            
            # Validation results
            validation = {
                "valid": True,
                "rss_url": rss_url,
                "episode_count": episode_count,
                "has_episodes": episode_count > 0,
                "has_enclosures": has_enclosures,
                "required_elements": {},
                "itunes_elements": {},
                "warnings": [],
                "errors": []
            }
            
            # Check required elements
            for name, element in required_elements.items():
                present = element is not None and element.text
                validation["required_elements"][name] = present
                if not present:
                    validation["errors"].append(f"Missing required element: {name}")
                    validation["valid"] = False
            
            # Check iTunes elements
            for name, element in itunes_elements.items():
                present = element is not None
                validation["itunes_elements"][name] = present
                if not present:
                    validation["warnings"].append(f"Missing recommended iTunes element: {name}")
            
            # Additional checks
            if episode_count == 0:
                validation["warnings"].append("No episodes found in feed")
            elif not has_enclosures:
                validation["errors"].append("Episodes missing audio enclosures")
                validation["valid"] = False
            
            return validation
            
        except requests.RequestException as e:
            return {"valid": False, "error": f"Failed to fetch RSS feed: {e}"}
        except ET.ParseError as e:
            return {"valid": False, "error": f"Invalid XML in RSS feed: {e}"}
        except Exception as e:
            return {"valid": False, "error": f"RSS validation failed: {e}"}
    
    def test_apple_podcasts_feed(self, rss_url: str) -> Dict[str, Any]:
        """
        Generate Apple Podcasts test URL and instructions.
        
        Apple Podcasts app can test feeds before submission using:
        podcasts://aican.ai/podcast/feed.xml
        """
        # Generate test URLs
        podcasts_app_url = rss_url.replace("https://", "podcasts://").replace("http://", "podcasts://")
        
        instructions = [
            "1. Open Apple Podcasts app on iOS/macOS",
            "2. Go to Library tab",
            "3. Tap 'Edit' in top right",
            "4. Tap 'Add a Show by URL...'",
            f"5. Enter URL: {rss_url}",
            "6. Verify artwork, metadata, and audio playback",
            "7. Check episode list and descriptions"
        ]
        
        return {
            "platform": "Apple Podcasts",
            "test_url": podcasts_app_url,
            "web_test_url": f"https://podcasts.apple.com/us/podcast/test?url={quote(rss_url)}",
            "rss_url": rss_url,
            "instructions": instructions,
            "notes": [
                "Test in Apple Podcasts app before submitting to Podcasts Connect",
                "Verify artwork displays correctly at different sizes",
                "Ensure audio streams without buffering issues",
                "Check that episode metadata appears correctly"
            ]
        }
    
    def generate_spotify_submission_guide(self, rss_url: str, email: str) -> Dict[str, Any]:
        """Generate Spotify for Podcasters submission guide."""
        
        steps = [
            "1. Go to https://podcasters.spotify.com",
            "2. Sign in with Spotify account",
            "3. Click 'Claim your podcast' or 'Add your podcast'",
            "4. Choose 'I have an RSS feed'",
            f"5. Enter RSS URL: {rss_url}",
            "6. Verify podcast details and cover art",
            "7. Click 'Submit'", 
            f"8. Check email ({email}) for verification code",
            "9. Enter verification code to complete claim",
            "10. Configure podcast settings and publish"
        ]
        
        verification_note = (
            f"Spotify will send an 8-digit verification code to {email}. "
            "Make sure this email address is included in your RSS feed's "
            "<managingEditor> or <itunes:email> tag."
        )
        
        return {
            "platform": "Spotify for Podcasters",
            "rss_url": rss_url,
            "verification_email": email,
            "submission_steps": steps,
            "verification_note": verification_note,
            "dashboard_url": "https://podcasters.spotify.com/pod/dashboard",
            "requirements": [
                "Valid RSS feed with audio enclosures",
                "Cover artwork (minimum 1400×1400px)",
                "Email address in RSS feed for verification",
                "At least one published episode"
            ]
        }
    
    def generate_youtube_submission_guide(self, rss_url: str) -> Dict[str, Any]:
        """Generate YouTube Studio podcast submission guide."""
        
        prerequisites = [
            "YouTube channel with Advanced Features enabled",
            "Channel must be verified (phone number)",
            "No community guideline strikes",
            "Valid RSS feed with audio content"
        ]
        
        steps = [
            "1. Go to https://studio.youtube.com",
            "2. Sign in to your YouTube channel",
            "3. Click 'Create' button (+ icon)",
            "4. Select 'New podcast'",
            "5. Choose 'Submit RSS feed'",
            f"6. Enter RSS URL: {rss_url}",
            "7. Review imported podcast details",
            "8. Click 'Submit for review'",
            "9. Wait for review (usually 1-2 business days)",
            "10. Once approved, publish episodes from Podcasts tab"
        ]
        
        return {
            "platform": "YouTube Studio",
            "rss_url": rss_url,
            "prerequisites": prerequisites,
            "submission_steps": steps,
            "studio_url": "https://studio.youtube.com",
            "podcasts_url": "https://studio.youtube.com/channel/podcasts",
            "notes": [
                "YouTube automatically imports episodes from RSS feed",
                "Episodes appear in both YouTube and YouTube Music",
                "Manage episodes from YouTube Studio > Podcasts tab",
                "Cover art becomes video thumbnail for audio-only content"
            ]
        }
    
    def open_platform_urls(self, platforms: Optional[List[str]] = None) -> None:
        """Open platform submission URLs in browser."""
        if platforms is None:
            platforms = ["apple", "spotify", "youtube"]
        
        for platform in platforms:
            if platform in self.platforms:
                url = self.platforms[platform]["connect_url"]
                print(f"Opening {self.platforms[platform]['name']}: {url}")
                webbrowser.open(url)
            else:
                print(f"Unknown platform: {platform}")
    
    def generate_submission_summary(
        self,
        rss_url: str,
        email: str,
        validation_result: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Generate complete submission summary for all platforms."""
        
        if validation_result is None:
            validation_result = self.validate_rss_feed(rss_url)
        
        return {
            "rss_validation": validation_result,
            "apple_podcasts": self.test_apple_podcasts_feed(rss_url),
            "spotify": self.generate_spotify_submission_guide(rss_url, email),
            "youtube": self.generate_youtube_submission_guide(rss_url),
            "submission_order": [
                "1. Validate RSS feed and test in Apple Podcasts app",
                "2. Submit to Apple Podcasts Connect (longest review time)",
                "3. Claim on Spotify for Podcasters (fastest approval)",
                "4. Submit to YouTube Studio (1-2 day review)",
                "5. Monitor all platforms for approval notifications"
            ],
            "timeline": {
                "apple_podcasts": "1-7 days (sometimes longer for new shows)",
                "spotify": "Immediate after email verification",
                "youtube": "1-2 business days"
            }
        }


def main():
    """CLI for platform submission helper."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Podcast Platform Submission Helper")
    parser.add_argument("--rss-url", required=True, help="RSS feed URL")
    parser.add_argument("--email", required=True, help="Verification email address")
    parser.add_argument("--validate-only", action="store_true", help="Only validate RSS feed")
    parser.add_argument("--open-platforms", nargs="*", choices=["apple", "spotify", "youtube"], 
                       help="Open platform URLs in browser")
    parser.add_argument("--output", help="Save results to JSON file")
    
    args = parser.parse_args()
    
    helper = PlatformSubmissionHelper()
    
    if args.validate_only:
        result = helper.validate_rss_feed(args.rss_url)
    else:
        result = helper.generate_submission_summary(args.rss_url, args.email)
    
    if args.open_platforms is not None:
        helper.open_platform_urls(args.open_platforms)
    
    if args.output:
        output_path = Path(args.output)
        output_path.write_text(json.dumps(result, indent=2))
        print(f"Results saved to: {output_path}")
    else:
        print(json.dumps(result, indent=2))
    
    return 0 if result.get("rss_validation", {}).get("valid", True) else 1


if __name__ == "__main__":
    sys.exit(main())