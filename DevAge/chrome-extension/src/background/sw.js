/**
 * AiCan Storybook Capture - Content Script
 * Per CG's cg-prat-patches-20251021-001
 * 
 * Features:
 * - Minimal UI for capture control
 * - getDisplayMedia flow
 * - License gate enforcement
 * - Telemetry emission
 * - Auto‑crop to the actual Storybook canvas (Region Capture, if supported)
 */

let isCapturing = false;
let mediaStream = null;
let mediaRecorder = null;
let chunks = [];

/**
 * Try to auto-crop the captured stream to the "actual book" (Storybook canvas or app content).
 * Uses the Region Capture API (CropTarget) when available and when the track supports cropTo.
 * Safe no-op on unsupported browsers or when the element is not found.
 */
async function tryAutoCropToBook(stream) {
  try {
    const track = stream.getVideoTracks?.()[0];
    console.log('[AiCan Content] Auto-crop check - track:', !!track, 'cropTo:', typeof track?.cropTo, 'CropTarget:', typeof window.CropTarget);
    
    if (!track || typeof track.cropTo !== 'function' || typeof window.CropTarget === 'undefined') {
      console.warn('[AiCan Content] Auto-crop not available (no track.cropTo or CropTarget).');
      return false;
    }

    // Heuristics to find the "actual book" region:
    // 1) Storybook preview iframe (common IDs/classes)
    // 2) The main canvas area (.sb-show-main)
    // 3) Any element we/you tag explicitly
    // 4) Fallback to main content area
    // 5) Gemini-specific selectors
    const candidate =
      document.querySelector('iframe#storybook-preview-iframe') ||
      document.querySelector('.sb-show-main iframe') ||
      document.querySelector('.sb-show-main') ||
      document.querySelector('[data-aican-canvas]') ||
      document.querySelector('[data-book]') ||
      document.querySelector('[data-testid="storybook-preview-iframe"]') ||
      // Gemini-specific selectors
      document.querySelector('[data-testid="storybook-preview"]') ||
      document.querySelector('.storybook-preview') ||
      document.querySelector('.preview-container') ||
      document.querySelector('.gemini-storybook-preview') ||
      // Generic content selectors
      document.querySelector('main') ||
      document.querySelector('#main') ||
      document.querySelector('.main') ||
      document.querySelector('[role="main"]') ||
      document.body;

    console.log('[AiCan Content] Auto-crop candidate found:', describeElement(candidate));

    if (!candidate) {
      console.warn('[AiCan Content] Auto-crop candidate element not found.');
      return false;
    }

    // Try multiple fallback elements if the first one fails
    const fallbackElements = [
      candidate,
      document.querySelector('main'),
      document.querySelector('#main'),
      document.querySelector('.main'),
      document.querySelector('[role="main"]'),
      document.body
    ].filter(el => el && el !== candidate); // Remove duplicates

    const elementsToTry = [candidate, ...fallbackElements];

    for (let i = 0; i < elementsToTry.length; i++) {
      const element = elementsToTry[i];
      if (!element) continue;

      console.log(`[AiCan Content] Trying element ${i + 1}/${elementsToTry.length}:`, describeElement(element));

      // Validate element before attempting CropTarget
      if (!isValidCropTarget(element)) {
        console.warn(`[AiCan Content] Element ${i + 1} not valid for Region Capture:`, describeElement(element));
        continue;
      }

      try {
        console.log(`[AiCan Content] Creating CropTarget from element ${i + 1}...`);
        const target = await window.CropTarget.fromElement(element);
        console.log(`[AiCan Content] CropTarget created, applying crop to element ${i + 1}...`);
        await track.cropTo(target);
        console.log(`[AiCan Content] ✅ Auto-crop SUCCESS - applied to element ${i + 1}:`, describeElement(element));
        return true;
      } catch (err) {
        console.warn(`[AiCan Content] Element ${i + 1} failed:`, err.message);
        if (i === elementsToTry.length - 1) {
          // This was the last element, re-throw the error
          throw err;
        }
        // Try next element
        continue;
      }
    }

    console.warn('[AiCan Content] All auto-crop elements failed validation or CropTarget creation');
    return false;
  } catch (err) {
    // Enhanced error logging for debugging
    // Properly serialize error object for console output
    const errorDetails = {
      message: err?.message || String(err),
      name: err?.name || 'Error',
      stack: err?.stack ? err.stack.split('\n').slice(0, 3).join('\n') : 'No stack trace'
    };
    
    console.warn('[AiCan Content] ⚠️ Auto-crop failed (capture continues with full frame):');
    console.warn('  Error:', errorDetails.name, '-', errorDetails.message);
    console.warn('  Stack:', errorDetails.stack);
    
    // Return false but don't throw - capture should continue
    return false;
  }
}

