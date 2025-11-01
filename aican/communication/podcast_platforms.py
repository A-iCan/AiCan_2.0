"""
Platform submission utilities for podcast distribution.
Handles Apple Podcasts, Spotify, and YouTube submission workflows.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse


class PlatformSubmissionManager:
    """Manages podcast submission to major platforms."""

    def __init__(self, feed_url: str, contact_email: str):
        self.feed_url = feed_url
        self.contact_email = contact_email

    def validate_feed_url(self) -> bool:
        """Validate that the RSS feed URL is properly formatted."""
        try:
            parsed = urlparse(self.feed_url)
            return all([parsed.scheme, parsed.netloc, parsed.path])
        except:
            return False

    def validate_email(self) -> bool:
        """Validate email format."""
        pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
        return bool(re.match(pattern, self.contact_email))

    def get_apple_podcasts_requirements(self) -> Dict[str, Any]:
        """Get Apple Podcasts submission requirements."""
        return {
            "platform": "Apple Podcasts",
            "submission_url": "https://podcasters.apple.com/",
            "requirements": {
                "rss_feed": {
                    "description": "Valid RSS 2.0 feed with iTunes extensions",
                    "required_tags": [
                        "<itunes:author>",
                        "<itunes:summary>",
                        "<itunes:category>",
                        "<itunes:image>",
                        "<itunes:owner>",
                        "<itunes:explicit>",
                    ],
                },
                "artwork": {
                    "format": "PNG or JPEG",
                    "size": "1400x1400 to 3000x3000 pixels",
                    "aspect_ratio": "1:1 (square)",
                    "color_space": "RGB",
                },
                "audio": {
                    "format": "MP3, M4A, or WAV",
                    "max_file_size": "250 MB per episode",
                    "recommended_bitrate": "128-192 kbps for MP3",
                },
                "content": {
                    "minimum_episodes": 1,
                    "language": "Must be specified in RSS feed",
                    "explicit_content": "Must be properly tagged",
                },
            },
            "submission_steps": [
                "1. Ensure RSS feed meets iTunes requirements",
                "2. Test feed in Apple Podcasts app using 'Add a Show by URL'",
                "3. Sign in to Apple Podcasts Connect",
                "4. Click 'Add a Show' and enter RSS feed URL",
                "5. Verify show information and artwork",
                "6. Submit for review",
                "7. Wait for Apple approval (can take 1-5 business days)",
            ],
            "testing": {
                "url": "Add a Show by URL in Apple Podcasts app",
                "description": "Test your RSS feed before submission",
            },
        }

    def get_spotify_requirements(self) -> Dict[str, Any]:
        """Get Spotify submission requirements."""
        return {
            "platform": "Spotify for Podcasters",
            "submission_url": "https://podcasters.spotify.com/",
            "requirements": {
                "rss_feed": {
                    "description": "Valid RSS 2.0 feed",
                    "required_tags": [
                        "<title>",
                        "<description>",
                        "<language>",
                        "<item> tags for episodes",
                    ],
                },
                "artwork": {
                    "format": "JPEG or PNG",
                    "size": "Minimum 300x300, recommended 3000x3000 pixels",
                    "aspect_ratio": "1:1 (square)",
                },
                "audio": {
                    "format": "MP3, M4A, WAV, or FLAC",
                    "max_file_size": "200 MB per episode",
                    "recommended_bitrate": "96-320 kbps",
                },
            },
            "submission_steps": [
                "1. Sign in to Spotify for Podcasters",
                "2. Click 'Get Started' and choose 'Claim your podcast'",
                "3. Enter your RSS feed URL",
                "4. Enter verification code sent to feed email",
                "5. Customize your podcast page",
                "6. Publish (usually live within hours)",
            ],
            "verification": {
                "method": "Email verification code",
                "requirement": "RSS feed must contain <itunes:email> tag",
            },
        }

    def get_youtube_requirements(self) -> Dict[str, Any]:
        """Get YouTube Music submission requirements."""
        return {
            "platform": "YouTube Music",
            "submission_url": "https://studio.youtube.com/",
            "requirements": {
                "rss_feed": {
                    "description": "Valid RSS 2.0 feed",
                    "note": "YouTube will ingest from RSS and create video versions",
                },
                "artwork": {
                    "format": "PNG or JPEG",
                    "size": "Minimum 1400x1400 pixels",
                    "aspect_ratio": "1:1 (square)",
                },
                "audio": {
                    "format": "MP3, M4A, WAV",
                    "quality": "High quality recommended for video conversion",
                },
                "channel": {
                    "requirement": "YouTube channel with Advanced Features enabled",
                    "verification": "Phone number verification may be required",
                },
            },
            "submission_steps": [
                "1. Ensure YouTube channel has Advanced Features enabled",
                "2. Go to YouTube Studio",
                "3. Navigate to Content > Podcasts",
                "4. Click 'New podcast' and 'Submit RSS feed'",
                "5. Enter RSS feed URL and submit",
                "6. Wait for ingestion (can take 24-48 hours)",
                "7. Publish episodes from Podcasts tab in YouTube Studio",
            ],
            "note": "YouTube converts audio to video format automatically",
        }

    def generate_submission_checklist(self, platforms: List[str] = None) -> Dict[str, Any]:
        """Generate a submission checklist for specified platforms."""
        if platforms is None:
            platforms = ["apple", "spotify", "youtube"]

        checklist = {
            "pre_submission": [
                "✓ RSS feed is valid and publicly accessible",
                "✓ Feed contains at least 1 episode",
                "✓ Cover art meets platform requirements (3000x3000px)",
                "✓ Audio files are properly hosted and accessible",
                "✓ All metadata is complete and accurate",
                "✓ Contact email is accessible for verification",
            ],
            "platforms": {},
        }

        platform_methods = {
            "apple": self.get_apple_podcasts_requirements,
            "spotify": self.get_spotify_requirements,
            "youtube": self.get_youtube_requirements,
        }

        for platform in platforms:
            if platform in platform_methods:
                checklist["platforms"][platform] = platform_methods[platform]()

        return checklist

    def validate_rss_for_platforms(self, rss_content: str) -> Dict[str, Any]:
        """Validate RSS feed content against platform requirements."""
        validation_results = {
            "valid": True,
            "warnings": [],
            "errors": [],
            "platform_compatibility": {},
        }

        # Basic RSS validation
        required_elements = ["<title>", "<description>", "<language>", "<item>"]
        for element in required_elements:
            if element not in rss_content:
                validation_results["errors"].append(f"Missing required element: {element}")
                validation_results["valid"] = False

        # iTunes-specific validation for Apple Podcasts
        itunes_elements = [
            "<itunes:author>",
            "<itunes:summary>",
            "<itunes:category>",
            "<itunes:image>",
            "<itunes:owner>",
            "<itunes:explicit>",
        ]
        apple_compatible = True
        for element in itunes_elements:
            if element not in rss_content:
                validation_results["warnings"].append(
                    f"Apple Podcasts: Missing recommended {element}"
                )
                apple_compatible = False

        validation_results["platform_compatibility"]["apple"] = apple_compatible
        validation_results["platform_compatibility"]["spotify"] = (
            len(validation_results["errors"]) == 0
        )
        validation_results["platform_compatibility"]["youtube"] = (
            len(validation_results["errors"]) == 0
        )

        return validation_results

    def generate_submission_report(self, outdir: str) -> str:
        """Generate a comprehensive submission report."""
        report_path = Path(outdir) / "podcast_submission_report.json"

        report = {
            "generated_at": datetime.now().isoformat(),
            "feed_url": self.feed_url,
            "contact_email": self.contact_email,
            "validation": {
                "feed_url_valid": self.validate_feed_url(),
                "email_valid": self.validate_email(),
            },
            "submission_checklist": self.generate_submission_checklist(),
            "platform_requirements": {
                "apple_podcasts": self.get_apple_podcasts_requirements(),
                "spotify": self.get_spotify_requirements(),
                "youtube_music": self.get_youtube_requirements(),
            },
            "next_steps": [
                "1. Verify RSS feed meets all platform requirements",
                "2. Test feed in Apple Podcasts app",
                "3. Submit to Apple Podcasts Connect",
                "4. Claim podcast on Spotify for Podcasters",
                "5. Submit RSS to YouTube Studio",
                "6. Monitor submission status on each platform",
            ],
        }

        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, indent=2))

        return str(report_path)


def create_platform_submission_guide(
    outdir: str, feed_url: str, contact_email: str
) -> Tuple[str, Dict[str, Any]]:
    """Create a comprehensive platform submission guide."""
    manager = PlatformSubmissionManager(feed_url, contact_email)

    # Generate submission report
    report_path = manager.generate_submission_report(outdir)

    # Create markdown guide
    guide_path = Path(outdir) / "SUBMISSION_GUIDE.md"

    guide_content = f"""# Podcast Platform Submission Guide

Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
Feed URL: {feed_url}
Contact Email: {contact_email}

