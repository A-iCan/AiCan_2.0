"""
Podcast feed utilities: build RSS and JSON feeds for AI Daily episodes.
Works offline with deterministic output and optional persistence.
Enhanced with iTunes podcast namespace and professional metadata.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple, Optional
from xml.sax.saxutils import escape


def _episode_to_rss_item(ep: Dict[str, Any]) -> str:
    title = escape(str(ep.get("title", "Untitled episode")))
    link = escape(str(ep.get("link", "https://aican.ai/podcast/episode")))
    guid = escape(str(ep.get("guid", link)))
    pubdate = escape(
        str(ep.get("pubDate", datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S GMT")))
    )
    description = escape(str(ep.get("description", "")))
    
    # Enhanced episode metadata
    episode_number = ep.get("episode_number", "")
    season_number = ep.get("season_number", "")
    duration = ep.get("duration", "")
    episode_type = ep.get("episode_type", "full")  # full, trailer, bonus
    explicit = ep.get("explicit", "false")
    
    # Enclosure (audio file)
    enclosure = ""
    if ep.get("enclosure_url") and ep.get("enclosure_length"):
        etype = escape(str(ep.get("enclosure_type", "audio/mpeg")))
        eurl = escape(str(ep["enclosure_url"]))
        elen = escape(str(int(ep["enclosure_length"])))
        enclosure = f'  <enclosure url="{eurl}" length="{elen}" type="{etype}"/>\n'
    
    # Episode image
    episode_image = ""
    if ep.get("image_url"):
        img_url = escape(str(ep["image_url"]))
        episode_image = f'  <itunes:image href="{img_url}"/>\n'
    
    # iTunes-specific tags
    itunes_tags = []
    if episode_number:
        itunes_tags.append(f"  <itunes:episode>{escape(str(episode_number))}</itunes:episode>")
    if season_number:
        itunes_tags.append(f"  <itunes:season>{escape(str(season_number))}</itunes:season>")
    if duration:
        itunes_tags.append(f"  <itunes:duration>{escape(str(duration))}</itunes:duration>")
    if episode_type != "full":
        itunes_tags.append(f"  <itunes:episodeType>{escape(str(episode_type))}</itunes:episodeType>")
    
    itunes_tags.append(f"  <itunes:explicit>{escape(str(explicit))}</itunes:explicit>")
    itunes_block = "\n".join(itunes_tags) + "\n" if itunes_tags else ""

    return (
        f"<item>\n"
        f"  <title>{title}</title>\n"
        f"  <link>{link}</link>\n"
        f"  <guid>{guid}</guid>\n"
        f"  <pubDate>{pubdate}</pubDate>\n"
        f"  <description>{description}</description>\n"
        f"{enclosure}"
        f"{episode_image}"
        f"{itunes_block}"
        f"</item>"
    )


def build_rss_feed(episodes: List[Dict[str, Any]], feed_info: Dict[str, Any]) -> str:
    title = escape(str(feed_info.get("title", "AI Daily Podcast")))
    link = escape(str(feed_info.get("link", "https://aican.ai/podcast")))
    description = escape(str(feed_info.get("description", "AI and healthcare updates")))
    language = escape(str(feed_info.get("language", "en-US")))
    
    # Enhanced podcast metadata
    author = escape(str(feed_info.get("author", "AiCan Team")))
    email = escape(str(feed_info.get("email", "podcast@aican.ai")))
    category_main = escape(str(feed_info.get("category", "Technology")))
    category_sub = escape(str(feed_info.get("subcategory", "Medicine")))
    explicit = escape(str(feed_info.get("explicit", "false")))
    podcast_type = escape(str(feed_info.get("type", "episodic")))  # episodic or serial
    
    # Cover art
    image_url = feed_info.get("image_url", "")
    image_block = ""
    if image_url:
        image_url_escaped = escape(str(image_url))
        image_block = f"""
  <image>
    <url>{image_url_escaped}</url>
    <title>{title}</title>
    <link>{link}</link>
  </image>
  <itunes:image href="{image_url_escaped}"/>"""
    
    # iTunes-specific channel metadata
    itunes_block = f"""
  <itunes:author>{author}</itunes:author>
  <itunes:summary>{description}</itunes:summary>
  <itunes:owner>
    <itunes:name>{author}</itunes:name>
    <itunes:email>{email}</itunes:email>
  </itunes:owner>
  <itunes:category text="{category_main}">
    <itunes:category text="{category_sub}"/>
  </itunes:category>
  <itunes:explicit>{explicit}</itunes:explicit>
  <itunes:type>{podcast_type}</itunes:type>"""
    
    items = "\n".join(_episode_to_rss_item(ep) for ep in episodes)
    
    rss = f'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" 
     xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd"
     xmlns:podcast="https://podcastindex.org/namespace/1.0"
     xmlns:content="http://purl.org/rss/1.0/modules/content/">
<channel>
  <title>{title}</title>
  <link>{link}</link>
  <description>{description}</description>
  <language>{language}</language>
  <copyright>© {datetime.now().year} {author}</copyright>
  <managingEditor>{email} ({author})</managingEditor>
  <webMaster>{email} ({author})</webMaster>
  <lastBuildDate>{datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S GMT")}</lastBuildDate>
  <generator>AiCan Podcast Generator</generator>{image_block}{itunes_block}
  {items}
</channel>
</rss>'''
    
    return rss


def build_json_feed(episodes: List[Dict[str, Any]], feed_info: Dict[str, Any]) -> Dict[str, Any]:
    items: List[Dict[str, Any]] = []
    for ep in episodes:
        item: Dict[str, Any] = {
            "id": ep.get("guid") or ep.get("link"),
            "url": ep.get("link"),
            "title": ep.get("title"),
            "content_text": ep.get("description", ""),
            "date_published": ep.get("pubDate") or datetime.utcnow().isoformat() + "Z",
        }
        if ep.get("enclosure_url") and ep.get("enclosure_length"):
            item["attachments"] = [
                {
                    "url": ep.get("enclosure_url"),
                    "mime_type": ep.get("enclosure_type", "audio/wav"),
                    "size_in_bytes": int(ep.get("enclosure_length")),
                }
            ]
        items.append(item)
    return {
        "version": "https://jsonfeed.org/version/1",
        "title": feed_info.get("title", "AI Daily Podcast"),
        "home_page_url": feed_info.get("link", "https://aican.ai/podcast"),
        "description": feed_info.get("description", "AI and healthcare updates"),
        "language": feed_info.get("language", "en-US"),
        "items": items,
    }


def episode_from_artifact(artifact: Dict[str, Any]) -> Dict[str, Any]:
    content = artifact.get("content", {}) if isinstance(artifact, dict) else {}
    ep = content.get("episode", {})
    title = ep.get("title") or "AI Daily Episode"
    guid = artifact.get("id")
    description = content.get("show_notes", {}).get("summary", "")
    # Placeholder public link; can be swapped for CDN later
    link = f"https://aican.ai/podcast/{guid}"
    return {
        "title": title,
        "link": link,
        "guid": guid,
        "pubDate": datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S GMT"),
        "description": description,
    }


def persist_feed(rss_str: str, json_obj: Dict[str, Any], outdir: str) -> Tuple[str, str]:
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    rss_path = out / "feed.xml"
    json_path = out / "feed.json"
    rss_path.write_text(rss_str, encoding="utf-8")
    json_path.write_text(json.dumps(json_obj, indent=2), encoding="utf-8")
    return str(rss_path), str(json_path)


# Shared helpers for feed accumulation
def json_items_to_episodes(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Convert JSON Feed items to the RSS-friendly episode dicts."""
    episodes: List[Dict[str, Any]] = []
    for it in items:
        episodes.append(
            {
                "title": it.get("title"),
                "link": it.get("url"),
                "guid": it.get("id"),
                "pubDate": it.get("date_published"),
                "description": it.get("content_text", ""),
                # Attachment mapping is handled by build_json_feed when rebuilding
                # RSS enclosure is set from episode fields, so keep minimal here
            }
        )
    return episodes


