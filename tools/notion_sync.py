import json
import os
import sys
from pathlib import Path

import requests

NOTION_API = "https://api.notion.com/v1/"
HEADERS = {
    "Authorization": f"Bearer {os.environ['NOTION_API_KEY']}",
    "Notion-Version": "2022-06-28",
    "Content-Type": "application/json",
}


def find_or_create_page(db_id, meta, links):
    # naive: create a row each run
    payload = {
        "parent": {"database_id": db_id},
        "properties": {
            "Title": {"title": [{"text": {"content": meta["title"]}}]},
            "Slug": {"rich_text": [{"text": {"content": meta["slug"]}}]},
            "Status": {"select": {"name": "Published"}},
            "MP3": {"url": links.get("mp3", "")},
            "Teaser": {"url": links.get("teaser", "")},
        },
    }
    r = requests.post(NOTION_API + "pages", headers=HEADERS, json=payload, timeout=60)
    r.raise_for_status()


def main(ep_dir=None):
    # derive from last build
    if not ep_dir:
        # fallback if passed through outputs later
        ep_dir = "content/episode-001"
    meta = json.loads(Path(ep_dir, "metadata.json").read_text(encoding="utf-8"))

    # If you want to attach release assets, wire in URLs here:
    links = {"mp3": "", "teaser": ""}  # can be set from release step’s outputs
    db_id = os.environ["NOTION_DATABASE_ID"]
    find_or_create_page(db_id, meta, links)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
