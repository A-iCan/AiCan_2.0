import { chromium } from 'playwright';
import { createHash } from 'crypto';
import Archiver from 'archiver';
import * as mime from 'mime-types';
import sanitizeHtml from 'sanitize-html';
import * as cheerio from 'cheerio';

const ASSET_DIR = 'assets';

function sha256(buf) {
  return createHash('sha256').update(buf).digest('hex');
}

function guessExt(contentType, fallback = 'bin') {
  const ext = mime.extension(contentType || '') || fallback;
  return ext.startsWith('.') ? ext.slice(1) : ext;
}

function absolutize(base, href) {
  try {
    return new URL(href, base).toString();
  } catch (_) {
    return href;
  }
}

function rewriteUrlsInCss(cssText, mapper) {
  // naive but effective: url("...") | url('...') | url(...)
  return cssText.replace(/url\(([^)]+)\)/g, (m, p1) => {
    const raw = p1.trim().replace(/^['"]|['"]$/g, '');
    const mapped = mapper(raw);
    return `url(${JSON.stringify(mapped)})`;
  });
}

function collectInlineJSON($) {
  const found = [];
  $('script').each((_, el) => {
    const type = $(el).attr('type') || '';
    const id = $(el).attr('id') || '';
    const txt = $(el).html() || '';
    if (type.includes('json') || /__APOLLO_STATE__|__NEXT_DATA__|data|story|config/i.test(id)) {
      try {
        const obj = JSON.parse(txt);
        found.push({ id, type, json: obj });
      } catch { /* not JSON */ }
    }
  });
  return found;
}

function heuristicsForGeminiStory(jsonBlocks) {
  // VERY light heuristic: look for keys that resemble storybook payloads
  for (const block of jsonBlocks) {
    const j = block.json;
    if (!j || typeof j !== 'object') continue;
    const keys = Object.keys(j).join(' ').toLowerCase();
    if (/(story|slides|pages|narration|audio|image)/.test(keys)) {
      return j; // first likely candidate
    }
  }
  return null;
}

export async function extractBundle({ url, waitUntil = 'networkidle', timeoutMs = 45000, userAgent }) {
  console.log('🚀 Launching Playwright browser...');
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({
    userAgent: userAgent || undefined,
    bypassCSP: true,
  });
  const page = await context.newPage();

  // Capture response bodies like DevTools → Network
  const assetBlobs = new Map(); // key: absolute URL, val: { buf, contentType }

  page.on('response', async (response) => {
    try {
      const req = response.request();
      const url = response.url();
      const ct = response.headers()['content-type'] || '';
      const isAsset = /^(image|audio|video|font|application\/font|application\/octet-stream)/.test(ct) ||
                      url.match(/\.(png|jpe?g|gif|webp|svg|mp3|wav|ogg|m4a|mp4|webm|woff2?|ttf|otf)(\?|$)/i);
      const isCss = ct.includes('text/css') || url.endsWith('.css');

      if (isAsset || isCss) {
        const buf = await response.body();
        assetBlobs.set(url, { buf, contentType: ct || 'application/octet-stream', isCss });
        console.log(`   📦 Captured: ${url.substring(0, 80)}... (${buf.length} bytes)`);
      }
    } catch (_) { /* ignore failed bodies */ }
  });

  // Navigate
  console.log('📡 Navigating to:', url);
  await page.goto(url, { waitUntil, timeout: timeoutMs });

  // Let late network trickle in a moment
  console.log('⏳ Waiting for late network requests...');
  await page.waitForTimeout(1200);

  // Grab HTML
  console.log('📄 Extracting HTML...');
  let rawHtml = await page.content();

  // Basic sanitize (keep layout & media)
  const sanitized = sanitizeHtml(rawHtml, {
    allowedTags: false, // allow all, but...
    allowedAttributes: false, // ...allow attributes too
    // (You can tighten this if you plan to host previews.)
  });

  const $ = cheerio.load(sanitized);

  // Inline JSON blocks
  console.log('🔍 Looking for inline JSON blocks...');
  const jsonBlocks = collectInlineJSON($);
  const storyCandidate = heuristicsForGeminiStory(jsonBlocks);
  console.log(`   Found ${jsonBlocks.length} JSON blocks, story candidate:`, !!storyCandidate);

  // Build asset map and rewrite HTML/CSS
  const originalToLocal = new Map(); // abs URL → local path in /assets

  console.log('🔄 Rewriting asset paths...');
  const mappedAssets = [];
  for (const [absUrl, { buf, contentType, isCss }] of assetBlobs.entries()) {
    const hash = sha256(buf).slice(0, 16);
    const ext = isCss ? 'css' : guessExt(contentType, 'bin');
    const localPath = `${ASSET_DIR}/${hash}.${ext}`;

    originalToLocal.set(absUrl, localPath);

    let data = buf;
    // If CSS, rewrite url(...) within
    if (isCss) {
      const cssText = buf.toString('utf-8');
      const rewrittenCss = rewriteUrlsInCss(cssText, (raw) => {
        if (/^data:|^blob:|^#/.test(raw)) return raw;
        const abs = absolutize(url, raw);
        return originalToLocal.get(abs) || abs;
      });
      data = Buffer.from(rewrittenCss, 'utf-8');
    }

    mappedAssets.push({
      originalUrl: absUrl,
      localPath,
      contentType,
      base64: data.toString('base64'),
      bytes: data.length,
    });
  }

  // Rewrite HTML src/href attributes
  console.log('🔄 Rewriting HTML attributes...');
  const ATTRS = [
    ['img', 'src'], ['image', 'href'], // SVG
    ['audio', 'src'], ['video', 'src'], ['source', 'src'], ['track', 'src'],
    ['link', 'href'],
  ];

  for (const [tag, attr] of ATTRS) {
    $(tag).each((_, el) => {
      const val = $(el).attr(attr);
      if (!val) return;
      if (/^data:|^blob:|^#/.test(val)) return;
      const abs = absolutize(url, val);
      const local = originalToLocal.get(abs);
      if (local) {
        $(el).attr(attr, local);
      }
    });
  }

  // Optionally strip scripts to avoid executing site JS in preview
  console.log('🧹 Removing scripts...');
  $('script').remove();

  const rewrittenHtml = $.html();

  const bundle = {
    metadata: {
      sourceUrl: url,
      fetchedAt: new Date().toISOString(),
      assetCount: mappedAssets.length,
    },
    html: rewrittenHtml,
    assets: mappedAssets, // [{ originalUrl, localPath, contentType, base64, bytes }]
    originalToLocal: Object.fromEntries(originalToLocal.entries()),
    jsonBlocks,
    storyCandidate, // likely story/slide schema if detected
  };

  await page.close();
  await context.close();
  await browser.close();
  
  console.log('✅ Extraction complete!');
  console.log(`   📦 Assets: ${mappedAssets.length}`);
  console.log(`   📄 HTML size: ${rewrittenHtml.length} bytes`);
  
  return bundle;
}

export async function zipBundle(bundle, writableStream) {
  console.log('📦 Creating ZIP archive...');
  const archive = Archiver('zip', { zlib: { level: 9 } });
  archive.pipe(writableStream);

  // index.html
  archive.append(bundle.html, { name: 'index.html' });

  // assets
  for (const a of bundle.assets) {
    const buf = Buffer.from(a.base64, 'base64');
    archive.append(buf, { name: a.localPath });
  }

  // info.json
  archive.append(Buffer.from(JSON.stringify({
    metadata: bundle.metadata,
    originalToLocal: bundle.originalToLocal,
    storyCandidate: bundle.storyCandidate,
    jsonBlocksCount: (bundle.jsonBlocks || []).length,
  }, null, 2)), { name: 'info.json' });

  await archive.finalize();
  console.log('✅ ZIP created!');
}