def load_existing_json_items(outdir: str) -> List[Dict[str, Any]]:
    """Load existing JSON Feed items from feed.json if present; returns list."""
    p = Path(outdir)
    feed_path = p / "feed.json"
    if not feed_path.exists():
        return []
    try:
        data = json.loads(feed_path.read_text(encoding="utf-8"))
        items = data.get("items", [])
        return [it for it in items if isinstance(it, dict)]
    except Exception:
        return []


def validate_cover_art(image_path: str) -> Dict[str, Any]:
    """
    Validate cover art meets podcast platform requirements.
    
    Requirements:
    - Square aspect ratio (1:1)
    - Minimum 1400×1400 pixels
    - Recommended 3000×3000 pixels  
    - JPEG or PNG format
    - RGB color space
    - File size under 10MB
    
    Returns validation results with recommendations.
    """
    try:
        from PIL import Image
    except ImportError:
        return {
            "valid": False,
            "error": "PIL (Pillow) required for image validation. Install with: pip install Pillow"
        }
    
    image_file = Path(image_path)
    if not image_file.exists():
        return {"valid": False, "error": f"Image file not found: {image_path}"}
    
    try:
        with Image.open(image_file) as img:
            width, height = img.size
            format_name = img.format
            mode = img.mode
            file_size = image_file.stat().st_size
            
            # Validation checks
            is_square = width == height
            meets_min_size = width >= 1400 and height >= 1400
            optimal_size = width == 3000 and height == 3000
            valid_format = format_name.upper() in ["JPEG", "PNG"]
            valid_color_mode = mode in ["RGB", "RGBA"]
            under_size_limit = file_size <= 10 * 1024 * 1024  # 10MB
            
            validation = {
                "valid": all([is_square, meets_min_size, valid_format, valid_color_mode, under_size_limit]),
                "width": width,
                "height": height,
                "format": format_name,
                "color_mode": mode,
                "file_size_bytes": file_size,
                "file_size_mb": round(file_size / (1024 * 1024), 2),
                "checks": {
                    "square_aspect": is_square,
                    "minimum_size": meets_min_size,
                    "optimal_size": optimal_size,
                    "valid_format": valid_format,
                    "valid_color_mode": valid_color_mode,
                    "under_size_limit": under_size_limit
                }
            }
            
            # Recommendations
            recommendations = []
            if not is_square:
                recommendations.append("Image must be square (1:1 aspect ratio)")
            if not meets_min_size:
                recommendations.append(f"Image too small. Minimum 1400×1400px, current: {width}×{height}px")
            if not optimal_size and meets_min_size:
                recommendations.append("Consider using 3000×3000px for optimal quality across platforms")
            if not valid_format:
                recommendations.append(f"Use JPEG or PNG format (current: {format_name})")
            if not valid_color_mode:
                recommendations.append(f"Use RGB color mode (current: {mode})")
            if not under_size_limit:
                recommendations.append(f"File too large: {validation['file_size_mb']}MB (max: 10MB)")
            
            validation["recommendations"] = recommendations
            return validation
            
    except Exception as e:
        return {"valid": False, "error": f"Failed to analyze image: {e}"}


