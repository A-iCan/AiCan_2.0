#!/usr/bin/env bash
set -Eeuo pipefail
if [[ -z "${NOTION_TOKEN:-}" || -z "${NOTION_DATABASE_ID:-}" ]]; then
  echo "[STUB] NOTION_TOKEN/NOTION_DATABASE_ID not set; skipping sync."; exit 0; fi
echo "[STUB] Would sync docs/adr/*.md to Notion DB $NOTION_DATABASE_ID"
# See https://developers.notion.com/reference/post-page