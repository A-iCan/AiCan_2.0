// background.js (MV3 service worker)
// - Attaches to active tab via chrome.debugger
// - Captures response bodies (images/audio/css)
// - Pulls HTML, sanitizes, rewrites asset refs → assets/<hash>.<ext>
// - Builds ZIP (index.html + assets + info.json) and downloads via chrome.downloads

import { b64ToUint8, sha256Hex, guessExt, absolutize, rewriteUrlsInCss, simpleSanitizeHtml, collectInlineJSON, heuristicsForStory, zipStore } from './lib/util.js';

const sessions = new Map(); // tabId -> { attached, assets: Map(url->{buf,ct,isCss}), html: '', baseUrl: '', startedAt }

chrome.runtime.onMessage.addListener((msg, sender, sendReply) => {
  if (msg?.type === 'RECON_START') startCapture(sender.tab.id).then(()=>sendReply({ok:true}));
  if (msg?.type === 'RECON_STOP') stopAndExport(sender.tab.id).then(r=>sendReply(r));
  if (msg?.type === 'RECON_STATUS') sendReply({ running: !!sessions.get(sender.tab.id) });
  return true;
});

async function startCapture(tabId) {
  if (sessions.get(tabId)?.attached) return;
  await chrome.debugger.attach({ tabId }, '1.3');
  await chrome.debugger.sendCommand({ tabId }, 'Network.enable', { maxTotalBufferSize: 100 * 1024 * 1024 });
  await chrome.debugger.sendCommand({ tabId }, 'Page.enable');

  const state = { attached: true, assets: new Map(), html: '', baseUrl: '', startedAt: new Date().toISOString() };
  sessions.set(tabId, state);

  chrome.debugger.onEvent.addListener(async (src, method, params) => {
    if (!src.tabId || src.tabId !== tabId) return;

    if (method === 'Page.domContentEventFired') {
      // set base url once
      const { result } = await chrome.debugger.sendCommand(src, 'Runtime.evaluate', { expression: 'location.href', returnByValue: true });
      state.baseUrl = result.value || '';
    }

    if (method === 'Network.responseReceived') {
      try {
        const { response, requestId } = params;
        const ct = (response.headers['content-type'] || response.mimeType || '').toLowerCase();
        const url = response.url;
        const isCss = ct.includes('text/css') || url.endsWith('.css');
        const isAsset = /^(image|audio|video|font)/.test(ct) || /(\.(png|jpe?g|gif|webp|svg|mp3|wav|ogg|m4a|mp4|webm|woff2?|ttf|otf))(\?|$)/i.test(url) || isCss;
        if (!isAsset) return;

        const bodyRes = await chrome.debugger.sendCommand(src, 'Network.getResponseBody', { requestId }).catch(()=>null);
        if (!bodyRes) return;
        const buf = bodyRes.base64Encoded ? b64ToUint8(bodyRes.body) : new TextEncoder().encode(bodyRes.body);
        state.assets.set(url, { buf, ct, isCss });
      } catch (_) {}
    }
  });
}

async function stopAndExport(tabId) {
  const state = sessions.get(tabId);
  if (!state) return { ok:false, error:'No session' };

  // Get sanitized HTML from the page
  const [res] = await chrome.scripting.executeScript({
    target: { tabId },
    func: () => document.documentElement.outerHTML
  });
  const rawHtml = res?.result || '';
  const sanitized = simpleSanitizeHtml(rawHtml);

  // Build map original->local and asset payloads
  const originalToLocal = new Map();
  const files = []; // for ZIP
  const mappedAssets = [];

  for (const [absUrl, { buf, ct, isCss }] of state.assets.entries()) {
    const hash = (await sha256Hex(buf)).slice(0, 16);
    const ext = isCss ? 'css' : guessExt(ct, 'bin');
    const localPath = `assets/${hash}.${ext}`;
    originalToLocal.set(absUrl, localPath);

    let data = buf;
    if (isCss) {
      const cssText = new TextDecoder().decode(buf);
      const rewritten = rewriteUrlsInCss(cssText, (raw) => {
        if (/^data:|^blob:|^#/.test(raw)) return raw;
        const abs = absolutize(state.baseUrl || '', raw);
        return originalToLocal.get(abs) || abs;
      });
      data = new TextEncoder().encode(rewritten);
    }

    files.push({ name: localPath, data });
    mappedAssets.push({ originalUrl: absUrl, localPath, contentType: ct, bytes: data.length });
  }

  // Rewrite src/href in HTML
  let html = sanitized;
  const ATTRS = [ ['img','src'], ['image','href'], ['audio','src'], ['video','src'], ['source','src'], ['track','src'], ['link','href'] ];
  for (const [tag, attr] of ATTRS) {
    // naive rewrite using regex per tag+attr
    html = html.replace(new RegExp(`<${tag}([^>]*?)${attr}="(.*?)"`, 'gi'), (m, pre, val) => {
      if (/^data:|^blob:|^#/.test(val)) return m;
      const abs = absolutize(state.baseUrl || '', val);
      const local = originalToLocal.get(abs);
      return local ? m.replace(val, local) : m;
    });
  }

  // Collect inline JSON (for optional story candidate)
  const blocks = collectInlineJSON(sanitized);
  const storyCandidate = heuristicsForStory(blocks);

  // info.json
  const info = {
    metadata: {
      sourceUrl: state.baseUrl,
      fetchedAt: new Date().toISOString(),
      assetCount: mappedAssets.length,
      startedAt: state.startedAt
    },
    originalToLocal: Object.fromEntries(originalToLocal.entries()),
    jsonBlocksCount: blocks.length,
    storyCandidate
  };
  files.push({ name: 'info.json', data: new TextEncoder().encode(JSON.stringify(info, null, 2)) });

  // index.html
  files.push({ name: 'index.html', data: new TextEncoder().encode(html) });

  const zipBlob = await zipStore(files);
  const url = URL.createObjectURL(zipBlob);
  await chrome.downloads.download({ url, filename: 'reconstruction.zip', saveAs: true });

  // detach & cleanup
  try { await chrome.debugger.detach({ tabId }); } catch {}
  sessions.delete(tabId);
  return { ok:true };
}

