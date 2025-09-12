import process from 'node:process';
import https from 'node:https';

/**
 * Minimal Notion REST call helper
 */
function notion(path, method, body) {
  return new Promise((resolve, reject) => {
    const req = https.request({
      host: 'api.notion.com',
      path, method,
      headers: {
        'Authorization': `Bearer ${process.env.NOTION_TOKEN}`,
        'Content-Type': 'application/json',
        'Notion-Version': '2022-06-28'
      }
    }, res => {
      let data=''; res.on('data', c => data+=c);
      res.on('end', () => resolve({status:res.statusCode, body:data}));
    });
    req.on('error', reject);
    if (body) req.write(JSON.stringify(body));
    req.end();
  });
}

const [,, trace, status, model, prompt, text] = process.argv;
if (!process.env.NOTION_TOKEN || !process.env.NOTION_DB || !trace) {
  process.exit(0); // silently noop if not configured
}

// Create a page in the target DB (simple schema)
const page = {
  parent: { database_id: process.env.NOTION_DB },
  properties: {
    Name: { title: [{ text: { content: `Claude • ${trace}` } }] },
    Trace: { rich_text: [{ text: { content: trace } }] },
    Status: { select: { name: status || 'UNK' } },
    Model: { rich_text: [{ text: { content: model || 'unknown' } }] },
    Timestamp: { date: { start: new Date().toISOString() } }
  },
  children: [
    { object: 'block', type: 'heading_2', heading_2: { rich_text: [{ text: { content: 'Prompt' } }] } },
    { object: 'block', type: 'paragraph', paragraph: { rich_text: [{ text: { content: prompt || '' } }] } },
    { object: 'block', type: 'heading_2', heading_2: { rich_text: [{ text: { content: 'Response' } }] } },
    { object: 'block', type: 'paragraph', paragraph: { rich_text: [{ text: { content: (text || '').slice(0,1900) } }] } }
  ]
};

try {
  const res = await notion('/v1/pages','POST',page);
  if (res.status >= 300) {
    console.error('[Notion] create failed', res.status, res.body?.slice?.(0,400));
  } else {
    console.error('[Notion] page created');
  }
} catch (e) {
  console.error('[Notion] error', e?.message);
}