## Pre-Submission Checklist

- [ ] RSS feed is valid and publicly accessible
- [ ] Feed contains at least 1 episode with audio
- [ ] Cover art is 3000x3000px (PNG/JPEG)
- [ ] Audio is normalized to -16 LUFS (stereo) / -19 LUFS (mono)
- [ ] All metadata is complete and accurate
- [ ] Contact email is accessible for verification codes

## Platform Submission Order

### 1. Apple Podcasts (Submit First)
- **URL**: https://podcasters.apple.com/
- **Time**: 1-5 business days for approval
- **Test first**: Add RSS URL in Apple Podcasts app
- **Requirements**: iTunes tags required in RSS feed

**Steps:**
1. Test feed: Open Apple Podcasts app → Add a Show by URL → Enter feed URL
2. Sign in to Apple Podcasts Connect
3. Add a Show → Enter RSS feed URL
4. Verify information and submit for review
5. Wait for approval email

### 2. Spotify for Podcasters (Submit Second)
- **URL**: https://podcasters.spotify.com/
- **Time**: Usually live within hours
- **Verification**: Email code to RSS feed email address

**Steps:**
1. Sign in to Spotify for Podcasters
2. Choose "Claim your podcast"
3. Enter RSS feed URL
4. Enter verification code from email
5. Customize podcast page and publish

