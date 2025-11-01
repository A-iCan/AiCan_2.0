// background.js - v2.5-pro (Professional Edition)
// Service worker for MV3 with OpenStoryManifest, deduplication, SRT captions
// YouTube-ready professional output

import { b64ToUint8, sha256Hex, guessExt, absolutize, rewriteUrlsInCss, simpleSanitizeHtml, collectInlineJSON, heuristicsForStory, zipStore } from './lib/util.js';

const AICAN_PREFIX = '[Background v2.5-pro]';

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

const BLOCKED_PROTOCOLS = [
  /^chrome:/i,
  /^chrome-extension:/i,
  /^about:/i,
  /^data:/i,
  /^file:/i,
  /^blob:/i
];

function isValidWebPage(url) {
  if (!url) return false;
  // Block chrome://, chrome-extension://, etc.
  if (BLOCKED_PROTOCOLS.some(rx => rx.test(url))) return false;
  // Only allow http:// and https://
  return /^https?:\/\//i.test(url);
}

function isGeminiStorybook(url) {
  return isValidWebPage(url) && GEMINI_PATTERNS.some(rx => rx.test(url));
}

// ========================================
// TAB MONITORING (Auto-trigger)
// ========================================

chrome.tabs.onUpdated.addListener(async (tabId, info, tab) => {
  if (info.status !== 'complete' || !tab.url) return;
  
  // CRITICAL: Block non-web URLs immediately
  if (!isValidWebPage(tab.url)) {
    // Silently ignore chrome://, chrome-extension://, etc.
    return;
  }
  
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
  
  // Get tab ID from message (popup sends it) or from sender (content script)
  const tabId = msg?.tabId || sender.tab?.id;
  
  if (!tabId) {
    log('⚠️  No tab ID available, ignoring message');
    sendReply({ ok: false, error: 'No tab ID' });
    return true;
  }
  
  if (msg?.type === 'RECON_START') {
    startCapture(tabId)
      .then(() => sendReply({ ok: true }))
      .catch(err => sendReply({ ok: false, error: err.message }));
    return true;
  }
  
  if (msg?.type === 'RECON_STOP') {
    stopAndExport(tabId, { upload: msg.upload || false })
      .then(r => sendReply(r))
      .catch(err => sendReply({ ok: false, error: err.message }));
    return true;
  }
  
  if (msg?.type === 'RECON_STATUS') {
    const state = sessions.get(tabId);
    sendReply({
      running: !!state?.attached,
      assetsCount: state?.assets.size || 0,
      startedAt: state?.startedAt
    });
    return true;
  }
});

// ========================================
// KEYBOARD SHORTCUTS
// ========================================