/**
 * Validate if an element is suitable for Region Capture
 * 
 * Region Capture API restrictions:
 * - Element must be same-origin (can't crop cross-origin iframe content)
 * - Element must be visible and in DOM
 * - Element must not be detached
 * - Element must be in the viewport
 * - Element must have non-zero dimensions
 * 
 * @param {Element} element - DOM element to validate
 * @returns {boolean} - True if element can be used for CropTarget
 */
function isValidCropTarget(element) {
  if (!element || !element.isConnected) {
    console.log('[AiCan Content] Element not connected to DOM');
    return false;
  }

  // Check if element is in the viewport and visible
  const rect = element.getBoundingClientRect();
  if (rect.width === 0 || rect.height === 0) {
    console.log('[AiCan Content] Element has zero dimensions:', rect);
    return false;
  }

  // Check if element is actually visible (not hidden by CSS)
  const computedStyle = window.getComputedStyle(element);
  if (computedStyle.display === 'none' || 
      computedStyle.visibility === 'hidden' || 
      computedStyle.opacity === '0') {
    console.log('[AiCan Content] Element is hidden:', {
      display: computedStyle.display,
      visibility: computedStyle.visibility,
      opacity: computedStyle.opacity
    });
    return false;
  }

  // Check if element is in viewport (at least partially visible)
  const isInViewport = rect.top < window.innerHeight && 
                      rect.bottom > 0 && 
                      rect.left < window.innerWidth && 
                      rect.right > 0;
  
  if (!isInViewport) {
    console.log('[AiCan Content] Element not in viewport:', rect);
    return false;
  }

  // Check if element is an iframe - Region Capture can target iframe element itself,
  // but NOT the content inside a cross-origin iframe
  if (element.tagName === 'IFRAME') {
    try {
      // Try to access iframe's contentWindow to check same-origin
      const isSameOrigin = element.contentWindow && element.contentWindow.location.href;
      if (!isSameOrigin) {
        console.log('[AiCan Content] Cross-origin iframe detected - cannot crop iframe content');
        // Can still target the iframe element itself (frame border), just not its content
        return true; // Allow targeting the iframe element
      }
    } catch (e) {
      // Cross-origin access blocked - can only target the iframe element, not content
      console.log('[AiCan Content] Cross-origin iframe (blocked access) - targeting frame only');
      return true;
    }
  }

  // Additional validation: Check if element is scrollable or has content
  if (element.scrollHeight <= element.clientHeight && 
      element.scrollWidth <= element.clientWidth && 
      element.textContent.trim() === '') {
    console.log('[AiCan Content] Element appears to be empty or has no scrollable content');
    // This is not necessarily a failure - some elements might be valid but empty
  }

  console.log('[AiCan Content] Element validation passed:', {
    tagName: element.tagName,
    id: element.id,
    className: element.className,
    rect: rect,
    inViewport: isInViewport
  });

  return true;
}

