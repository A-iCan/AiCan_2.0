"""
Podcast artwork generation utilities for creating 3000x3000px cover art.
Follows Apple Podcasts artwork requirements.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, Optional, Tuple


def _have_pillow() -> bool:
    try:
        from PIL import Image  # noqa: F401

        return True
    except Exception:
        return False


def create_podcast_cover_art(
    outdir: str,
    title: str = "AI/O Daily",
    subtitle: str = "Medical Education",
    filename: str = "podcast-cover-3000.png",
    background_color: str = "#1a365d",
    text_color: str = "#ffffff",
    accent_color: str = "#3182ce",
) -> Tuple[str, int]:
    """Create a 3000x3000px podcast cover art image.

    Args:
        outdir: Output directory
        title: Main title text
        subtitle: Subtitle text
        filename: Output filename
        background_color: Background color (hex)
        text_color: Text color (hex)
        accent_color: Accent color (hex)

    Returns:
        Tuple of (file_path, file_size_bytes)
    """
    p = Path(outdir)
    p.mkdir(parents=True, exist_ok=True)
    output_path = str(p / filename)

    if not _have_pillow():
        # Create a minimal placeholder file
        placeholder_content = b"PNG placeholder - install Pillow for actual cover art generation"
        Path(output_path).write_bytes(placeholder_content)
        return output_path, len(placeholder_content)

    try:
        from PIL import Image, ImageDraw, ImageFont

        # Create 3000x3000 image (Apple Podcasts requirement)
        size = (3000, 3000)
        image = Image.new("RGB", size, background_color)
        draw = ImageDraw.Draw(image)

        # Try to use system fonts, fallback to default
        try:
            # Large font for title
            title_font = ImageFont.truetype(
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 300
            )
            subtitle_font = ImageFont.truetype(
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 150
            )
        except:
            try:
                # Try alternative system font
                title_font = ImageFont.truetype("arial.ttf", 300)
                subtitle_font = ImageFont.truetype("arial.ttf", 150)
            except:
                # Use default font
                title_font = ImageFont.load_default()
                subtitle_font = ImageFont.load_default()

        # Calculate text positions (centered)
        title_bbox = draw.textbbox((0, 0), title, font=title_font)
        title_width = title_bbox[2] - title_bbox[0]
        title_height = title_bbox[3] - title_bbox[1]
        title_x = (size[0] - title_width) // 2
        title_y = (size[1] - title_height) // 2 - 200

        subtitle_bbox = draw.textbbox((0, 0), subtitle, font=subtitle_font)
        subtitle_width = subtitle_bbox[2] - subtitle_bbox[0]
        subtitle_x = (size[0] - subtitle_width) // 2
        subtitle_y = title_y + title_height + 100

        # Draw background elements
        # Add some visual interest with geometric shapes
        center_x, center_y = size[0] // 2, size[1] // 2

        # Large circle behind text
        circle_radius = 800
        circle_bbox = [
            center_x - circle_radius,
            center_y - circle_radius,
            center_x + circle_radius,
            center_y + circle_radius,
        ]
        draw.ellipse(circle_bbox, fill=accent_color, outline=None)

        # Smaller accent circles
        for i, (x_offset, y_offset, radius) in enumerate(
            [(-400, -600, 150), (500, -400, 100), (-600, 400, 120), (600, 500, 80)]
        ):
            opacity_color = accent_color + "80"  # Add transparency
            try:
                # Create a temporary image with transparency
                temp_img = Image.new("RGBA", size, (0, 0, 0, 0))
                temp_draw = ImageDraw.Draw(temp_img)
                temp_draw.ellipse(
                    [
                        center_x + x_offset - radius,
                        center_y + y_offset - radius,
                        center_x + x_offset + radius,
                        center_y + y_offset + radius,
                    ],
                    fill=(
                        int(accent_color[1:3], 16),
                        int(accent_color[3:5], 16),
                        int(accent_color[5:7], 16),
                        128,
                    ),
                )
                image = Image.alpha_composite(image.convert("RGBA"), temp_img).convert("RGB")
            except:
                # Fallback to solid circles
                draw.ellipse(
                    [
                        center_x + x_offset - radius,
                        center_y + y_offset - radius,
                        center_x + x_offset + radius,
                        center_y + y_offset + radius,
                    ],
                    fill=accent_color,
                )

        # Draw text with shadow effect
        shadow_offset = 5
        # Shadow
        draw.text(
            (title_x + shadow_offset, title_y + shadow_offset),
            title,
            fill="#000000",
            font=title_font,
        )
        draw.text(
            (subtitle_x + shadow_offset, subtitle_y + shadow_offset),
            subtitle,
            fill="#000000",
            font=subtitle_font,
        )
        # Main text
        draw.text((title_x, title_y), title, fill=text_color, font=title_font)
        draw.text((subtitle_x, subtitle_y), subtitle, fill=text_color, font=subtitle_font)

        # Save image
        image.save(output_path, "PNG", quality=95)

        size = Path(output_path).stat().st_size
        return output_path, int(size)

    except Exception as e:
        print(f"Cover art generation failed: {e}")
        # Create a minimal placeholder
        placeholder_content = f"PNG placeholder - cover art generation failed: {e}".encode()
        Path(output_path).write_bytes(placeholder_content)
        return output_path, len(placeholder_content)


def create_episode_thumbnail(
    outdir: str,
    episode_title: str,
    episode_number: Optional[int] = None,
    filename: str = "episode-thumbnail.png",
    base_cover_path: Optional[str] = None,
    size: Tuple[int, int] = (1400, 1400),
) -> Tuple[str, int]:
    """Create an episode-specific thumbnail based on the main cover art.

    Args:
        outdir: Output directory
        episode_title: Episode title to overlay
        episode_number: Episode number (optional)
        filename: Output filename
        base_cover_path: Path to base cover art (if None, creates new)
        size: Output size (default 1400x1400 for Apple Podcasts)

    Returns:
        Tuple of (file_path, file_size_bytes)
    """
    p = Path(outdir)
    p.mkdir(parents=True, exist_ok=True)
    output_path = str(p / filename)

    if not _have_pillow():
        placeholder_content = b"PNG placeholder - install Pillow for thumbnail generation"
        Path(output_path).write_bytes(placeholder_content)
        return output_path, len(placeholder_content)

    try:
        from PIL import Image, ImageDraw, ImageFont

        # Create or load base image
        if base_cover_path and Path(base_cover_path).exists():
            image = Image.open(base_cover_path)
            image = image.resize(size, Image.Resampling.LANCZOS)
        else:
            # Create a simple episode thumbnail
            image = Image.new("RGB", size, "#1a365d")
            draw = ImageDraw.Draw(image)

            # Add a gradient-like effect
            center_x, center_y = size[0] // 2, size[1] // 2
            for i in range(5):
                radius = 200 + i * 100
                opacity = 255 - i * 30
                color = f"#{int(0x31 + i * 10):02x}{int(0x82 + i * 5):02x}{int(0xce - i * 20):02x}"
                draw.ellipse(
                    [center_x - radius, center_y - radius, center_x + radius, center_y + radius],
                    outline=color,
                    width=3,
                )

        # Add episode-specific overlay
        overlay = Image.new("RGBA", size, (0, 0, 0, 0))
        overlay_draw = ImageDraw.Draw(overlay)

        # Semi-transparent overlay at bottom for text
        overlay_height = size[1] // 3
        overlay_draw.rectangle([0, size[1] - overlay_height, size[0], size[1]], fill=(0, 0, 0, 180))

        # Load font
        try:
            title_font = ImageFont.truetype(
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 80
            )
            number_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 60)
        except:
            title_font = ImageFont.load_default()
            number_font = ImageFont.load_default()

        # Add episode number if provided
        text_y = size[1] - overlay_height + 20
        if episode_number:
            ep_text = f"Episode {episode_number}"
            overlay_draw.text((20, text_y), ep_text, fill="white", font=number_font)
            text_y += 80

        # Add episode title (wrap if too long)
        max_width = size[0] - 40
        words = episode_title.split()
        lines = []
        current_line = []

        for word in words:
            current_line.append(word)
            test_line = " ".join(current_line)
            bbox = overlay_draw.textbbox((0, 0), test_line, font=title_font)
            if bbox[2] - bbox[0] > max_width and len(current_line) > 1:
                current_line.pop()
                lines.append(" ".join(current_line))
                current_line = [word]

        if current_line:
            lines.append(" ".join(current_line))

        # Draw title lines
        for line in lines[:3]:  # Max 3 lines
            overlay_draw.text((20, text_y), line, fill="white", font=title_font)
            text_y += 90

        # Composite the overlay
        image = Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")

        # Save image
        image.save(output_path, "PNG", quality=95)

        file_size = Path(output_path).stat().st_size
        return output_path, int(file_size)

    except Exception as e:
        print(f"Episode thumbnail generation failed: {e}")
        placeholder_content = f"PNG placeholder - thumbnail generation failed: {e}".encode()
        Path(output_path).write_bytes(placeholder_content)
        return output_path, len(placeholder_content)


def get_artwork_specs() -> Dict[str, Any]:
    """Get Apple Podcasts artwork specifications.

    Returns:
        Dictionary with artwork requirements
    """
    return {
        "cover_art": {
            "min_size": (1400, 1400),
            "max_size": (3000, 3000),
            "recommended_size": (3000, 3000),
            "format": ["PNG", "JPEG"],
            "aspect_ratio": "1:1",
            "color_space": "RGB",
            "requirements": [
                "Square format (1:1 aspect ratio)",
                "Minimum 1400x1400 pixels",
                "Maximum 3000x3000 pixels",
                "72 DPI or higher",
                "PNG or JPEG format",
                "RGB color space",
                "Readable at small sizes",
            ],
        },
        "episode_art": {
            "size": (1400, 1400),
            "format": ["PNG", "JPEG"],
            "note": "Episode-specific artwork is optional but recommended",
        },
    }
