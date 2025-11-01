// sw.js (module)

// Keep service worker alive (Manifest V3 issue workaround)
// Service workers normally terminate after 30s of inactivity
let keepAliveInterval;
chrome.runtime.onStartup.addListener(() => {
  console.log('[AiCan SW] Service worker started');
  startKeepAlive();
});
// Consolidated onInstalled listener
chrome.runtime.onInstalled.addListener(() => {
  console.log('[AiCan SW] Extension installed/updated');
  // Set default configuration
  chrome.storage.sync.set({
    BACKEND_URL: 'http://localhost:3003/api/pipeline',
    AUTO_POST: true,
    IDLE_SECS: 8
  });
  startKeepAlive();
});

function startKeepAlive() {
  if (keepAliveInterval) clearInterval(keepAliveInterval);
  // Ping every 20 seconds to keep SW alive
  keepAliveInterval = setInterval(() => {
    console.log('[AiCan SW] Keep-alive ping');
  }, 20000);
}
startKeepAlive(); // Start immediately on load

const ORIGINS = new Set([
  'gemini.google.com',
  'clients6.google.com',
  'www.gstatic.com',
  'lh3.googleusercontent.com'
]);

// tabId -> session state
const S = new Map(); // {attached, assets:[], slides:[], title, lastTick}

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  const tabId = sender.tab?.id;
  if (!tabId) return;

  const st = state(tabId);

  if (msg.type === 'storybook:detected') {
    st.title = msg.title || st.title || 'Gemini Story';
    attach(tabId).catch(console.error);
    return sendResponse({ ok: true });
  }

  if (msg.type === 'storybook:slide') {
    // Ensure debugger is attached before accepting slides (with retry limit)
    if (!st.attached && st.attachRetries < 3) {
      console.warn('[AiCan SW] Debugger not attached, attempting reattach for tab', tabId, '(attempt', st.attachRetries + 1, '/3)');
      attach(tabId).catch(err => {
        console.error('[AiCan SW] Emergency reattach failed:', err.message);
      });
    }
    
    st.slides.push({
      index: msg.index ?? Date.now(),
      caption: msg.text || '',
      t0: Date.now(),
      image: null,
      audio: null
    });
    st.lastTick = Date.now();
    debounceFlush(tabId);
    return sendResponse({ ok: true });
  }

  if (msg.type === 'export:now') {
    flush(tabId, true).catch(console.error);
    return sendResponse({ ok: true });
  }
});

chrome.tabs.onRemoved.addListener(tabId => {
  const st = S.get(tabId);
  if (st?.attached) detach(tabId);
  S.delete(tabId);
});

function state(tabId){
  if (!S.has(tabId)) S.set(tabId, {
    attached: false, title: 'Gemini Story',
    assets: [], slides: [], lastTick: 0,
    attachRetries: 0 // Track retry attempts
  });
  return S.get(tabId);
}

async function attach(tabId){
  const st = state(tabId);
  if (st.attached) return;
  
  // Check retry limit (prevent infinite loops) - TEMPORARILY DISABLED FOR TESTING
  // if (st.attachRetries >= 3) {
  //   console.warn('[AiCan SW] Max attach retries reached for tab', tabId, '- stopping attempts');
  //   return;
  // }
  
  // Validate tab URL before attempting attach
  try {
    const tab = await chrome.tabs.get(tabId);
    const url = tab.url || '';
    
    // Don't attach to chrome-extension:// or restricted URLs
    if (url.startsWith('chrome-extension://') || 
        url.startsWith('chrome://') ||
        !url.includes('gemini.google.com')) {
      console.warn('[AiCan SW] Cannot attach debugger to restricted URL:', url);
      return;
    }
  } catch (err) {
    console.warn('[AiCan SW] Tab check failed:', err.message);
    return;
  }
  
  st.attachRetries++;
  
  try {
    await chrome.debugger.attach({ tabId }, '1.3');
    st.attached = true;
    st.attachRetries = 0; // Reset on success
    await chrome.debugger.sendCommand({ tabId }, 'Network.enable', { maxTotalBufferSize: 120_000_000 });
    console.log('[AiCan SW] Debugger attached to tab', tabId);
  } catch (error) {
    const errMsg = error.message || '';
    console.error('[AiCan SW] Debugger attach failed:', error);
    st.attached = false;
    
    // Stop retrying on forbidden errors
    if (errMsg.includes('chrome-extension://') || 
        errMsg.includes('Cannot access')) {
      console.warn('[AiCan SW] Forbidden URL - stopping attach attempts for tab', tabId);
      st.attachRetries = 999; // Block further attempts
    }
    
    throw error;
  }

  chrome.debugger.onEvent.addListener((src, method, params) => {
    if (src.tabId !== tabId) return;
    if (method === 'Network.responseReceived') onResp(tabId, params);
    if (method === 'Network.loadingFinished') onDone(tabId, params);
  });
}