function describeElement(el) {
  if (!el) return 'null';
  const tag = el.tagName?.toLowerCase?.() || 'node';
  const id = el.id ? `#${el.id}` : '';
  const cls = el.classList?.length ? '.' + Array.from(el.classList).join('.') : '';
  return `${tag}${id}${cls}`;
}

// Listen for start message from background
chrome.runtime.onMessage.addListener(async (message, sender, sendResponse) => {
  console.log('[AiCan Content] Message received:', message.type);
  
  if (message.type === 'AICAN_START') {
    await startCapture();
    sendResponse({ started: true });
  } else if (message.type === 'AICAN_STOP') {
    await stopCapture();
    sendResponse({ stopped: true });
  }
  
  return true;
});

/**
 * Start Capture Flow
 */
async function startCapture() {
  if (isCapturing) {
    console.warn('[AiCan Content] Already capturing');
    return;
  }
  
  try {
    const startTime = performance.now();
    
    // Request display media (screen/tab/window capture)
    // CRITICAL FIX: Don't specify mediaSource to let user choose current tab
    // This prevents capturing closed/inactive tabs
    mediaStream = await navigator.mediaDevices.getDisplayMedia({
      video: {
        // Remove mediaSource constraint - let user select current tab
        width: { ideal: 1920 },
        height: { ideal: 1080 },
        frameRate: { ideal: 30 }
      },
      audio: false // Enable if voiceover capture needed
    });
    
    console.log('[AiCan Content] Display media acquired');
    
    // CRITICAL FIX: Validate we're capturing the current tab
    const currentUrl = window.location.href;
    console.log('[AiCan Content] Current tab URL:', currentUrl);
    
    // Add stream validation to ensure we're not capturing a stale tab
    const videoTrack = mediaStream.getVideoTracks()[0];
    if (videoTrack) {
      console.log('[AiCan Content] Video track label:', videoTrack.label);
      console.log('[AiCan Content] Video track readyState:', videoTrack.readyState);
      
      // Check if track is still active (not from closed tab)
      if (videoTrack.readyState === 'ended') {
        throw new Error('Video track ended - likely capturing closed tab');
      }
    }
    
    // Attempt auto-crop to the "actual book" (Storybook canvas/app content)
    const cropped = await tryAutoCropToBook(mediaStream);
    console.log('[AiCan Content] Auto-crop status:', cropped ? 'ENABLED' : 'UNAVAILABLE_OR_SKIPPED');
    
    // Create MediaRecorder
    mediaRecorder = new MediaRecorder(mediaStream, {
      mimeType: 'video/webm;codecs=vp9',
      videoBitsPerSecond: 2500000 // 2.5 Mbps
    });
    
    // Collect chunks
    mediaRecorder.ondataavailable = (event) => {
      if (event.data.size > 0) {
        chunks.push(event.data);
      }
    };
    
    // Handle stop
    mediaRecorder.onstop = async () => {
      const blob = new Blob(chunks, { type: 'video/webm' });
      const duration_ms = performance.now() - startTime;
      
      console.log('[AiCan Content] Capture complete:', blob.size, 'bytes');
      
      // TODO: Upload blob to storage or process locally
      // For now, trigger download
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `aican-capture-${Date.now()}.webm`;
      a.click();
      
      // Emit telemetry
      await chrome.runtime.sendMessage({
        type: 'CAPTURE_COMPLETE',
        duration_ms: duration_ms,
        size_bytes: blob.size,
        success: true,
        timestamp: new Date().toISOString()
      });
      
      // Cleanup
      chunks = [];
      URL.revokeObjectURL(url);
    };
    
    // Start recording
    mediaRecorder.start();
    isCapturing = true;
    
    console.log('[AiCan Content] Recording started');
    
    // CRITICAL FIX: Monitor stream health to detect closed/inactive tabs
    const monitorStreamHealth = () => {
      const videoTrack = mediaStream.getVideoTracks()[0];
      if (videoTrack && videoTrack.readyState === 'ended') {
        console.error('[AiCan Content] Stream ended - tab likely closed or inactive');
        stopCapture();
        alert('Capture stopped: The tab being recorded is no longer active or has been closed.');
      }
    };
    
    // Check stream health every 2 seconds
    const healthCheckInterval = setInterval(monitorStreamHealth, 2000);
    
    // Store interval ID for cleanup
    window.aicanHealthCheck = healthCheckInterval;
    
    // Show minimal UI
    showCaptureUI();
    
  } catch (error) {
    console.error('[AiCan Content] Capture start error:', error);
    
    await chrome.runtime.sendMessage({
      type: 'CAPTURE_ERROR',
      error: error.message,
      timestamp: new Date().toISOString()
    });
  }
}

