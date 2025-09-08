#!/usr/bin/env node
// Streams S³ events to a Notion database.
const { createClient } = require('redis');

const REDIS_URL = process.env.S3_REDIS_URL || 'redis://127.0.0.1:6379';
const NOTION_TOKEN = process.env.NOTION_API_KEY || '';
const NOTION_DB_ID = process.env.NOTION_DB_ID || '';
const NOTION_VERSION = process.env.NOTION_VERSION || '2022-06-28';

// Channels to watch (adjust as you like)
const CHANNELS = (process.env.S3_STORY_CHANNELS || 's3.tasks,s3.gps,s3.metrics').split(',').map(s=>s.trim());

if (!NOTION_TOKEN || !NOTION_DB_ID) {
  console.error('NOTION_API_KEY and NOTION_DB_ID are required');
  process.exit(1);
}

async function notionCreate(title, payload) {
  const children = [{
    object: "block",
    type: "code",
    code: {
      rich_text: [{ type: "text", text: { content: JSON.stringify(payload, null, 2).slice(0, 1800) } }],
      language: "json"
    }
  }];

  const body = {
    parent: { database_id: NOTION_DB_ID },
    properties: {
      Name: { title: [{ text: { content: title } }] }
    },
    children
  };

  const r = await fetch('https://api.notion.com/v1/pages', {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${NOTION_TOKEN}`,
      'Notion-Version': NOTION_VERSION,
      'Content-Type': 'application/json'
    },
    body: JSON.stringify(body)
  });
  if (!r.ok) {
    const txt = await r.text();
    console.error('Notion error:', r.status, txt);
  }
}

(async()=>{
  const sub = createClient({ url: REDIS_URL });
  await sub.connect();
  await sub.subscribe(CHANNELS, async (raw, chan) => {
    let msg = raw;
    try { msg = JSON.parse(raw); } catch {}
    const ts = new Date().toISOString();
    const title = `[${chan}] ${msg?.type || 'event'} — ${ts}`;
    await notionCreate(title, { chan, ts, msg });
  });
  console.log('s3-story-notion: listening on', CHANNELS.join(','));
})();