def generate_cover_art_template(
    title: str,
    subtitle: str,
    output_path: str,
    *,
    size: int = 3000,
    background_color: str = "#1a1a2e",
    text_color: str = "#ffffff",
    accent_color: str = "#16213e"
) -> Dict[str, Any]:
    """
    Generate a basic cover art template for podcast.
    
    Args:
        title: Main podcast title
        subtitle: Subtitle or tagline
        output_path: Where to save the generated image
        size: Image dimensions (size × size pixels)
        background_color: Hex color for background
        text_color: Hex color for text
        accent_color: Hex color for accents
    
    Returns:
        Generation results with file info
    """
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return {
            "success": False,
            "error": "PIL (Pillow) required for cover art generation. Install with: pip install Pillow"
        }
    
    try:
        # Create square canvas
        img = Image.new("RGB", (size, size), background_color)
        draw = ImageDraw.Draw(img)
        
        # Try to use better fonts if available, fallback to default
        try:
            title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size // 15)
            subtitle_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", size // 25)
        except (OSError, IOError):
            title_font = ImageFont.load_default()
            subtitle_font = ImageFont.load_default()
        
        # Calculate text positioning
        title_bbox = draw.textbbox((0, 0), title, font=title_font)
        title_width = title_bbox[2] - title_bbox[0]
        title_height = title_bbox[3] - title_bbox[1]
        
        subtitle_bbox = draw.textbbox((0, 0), subtitle, font=subtitle_font)
        subtitle_width = subtitle_bbox[2] - subtitle_bbox[0]
        subtitle_height = subtitle_bbox[3] - subtitle_bbox[1]
        
        # Position text in center
        title_x = (size - title_width) // 2
        title_y = (size - title_height - subtitle_height) // 2 - 20
        
        subtitle_x = (size - subtitle_width) // 2
        subtitle_y = title_y + title_height + 40
        
        # Draw accent shapes
        accent_size = size // 10
        draw.rectangle([20, 20, 20 + accent_size, 20 + accent_size], fill=accent_color)
        draw.rectangle([size - 20 - accent_size, size - 20 - accent_size, size - 20, size - 20], fill=accent_color)
        
        # Draw text
        draw.text((title_x, title_y), title, fill=text_color, font=title_font)
        draw.text((subtitle_x, subtitle_y), subtitle, fill=text_color, font=subtitle_font)
        
        # Save image
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        img.save(output_file, "PNG", optimize=True)
        file_size = output_file.stat().st_size
        
        # Validate the generated image
        validation = validate_cover_art(str(output_file))
        
        return {
            "success": True,
            "output_path": str(output_file),
            "file_size": file_size,
            "dimensions": f"{size}×{size}",
            "validation": validation
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": f"Failed to generate cover art: {e}"
        }