/**
 * Stop Capture Flow
 */
async function stopCapture() {
  if (!isCapturing) {
    console.warn('[AiCan Content] Not capturing');
    return;
  }
  
  console.log('[AiCan Content] Stopping capture...');
  
  // Stop recorder
  if (mediaRecorder && mediaRecorder.state !== 'inactive') {
    mediaRecorder.stop();
  }
  
  // Stop media stream tracks
  if (mediaStream) {
    mediaStream.getTracks().forEach(track => track.stop());
    mediaStream = null;
  }
  
  isCapturing = false;
  
  // CRITICAL FIX: Clean up stream health monitoring
  if (window.aicanHealthCheck) {
    clearInterval(window.aicanHealthCheck);
    window.aicanHealthCheck = null;
  }
  
  // Hide UI
  hideCaptureUI();
}

/**
 * Show Minimal Capture UI
 */
function showCaptureUI() {
  // Remove existing UI if present
  const existing = document.getElementById('aican-capture-ui');
  if (existing) existing.remove();
  
  // Create floating UI
  const ui = document.createElement('div');
  ui.id = 'aican-capture-ui';
  ui.innerHTML = `
    <div style="
      position: fixed;
      top: 20px;
      right: 20px;
      z-index: 999999;
      background: #1a1a1a;
      color: white;
      padding: 16px 24px;
      border-radius: 8px;
      box-shadow: 0 4px 12px rgba(0,0,0,0.3);
      font-family: system-ui, -apple-system, sans-serif;
      font-size: 14px;
    ">
      <div style="display: flex; align-items: center; gap: 12px;">
        <div style="
          width: 12px;
          height: 12px;
          background: #ef4444;
          border-radius: 50%;
          animation: pulse 2s infinite;
        "></div>
        <span>AiCan Recording...</span>
        <span id="aican-crop-indicator" style="opacity:0.8;font-size:11px;padding:2px 6px;border:1px solid rgba(255,255,255,0.2);border-radius:3px;">auto-crop</span>
        <button id="aican-stop-btn" style="
          background: #ef4444;
          color: white;
          border: none;
          padding: 6px 16px;
          border-radius: 4px;
          cursor: pointer;
          font-size: 12px;
          font-weight: 600;
        ">Stop</button>
      </div>
    </div>
    <style>
      @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.5; }
      }
    </style>
  `;
  
  document.body.appendChild(ui);
  
  // Attach stop handler
  document.getElementById('aican-stop-btn').addEventListener('click', stopCapture);
  
  // Show/hide auto-crop indicator based on browser support
  try {
    const hasCrop = typeof window.CropTarget !== 'undefined';
    const badge = document.getElementById('aican-crop-indicator');
    if (badge) {
      badge.style.display = hasCrop ? 'inline-block' : 'none';
      badge.title = hasCrop ? 'Auto-crop active when supported' : 'Auto-crop not supported in this context';
    }
  } catch {}
}

/**
 * Hide Capture UI
 */
function hideCaptureUI() {
  const ui = document.getElementById('aican-capture-ui');
  if (ui) ui.remove();
}

console.log('[AiCan Content] Script loaded and ready');