### 3. YouTube Music (Submit Third)
- **URL**: https://studio.youtube.com/
- **Time**: 24-48 hours for ingestion
- **Requirement**: YouTube channel with Advanced Features

**Steps:**
1. Ensure channel has Advanced Features enabled
2. Go to YouTube Studio → Content → Podcasts
3. New podcast → Submit RSS feed
4. Enter feed URL and submit
5. Wait for ingestion, then publish episodes

## Verification Checklist

After submission:
- [ ] Apple Podcasts: Received approval email
- [ ] Spotify: Podcast appears in search results
- [ ] YouTube: Episodes appear in Podcasts tab
- [ ] Test playback on each platform
- [ ] Verify artwork displays correctly
- [ ] Check episode descriptions and links

## Common Issues

1. **Apple rejection**: Usually due to missing iTunes tags or artwork issues
2. **Spotify verification**: Email must match RSS feed `<itunes:email>` tag
3. **YouTube ingestion**: Can take up to 48 hours, be patient

## Support Contacts

- Apple Podcasts: https://podcasters.apple.com/support
- Spotify: https://support.spotify.com/podcasters/
- YouTube: https://support.google.com/youtube/topic/16604

---

For technical issues with this feed, contact: {contact_email}
"""

    guide_path.write_text(guide_content)

    return str(guide_path), {
        "submission_report": report_path,
        "guide": str(guide_path),
        "feed_url": feed_url,
        "contact_email": contact_email,
    }


def validate_feed_for_submission(feed_url: str, contact_email: str) -> Dict[str, Any]:
    """Validate a feed URL for platform submission readiness."""
    manager = PlatformSubmissionManager(feed_url, contact_email)

    validation = {
        "feed_url_valid": manager.validate_feed_url(),
        "email_valid": manager.validate_email(),
        "ready_for_submission": False,
        "issues": [],
    }

    if not validation["feed_url_valid"]:
        validation["issues"].append("Feed URL is not properly formatted")

    if not validation["email_valid"]:
        validation["issues"].append("Contact email is not properly formatted")

    # Try to fetch and validate RSS content (simplified check)
    try:
        import urllib.request

        with urllib.request.urlopen(feed_url, timeout=10) as response:
            rss_content = response.read().decode("utf-8")
            rss_validation = manager.validate_rss_for_platforms(rss_content)
            validation.update(rss_validation)
    except Exception as e:
        validation["issues"].append(f"Could not fetch RSS feed: {e}")

    validation["ready_for_submission"] = (
        validation["feed_url_valid"]
        and validation["email_valid"]
        and len(validation["issues"]) == 0
    )

    return validation
