"""
Podcast feed utilities: build RSS and JSON feeds for AI Daily episodes.
Works offline with deterministic output and optional persistence.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple
from xml.sax.saxutils import escape


def _episode_to_rss_item(ep: Dict[str, Any]) -> str:
    title = escape(str(ep.get("title", "Untitled episode")))
    link = escape(str(ep.get("link", "https://aican.ai/podcast/episode")))
    guid = escape(str(ep.get("guid", link)))
    pubdate = escape(
        str(ep.get("pubDate", datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S GMT")))
    )
    description = escape(str(ep.get("description", "")))

    # iTunes-specific tags
    itunes_subtitle = escape(str(ep.get("itunes_subtitle", "")))
    itunes_summary = escape(str(ep.get("itunes_summary", description)))
    itunes_duration = escape(str(ep.get("itunes_duration", "00:08:00")))
    itunes_episode = escape(str(ep.get("itunes_episode", "")))
    itunes_season = escape(str(ep.get("itunes_season", "")))
    itunes_explicit = "yes" if ep.get("explicit", False) else "clean"

    # Build iTunes tags
    itunes_tags = ""
    if itunes_subtitle:
        itunes_tags += f"  <itunes:subtitle>{itunes_subtitle}</itunes:subtitle>\n"
    if itunes_summary:
        itunes_tags += f"  <itunes:summary>{itunes_summary}</itunes:summary>\n"
    if itunes_duration:
        itunes_tags += f"  <itunes:duration>{itunes_duration}</itunes:duration>\n"
    if itunes_episode:
        itunes_tags += f"  <itunes:episode>{itunes_episode}</itunes:episode>\n"
    if itunes_season:
        itunes_tags += f"  <itunes:season>{itunes_season}</itunes:season>\n"
    itunes_tags += f"  <itunes:explicit>{itunes_explicit}</itunes:explicit>\n"

    enclosure = ""
    if ep.get("enclosure_url") and ep.get("enclosure_length"):
        etype = escape(str(ep.get("enclosure_type", "audio/wav")))
        eurl = escape(str(ep["enclosure_url"]))
        elen = escape(str(int(ep["enclosure_length"])))
        enclosure = f'  <enclosure url="{eurl}" length="{elen}" type="{etype}"/>\n'

    return (
        f"<item>\n"
        f"  <title>{title}</title>\n"
        f"  <link>{link}</link>\n"
        f"  <guid>{guid}</guid>\n"
        f"  <pubDate>{pubdate}</pubDate>\n"
        f"  <description>{description}</description>\n"
        f"{enclosure}"
        f"{itunes_tags}"
        f"</item>"
    )


def build_rss_feed(episodes: List[Dict[str, Any]], feed_info: Dict[str, Any]) -> str:
    title = escape(str(feed_info.get("title", "AI Daily Podcast")))
    link = escape(str(feed_info.get("link", "https://aican.ai/podcast")))
    description = escape(str(feed_info.get("description", "AI and healthcare updates")))
    language = escape(str(feed_info.get("language", "en-US")))

    # iTunes podcast-specific tags
    itunes_subtitle = escape(
        str(feed_info.get("itunes_subtitle", "Car Talk-style medical education"))
    )
    itunes_author = escape(str(feed_info.get("itunes_author", "AI/O Team")))
    itunes_summary = escape(str(feed_info.get("itunes_summary", description)))
    itunes_owner_name = escape(str(feed_info.get("itunes_owner_name", "AI/O Team")))
    itunes_owner_email = escape(str(feed_info.get("itunes_owner_email", "podcast@aican.ai")))
    itunes_image = escape(
        str(feed_info.get("itunes_image", "https://aican.ai/assets/podcast-cover-3000.png"))
    )
    itunes_category = escape(str(feed_info.get("itunes_category", "Education")))
    itunes_subcategory = escape(str(feed_info.get("itunes_subcategory", "Courses")))
    itunes_explicit = "clean" if not feed_info.get("explicit", False) else "yes"

    # Build iTunes channel tags
    itunes_channel_tags = f"""
  <itunes:subtitle>{itunes_subtitle}</itunes:subtitle>
  <itunes:author>{itunes_author}</itunes:author>
  <itunes:summary>{itunes_summary}</itunes:summary>
  <itunes:owner>
    <itunes:name>{itunes_owner_name}</itunes:name>
    <itunes:email>{itunes_owner_email}</itunes:email>
  </itunes:owner>
  <itunes:image href="{itunes_image}"/>
  <itunes:category text="{itunes_category}">
    <itunes:category text="{itunes_subcategory}"/>
  </itunes:category>
  <itunes:explicit>{itunes_explicit}</itunes:explicit>
  <itunes:type>episodic</itunes:type>"""

    items = "\n".join(_episode_to_rss_item(ep) for ep in episodes)
    rss = (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" '
        f'xmlns:podcast="https://podcastindex.org/namespace/1.0">\n'
        f"<channel>\n"
        f"  <title>{title}</title>\n"
        f"  <link>{link}</link>\n"
        f"  <description>{description}</description>\n"
        f"  <language>{language}</language>\n"
        f"{itunes_channel_tags}\n"
        f"  {items}\n"
        f"</channel>\n"
        f"</rss>\n"
    )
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
