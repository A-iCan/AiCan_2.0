"""
Podcast feed utilities: build RSS and JSON feeds for AI Daily episodes.
Works offline with deterministic output and optional persistence.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Tuple
from xml.sax.saxutils import escape
from pathlib import Path
import json


def _episode_to_rss_item(ep: Dict[str, Any]) -> str:
    title = escape(str(ep.get("title", "Untitled episode")))
    link = escape(str(ep.get("link", "https://aican.ai/podcast/episode")))
    guid = escape(str(ep.get("guid", link)))
    pubdate = escape(str(ep.get("pubDate", datetime.utcnow().strftime("%a, %d %b %Y %H:%M:%S GMT"))))
    description = escape(str(ep.get("description", "")))
    enclosure = ""
    if ep.get("enclosure_url") and ep.get("enclosure_length"):
        etype = escape(str(ep.get("enclosure_type", "audio/wav")))
        eurl = escape(str(ep["enclosure_url"]))
        elen = escape(str(int(ep["enclosure_length"])) )
        enclosure = f"  <enclosure url=\"{eurl}\" length=\"{elen}\" type=\"{etype}\"/>\n"

    return (
        f"<item>\n"
        f"  <title>{title}</title>\n"
        f"  <link>{link}</link>\n"
        f"  <guid>{guid}</guid>\n"
        f"  <pubDate>{pubdate}</pubDate>\n"
        f"  <description>{description}</description>\n"
        f"{enclosure}"
        f"</item>"
    )


def build_rss_feed(episodes: List[Dict[str, Any]], feed_info: Dict[str, Any]) -> str:
    title = escape(str(feed_info.get("title", "AI Daily Podcast")))
    link = escape(str(feed_info.get("link", "https://aican.ai/podcast")))
    description = escape(str(feed_info.get("description", "AI and healthcare updates")))
    language = escape(str(feed_info.get("language", "en-US")))
    items = "\n".join(_episode_to_rss_item(ep) for ep in episodes)
    rss = (
        f"<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
        f"<rss version=\"2.0\">\n"
        f"<channel>\n"
        f"  <title>{title}</title>\n"
        f"  <link>{link}</link>\n"
        f"  <description>{description}</description>\n"
        f"  <language>{language}</language>\n"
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
            item["attachments"] = [{
                "url": ep.get("enclosure_url"),
                "mime_type": ep.get("enclosure_type", "audio/wav"),
                "size_in_bytes": int(ep.get("enclosure_length")),
            }]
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
        "pubDate": datetime.utcnow().strftime("%a, %d %b %Y %H:%M:%S GMT"),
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
