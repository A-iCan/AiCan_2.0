// background.js - v2.0 (Optimized with Auto-Upload)
// Service worker for MV3 with optimized timing and auto-upload to backend

import { b64ToUint8, sha256Hex, guessExt, absolutize, rewriteUrlsInCss, simpleSanitizeHtml, collectInlineJSON, heuristicsForStory, zipStore } from './lib/util.js';

const AICAN_PREFIX = '[Background v2.1-exp]';

// Session management
const sessions = new Map(); // tabId → state

// Configuration
const CONFIG = {
  autoTimeoutMs: 180000, // 3 minutes idle timeout (increased for React SPAs)
  networkBufferSize: 150 * 1024 * 1024, // 150MB
  debuggerVersion: '1.3'
};

function log(...args) {
  console.log(AICAN_PREFIX, ...args);
}

function warn(...args) {
  console.warn(AICAN_PREFIX, ...args);
}

function error(...args) {
  console.error(AICAN_PREFIX, ...args);
}

// ========================================
// AUTO-DETECTION (URL patterns)
// ========================================

const GEMINI_PATTERNS = [
  /https?:\/\/gemini\.google\.com\/share\/[a-z0-9]+/i,
  /https?:\/\/.*\.google\.com\/.*storybook/i
];

function isGeminiStorybook(url) {
  return GEMINI_PATTERNS.some(rx => rx.test(url));
}

// ========================================
// TAB MONITORING (Auto-trigger)
// ========================================

chrome.tabs.onUpdated.addListener(async (tabId, info, tab) => {
  if (info.status !== 'complete' || !tab.url) return;
  
  // Check if auto-mode is enabled
  const { autoMode } = await chrome.storage.sync.get('autoMode');
  if (!autoMode) return;
  
  // Check if URL matches Gemini Storybook
  if (!isGeminiStorybook(tab.url)) return;
  
  // Check if already capturing
  if (sessions.get(tabId)?.attached) {
    log(`Already capturing tab ${tabId}`);
    return;
  }
  
  log(`🎯 Auto-detected Gemini Storybook: ${tab.url}`);
  log(`Starting auto-capture...`);
  
  // Start capture automatically
  await startCapture(tabId).catch(err => {
    error(`Auto-capture failed for tab ${tabId}:`, err);
  });
});

// ========================================
// MESSAGE HANDLERS
// ========================================

chrome.runtime.onMessage.addListener((msg, sender, sendReply) => {
  log('📨 Received message:', msg.type);
  
  if (msg?.type === 'RECON_START') {
    startCapture(sender.tab.id)
      .then(() => sendReply({ ok: true }))
      .catch(err => sendReply({ ok: false, error: err.message }));
    return true;
  }
  
  if (msg?.type === 'RECON_STOP') {
    stopAndExport(sender.tab.id, { upload: msg.upload || false })
      .then(r => sendReply(r))
      .catch(err => sendReply({ ok: false, error: err.message }));
    return true;
  }
  
  if (msg?.type === 'RECON_STATUS') {
    const state = sessions.get(sender.tab.id);
    sendReply({
      running: !!state?.attached,
      assetsCount: state?.assets.size || 0,
      startedAt: state?.startedAt
    });
    return true;
  }
});

// ========================================
// CAPTURE LOGIC
// ========================================