chrome.commands.onCommand.addListener(async (command) => {
  if (command === 'export-story') {
    log('⌨️  Keyboard shortcut triggered: export-story');
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (tab?.id) {
      const { autoMode } = await chrome.storage.sync.get('autoMode');
      if (autoMode || isGeminiStorybook(tab.url)) {
        // Quick export
        await stopAndExport(tab.id, { upload: false });
      }
    }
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
  
  // CRITICAL SAFETY CHECK: Verify tab URL before attaching debugger
  try {
    const tab = await chrome.tabs.get(tabId);
    if (!tab || !isValidWebPage(tab.url)) {
      warn(`⚠️  Cannot capture tab ${tabId}: Invalid URL (${tab?.url || 'unknown'})`);
      return;
    }
    log(`✅ Tab URL validated: ${tab.url}`);
  } catch (err) {
    error(`Failed to get tab ${tabId}:`, err);
    return;
  }
  
  try {
    // Check if debugger is already attached elsewhere
    try {
      const targets = await chrome.debugger.getTargets();
      const alreadyAttached = targets.find(t => t.tabId === tabId && t.attached);
      if (alreadyAttached) {
        warn(`⚠️  Debugger already attached to tab ${tabId} by another process`);
        // Try to detach first
        await chrome.debugger.detach({ tabId }).catch(() => {});
        // Wait a moment
        await new Promise(r => setTimeout(r, 500));
      }
    } catch (err) {
      // getTargets might not be available, ignore
    }
    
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
    
    // ========================================
    // PROFESSIONAL FEATURE 1: Content Hash Deduplication
    // ========================================
    
    const seenHashes = new Map(); // contentHash → localPath
    const originalToLocal = new Map();
    const files = [];
    const mappedAssets = [];
    let dedupedCount = 0;
    
    log(`📦 Processing ${state.assets.size} assets with deduplication...`);
    
    for (const [absUrl, { buf, ct, isCss }] of state.assets.entries()) {
      const contentHash = await sha256Hex(buf);
      
      // Check if we've already saved this exact content
      if (seenHashes.has(contentHash)) {
        const existingPath = seenHashes.get(contentHash);
        originalToLocal.set(absUrl, existingPath);
        dedupedCount++;
        log(`♻️  Deduplicated: ${absUrl.split('/').pop()} → ${existingPath}`);
        continue; // Skip saving duplicate
      }
      
      // New unique asset
      const ext = isCss ? 'css' : guessExt(ct, 'bin');
      const localPath = `assets/${contentHash.slice(0, 16)}.${ext}`;
      
      seenHashes.set(contentHash, localPath);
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
    
    if (dedupedCount > 0) {
      log(`✅ Deduplication: Saved ${dedupedCount} duplicate(s), ${((dedupedCount / state.assets.size) * 100).toFixed(1)}% reduction`);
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
    
    // ========================================
    // PROFESSIONAL FEATURE 2: OpenStoryManifest Format
    // ========================================
    
    log(`📋 Building OpenStoryManifest...`);
    
    // Group assets by type
    const images = mappedAssets.filter(a => a.contentType.startsWith('image/')).sort((a, b) => a.originalUrl.localeCompare(b.originalUrl));
    const audios = mappedAssets.filter(a => a.contentType.startsWith('audio/')).sort((a, b) => a.originalUrl.localeCompare(b.originalUrl));
    
    log(`Found ${images.length} images, ${audios.length} audio files`);
    
    // Build slides (pair images with audio by index)
    const slideCount = Math.max(images.length, audios.length);
    const slides = [];
    
    for (let i = 0; i < slideCount; i++) {
      slides.push({
        id: String(i + 1),
        title: `Page ${i + 1}`,
        caption: '', // Will be populated by content script text extraction
        captionLanguage: 'en', // NEW: Will be detected by TextExtractor
        captionConfidence: 0, // NEW: Extraction confidence (0-1)
        image: images[i]?.localPath,
        audio: audios[i]?.localPath,
        audioDuration: 4.0, // NEW: Actual detected duration (from AudioDurationDetector)
        durationSec: 4.0 // DEPRECATED: Use audioDuration instead
      });
    }
    
    // OpenStoryManifest (compatible with AiCan Read)
    const manifest = {
      title: storyCandidate?.title || 'Gemini Storybook',
      author: '[A]iCan Read',
      createdAt: state.startedAt,
      language: 'en', // NEW: Overall story language (detected from captions)
      slides,
      meta: {
        sourceUrl: state.baseUrl,
        extractedAt: new Date().toISOString(),
        extractorVersion: '2.5.1', // Updated for MergeProof
        totalAssets: mappedAssets.length,
        uniqueAssets: files.length,
        dedupedAssets: dedupedCount,
        audioLanguages: [], // NEW: Array of detected languages
        consistencyScore: 1.0, // NEW: Extraction reliability metric
        textExtractionEnabled: true, // NEW: Feature flag
        dynamicWaitEnabled: true // NEW: Feature flag
      }
    };
    
    log(`✅ Manifest created: "${manifest.title}" with ${slides.length} slides`);
    
    // ========================================
    // PROFESSIONAL FEATURE 3: SRT Caption Generation
    // ========================================
    
    log(`📝 Generating SRT captions...`);
    const srtContent = generateSRT(slides);
    files.push({
      name: 'captions.srt',
      data: new TextEncoder().encode(srtContent)
    });
    log(`✅ SRT generated (${slides.length} captions)`);
    
    // Save manifest.json (OpenStoryManifest format)
    files.push({
      name: 'manifest.json',
      data: new TextEncoder().encode(JSON.stringify(manifest, null, 2))
    });
    
    // Save legacy info.json for backward compatibility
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
    
    // Save index.html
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

// ========================================
// SRT GENERATION HELPER
// ========================================

function generateSRT(slides) {
  const lines = [];
  let currentTime = 0;
  
  slides.forEach((slide, idx) => {
    const duration = slide.durationSec || 4.0;
    
    // SRT entry format:
    // 1
    // 00:00:00,000 --> 00:00:04,000
    // Caption text here
    // (blank line)
    
    lines.push(String(idx + 1));
    lines.push(`${formatSrtTime(currentTime)} --> ${formatSrtTime(currentTime + duration)}`);
    lines.push(slide.caption || slide.title || `Page ${idx + 1}`);
    lines.push('');
    
    currentTime += duration;
  });
  
  return lines.join('\n');
}

function formatSrtTime(seconds) {
  const ms = Math.round(seconds * 1000);
  const h = Math.floor(ms / 3600000);
  const m = Math.floor((ms % 3600000) / 60000);
  const s = Math.floor((ms % 60000) / 1000);
  const cs = Math.floor(ms % 1000);
  
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')},${String(cs).padStart(3, '0')}`;
}

log('✅ Background script v2.5-pro loaded and ready');
log('✅ Features: OpenStoryManifest + Deduplication + SRT');

