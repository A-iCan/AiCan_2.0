#!/usr/bin/env python3
"""
THUMBNAIL GENERATOR
Creates YouTube thumbnails from video first frame
Adds text overlay and [A]iCan Read branding
"""

import json
import subprocess
import sys
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def generate_thumbnail(video_path, manifest_path, output_path):
    """Generate thumbnail from video frame with text overlay"""

    print("🎨 THUMBNAIL GENERATOR\n")

    # Load manifest
    with open(manifest_path) as f:
        manifest = json.load(f)

    title = manifest.get("title", "Storybook Adventure")
    print(f"Title: {title}")

    # Extract first frame from video
    print("\n📹 Extracting frame from video...")
    subprocess.run(
        [
            "ffmpeg",
            "-i",
            str(video_path),
            "-vf",
            "select=eq(n\\,0)",
            "-vframes",
            "1",
            "-y",
            "/tmp/thumbnail_base.png",
        ],
        capture_output=True,
    )

    # Load image
    img = Image.open("/tmp/thumbnail_base.png")
    img = img.resize((1280, 720), Image.Resampling.LANCZOS)

    # Create drawing context
    draw = ImageDraw.Draw(img)

    # Add semi-transparent overlay at top
    overlay = Image.new("RGBA", (1280, 200), (0, 0, 0, 180))
    img.paste(overlay, (0, 0), overlay)

    # Add text
    try:
        # Try to use a nice font
        font_title = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 80)
        font_author = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 40)
    except:
        font_title = ImageFont.load_default()
        font_author = ImageFont.load_default()

    # Wrap title if too long
    wrapped_title = textwrap.fill(title, width=30)

    # Draw title
    draw.text(
        (50, 30),
        wrapped_title,
        fill=(255, 255, 255),
        font=font_title,
        stroke_width=2,
        stroke_fill=(0, 0, 0),
    )

    # Draw author
    draw.text((50, 150), "by [A]iCan Read", fill=(255, 200, 0), font=font_author)

    # Add small logo area (placeholder)
    draw.rectangle([(1180, 20), (1260, 100)], fill=(255, 200, 0))
    draw.text((1190, 45), "📚", font=font_author)

    # Save
    img = img.convert("RGB")
    img.save(output_path, "JPEG", quality=95)

    print(f"\n✅ Thumbnail created: {output_path}")
    print(f"   Size: 1280x720")
    print(f"   Format: JPEG")
    print(f"   Title: {wrapped_title}")
    print(f"   Author: [A]iCan Read")
    print()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 generate-thumbnail.py <video.mp4> [manifest.json] [output.jpg]")
        sys.exit(1)

    video = Path(sys.argv[1])
    manifest = Path(sys.argv[2]) if len(sys.argv) > 2 else video.parent / "openstory-manifest.json"
    output = Path(sys.argv[3]) if len(sys.argv) > 3 else video.parent / "thumbnail.jpg"

    if not video.exists():
        print(f"❌ Video not found: {video}")
        sys.exit(1)

    if not manifest.exists():
        print(f"❌ Manifest not found: {manifest}")
        sys.exit(1)

    generate_thumbnail(video, manifest, output)
    print("✅ THUMBNAIL READY FOR YOUTUBE")