async function startCapture(tabId) {
  if (sessions.get(tabId)?.attached) {
    log(`Already capturing tab ${tabId}`);
    return;
  }
  
  log(`🚀 Starting capture for tab ${tabId}`);
  
  try {
    // Attach debugger
    await chrome.debugger.attach({ tabId }, CONFIG.debuggerVersion);
    log(`✅ Debugger attached to tab ${tabId}`);
    
    // Enable Network domain
    await chrome.debugger.sendCommand({ tabId }, 'Network.enable', {
      maxTotalBufferSize: CONFIG.networkBufferSize
    });
    
    // Enable Page domain
    await chrome.debugger.sendCommand({ tabId }, 'Page.enable');
    
    // Initialize state
    const state = {
      attached: true,
      assets: new Map(), // url → { buf, ct, isCss }
      baseUrl: '',
      startedAt: new Date().toISOString(),
      lastNetworkActivity: Date.now(),
      idleTimer: null
    };
    
    sessions.set(tabId, state);
    log(`✅ Session initialized for tab ${tabId}`);
    
    // Setup idle timeout (auto-stop if no network activity)
    const resetIdleTimer = () => {
      clearTimeout(state.idleTimer);
      state.idleTimer = setTimeout(() => {
        log(`⏱️  Idle timeout reached for tab ${tabId}, stopping capture`);
        stopAndExport(tabId, { upload: true });
      }, CONFIG.autoTimeoutMs);
    };
    
    resetIdleTimer();
    
    // Listen for debugger events
    chrome.debugger.onEvent.addListener(async (src, method, params) => {
      if (!src.tabId || src.tabId !== tabId) return;
      
      // Get base URL once
      if (method === 'Page.domContentEventFired') {
        try {
          const { result } = await chrome.debugger.sendCommand(src, 'Runtime.evaluate', {
            expression: 'location.href',
            returnByValue: true
          });
          state.baseUrl = result.value || '';
          log(`📍 Base URL: ${state.baseUrl}`);
        } catch (err) {
          warn('Failed to get base URL:', err);
        }
      }
      
      // Reset idle timer on any network activity
      if (method.startsWith('Network.')) {
        state.lastNetworkActivity = Date.now();
        resetIdleTimer();
      }
      
      // Capture asset responses
      if (method === 'Network.responseReceived') {
        try {
          const { response, requestId } = params;
          const ct = (response.headers['content-type'] || response.mimeType || '').toLowerCase();
          const url = response.url;
          
          // Check if this is an asset we want
          const isCss = ct.includes('text/css') || url.endsWith('.css');
          const isAsset = /^(image|audio|video|font)/.test(ct) ||
                         /(\.(png|jpe?g|gif|webp|svg|mp3|wav|ogg|m4a|mp4|webm|woff2?|ttf|otf))(\?|$)/i.test(url) ||
                         isCss;
          
          if (!isAsset) return;
          
          // Get response body
          const bodyRes = await chrome.debugger.sendCommand(src, 'Network.getResponseBody', { requestId }).catch(() => null);
          if (!bodyRes) return;
          
          // Convert to buffer
          const buf = bodyRes.base64Encoded
            ? b64ToUint8(bodyRes.body)
            : new TextEncoder().encode(bodyRes.body);
          
          // Store in session
          state.assets.set(url, { buf, ct, isCss });
          log(`📦 Captured: ${url.split('/').pop()} (${(buf.length / 1024).toFixed(1)} KB)`);
          
        } catch (err) {
          // Silently ignore errors (some responses can't be captured)
        }
      }
    });
    
    // Trigger content script auto-drive
    log(`🎬 Triggering content script auto-drive...`);
    await chrome.tabs.sendMessage(tabId, {
      type: 'CONTENT_DRIVE',
      pagesMax: 48,
      perPageWaitMs: 5500,
      initialWaitMs: 3000
    }).catch(err => {
      warn('Content script not ready or failed:', err);
    });
    
  } catch (err) {
    error(`Failed to start capture for tab ${tabId}:`, err);
    sessions.delete(tabId);
    throw err;
  }
}