// Handle debugger detachment (critical for Manifest V3)
chrome.debugger.onDetach.addListener((source, reason) => {
  const tabId = source.tabId;
  console.warn('[AiCan SW] Debugger detached from tab', tabId, 'Reason:', reason);
  const st = S.get(tabId);
  if (st) {
    st.attached = false;
    
    // Only attempt reattach if under retry limit and reason isn't "target_closed"
    if (st.attachRetries < 3 && reason !== 'target_closed') {
      setTimeout(() => {
        console.log('[AiCan SW] Attempting to reattach debugger to tab', tabId, '(attempt', st.attachRetries + 1, '/3)');
        attach(tabId).catch(err => {
          console.error('[AiCan SW] Reattach failed:', err.message);
        });
      }, 1000);
    } else {
      console.log('[AiCan SW] Not reattaching (retries:', st.attachRetries, 'reason:', reason, ')');
    }
  }
});

async function detach(tabId){
  try { await chrome.debugger.detach({ tabId }); } catch {}
  const st = state(tabId);
  st.attached = false;
}

const pending = new Map(); // reqId -> {tabId,url,mime,ts}
function onResp(tabId, { requestId, response }){
  const url = response?.url || '';
  let host = '';
  try { host = new URL(url).hostname; } catch { return; }
  if (!ORIGINS.has(host)) return;
  const mime = (response?.mimeType || '').toLowerCase();
  if (!mime.startsWith('image/') && !mime.startsWith('audio/')) return;
  pending.set(requestId, { tabId, url, mime, ts: Date.now() });
}
function onDone(tabId, { requestId }){
  const meta = pending.get(requestId);
  if (!meta) return;
  pending.delete(requestId);
  chrome.debugger.sendCommand({ tabId }, 'Network.getResponseBody', { requestId }, body => {
    if (!body) return;
    const st = state(tabId);
    const base64 = body.base64Encoded ? body.body : btoa(body.body);
    st.assets.push({ url: meta.url, mime: meta.mime, base64, t: Date.now() });

    // naive association: latest slide within 8s window
    const slide = [...st.slides].reverse().find(s => (!s.image || !s.audio) && (Date.now() - s.t0 < 8000));
    if (slide) {
      if (meta.mime.startsWith('image/') && !slide.image) slide.image = `data:${meta.mime};base64,${base64}`;
      if (meta.mime.startsWith('audio/') && !slide.audio) slide.audio = `data:${meta.mime};base64,${base64}`;
    }
    st.lastTick = Date.now();
    debounceFlush(tabId);
  });
}

const timers = new Map();
function debounceFlush(tabId){
  clearTimeout(timers.get(tabId));
  chrome.storage.sync.get(['AUTO_POST','IDLE_SECS'], cfg => {
    const ms = (cfg.IDLE_SECS || 8) * 1000;
    const t = setTimeout(() => flush(tabId, !!cfg.AUTO_POST), ms);
    timers.set(tabId, t);
  });
}

async function flush(tabId, autoPost){
  const st = state(tabId);
  if (!st.slides.length) return;

  // sort & clean
  const slides = [...st.slides]
    .sort((a,b) => (a.index - b.index) || (a.t0 - b.t0))
    .map((s, i) => ({
      id: String(i+1),
      title: `Page ${i+1}`,
      caption: s.caption || '',
      image: s.image || null,
      audio: s.audio || null
    }));

  // Check if we have any assets before posting
  const hasAssets = slides.some(s => s.image || s.audio);
  
  if (!hasAssets) {
    console.warn('[AiCan] No assets captured (debugger may not be attached) - skipping POST to avoid 400 error');
    console.log('[AiCan] Tip: Ensure you are on gemini.google.com/app creating a NEW storybook (not viewing shared one)');
    return;
  }

  const manifest = {
    title: st.title || 'Gemini Story',
    createdAt: new Date().toISOString(),
    slides
  };

  if (!autoPost) {
    console.log('[AiCan] Manifest ready (autoPost=false)', manifest);
    return;
  }

  const { BACKEND_URL, API_KEY } = await chrome.storage.sync.get(['BACKEND_URL', 'API_KEY']);
  if (!BACKEND_URL) return;

  // Get the current tab URL to send as sourceUrl
  let sourceUrl = '';
  try {
    const tab = await chrome.tabs.get(tabId);
    sourceUrl = tab.url || '';
  } catch (err) {
    console.warn('[AiCan] Could not get tab URL:', err.message);
  }

  try {
    const headers = { 'content-type': 'application/json' };
    
    // Add X-AiCan-Key header if API_KEY is configured (per Protocol v0.2)
    if (API_KEY) {
      headers['x-aican-key'] = API_KEY;
    }
    
    const res = await fetch(BACKEND_URL, {
      method: 'POST',
      headers,
      body: JSON.stringify({ 
        sourceUrl,  // New API format
        manifest    // Keep manifest for backward compat/debugging
      })
    });
    console.log('[AiCan] POST →', res.status, 'sourceUrl:', sourceUrl);
    if (res.status === 400) {
      const errorText = await res.text();
      console.error('[AiCan] Backend rejected (400):', errorText);
    } else if (!res.ok) {
      const errorText = await res.text();
      console.error('[AiCan] Backend error (' + res.status + '):', errorText);
    }
  } catch (e) {
    console.warn('[AiCan] POST failed', e);
  }
}