async function stopAndExport(tabId, { upload = false } = {}) {
  const state = sessions.get(tabId);
  if (!state) {
    return { ok: false, error: 'No session found' };
  }
  
  log(`🛑 Stopping capture for tab ${tabId}`);
  clearTimeout(state.idleTimer);
  
  try {
    // Get HTML from page
    const [res] = await chrome.scripting.executeScript({
      target: { tabId },
      func: () => document.documentElement.outerHTML
    });
    
    const rawHtml = res?.result || '';
    const sanitized = simpleSanitizeHtml(rawHtml);
    
    log(`📄 Captured HTML (${(rawHtml.length / 1024).toFixed(1)} KB)`);
    
    // Build asset map and ZIP files
    const originalToLocal = new Map();
    const files = [];
    const mappedAssets = [];
    
    log(`📦 Processing ${state.assets.size} assets...`);
    
    for (const [absUrl, { buf, ct, isCss }] of state.assets.entries()) {
      const hash = (await sha256Hex(buf)).slice(0, 16);
      const ext = isCss ? 'css' : guessExt(ct, 'bin');
      const localPath = `assets/${hash}.${ext}`;
      
      originalToLocal.set(absUrl, localPath);
      
      let data = buf;
      
      // Rewrite CSS urls
      if (isCss) {
        const cssText = new TextDecoder().decode(buf);
        const rewritten = rewriteUrlsInCss(cssText, (raw) => {
          if (/^data:|^blob:|^#/.test(raw)) return raw;
          try {
            const abs = new URL(raw, state.baseUrl).toString();
            return originalToLocal.get(abs) || raw;
          } catch {
            return raw;
          }
        });
        data = new TextEncoder().encode(rewritten);
      }
      
      files.push({ name: localPath, data });
      mappedAssets.push({
        originalUrl: absUrl,
        localPath,
        contentType: ct,
        bytes: data.length
      });
    }
    
    // Rewrite HTML
    let html = sanitized;
    const ATTRS = [
      ['img', 'src'],
      ['image', 'href'],
      ['audio', 'src'],
      ['video', 'src'],
      ['source', 'src'],
      ['track', 'src'],
      ['link', 'href']
    ];
    
    for (const [tag, attr] of ATTRS) {
      html = html.replace(
        new RegExp(`<${tag}([^>]*?)${attr}="(.*?)"`, 'gi'),
        (m, pre, val) => {
          if (/^data:|^blob:|^#/.test(val)) return m;
          let abs = val;
          try {
            abs = new URL(val, state.baseUrl).toString();
          } catch {}
          const local = originalToLocal.get(abs);
          return local ? m.replace(val, local) : m;
        }
      );
    }
    
    // Collect JSON blocks
    const blocks = collectInlineJSON(sanitized);
    const storyCandidate = heuristicsForStory(blocks);
    
    // Create info.json
    const info = {
      metadata: {
        sourceUrl: state.baseUrl,
        fetchedAt: new Date().toISOString(),
        startedAt: state.startedAt,
        assetCount: mappedAssets.length
      },
      originalToLocal: Object.fromEntries(originalToLocal.entries()),
      jsonBlocksCount: blocks.length,
      storyCandidate
    };
    
    files.push({ name: 'info.json', data: new TextEncoder().encode(JSON.stringify(info, null, 2)) });
    files.push({ name: 'index.html', data: new TextEncoder().encode(html) });
    
    // Create ZIP
    log(`📦 Creating ZIP with ${files.length} files...`);
    const zipBlob = await zipStore(files);
    
    // Upload or download
    if (upload) {
      const { backendUrl } = await chrome.storage.sync.get('backendUrl');
      
      if (backendUrl) {
        log(`📤 Uploading to ${backendUrl}...`);
        
        try {
          const buf = new Uint8Array(await zipBlob.arrayBuffer());
          const response = await fetch(backendUrl, {
            method: 'POST',
            headers: {
              'Content-Type': 'application/zip',
              'X-Source-URL': state.baseUrl,
              'X-Job-Id': crypto.randomUUID()
            },
            body: buf
          });
          
          if (!response.ok) {
            throw new Error(`Backend error: ${response.status}`);
          }
          
          const result = await response.json();
          log('✅ Backend processing complete:', result);
          
          // Show notification
          await chrome.notifications.create({
            type: 'basic',
            iconUrl: 'icon128.png',
            title: 'Gemini Storybook Extracted!',
            message: result.youtube
              ? `Video uploaded: ${result.youtube}`
              : `Video ready: ${result.video}`
          });
          
          return { ok: true, ...result };
        } catch (err) {
          error('Upload failed:', err);
          // Fall through to local download
        }
      }
    }
    
    // Local download
    const url = URL.createObjectURL(zipBlob);
    const filename = `gemini-storybook-${Date.now()}.zip`;
    
    await chrome.downloads.download({
      url,
      filename,
      saveAs: true
    });
    
    log(`✅ Downloaded: ${filename}`);
    
    return { ok: true, filename, assetsCount: mappedAssets.length };
    
  } catch (err) {
    error('Export failed:', err);
    return { ok: false, error: err.message };
  } finally {
    // Cleanup
    try {
      await chrome.debugger.detach({ tabId });
    } catch {}
    sessions.delete(tabId);
    log(`✅ Session cleaned up for tab ${tabId}`);
  }
}

log('✅ Background script v2.0 loaded and ready');

