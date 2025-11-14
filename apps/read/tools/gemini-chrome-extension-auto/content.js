// content.js
console.log('[AiCan] Content script loaded on:', window.location.href);

(function () {
  console.log('[AiCan] Content script executing...');
  console.log('[AiCan] chrome object:', typeof chrome);
  console.log('[AiCan] chrome.runtime:', typeof chrome?.runtime);
  
  // Check if chrome.runtime is available
  if (typeof chrome === 'undefined' || !chrome.runtime) {
    console.error('[AiCan] Extension context not available - extension may not be loaded properly');
    console.error('[AiCan] This usually means extension not loaded or context invalidated');
    return;
  }
  
  console.log('[AiCan] Extension context OK, initializing...');
  
  const title = document.title || 'Gemini Story';

  // Message queue for resilient communication (H003)
  const messageQueue = [];
  let retryInterval = null;

  function sendWithRetry(msg) {
    if (!chrome.runtime?.id) {
      console.warn('[AiCan] Runtime unavailable, queueing message');
      messageQueue.push(msg);
      startRetryLoop();
      return;
    }
    
    try {
      chrome.runtime.sendMessage(msg, (response) => {
        if (chrome.runtime.lastError) {
          const err = chrome.runtime.lastError.message;
          if (err.includes('invalidated') || err.includes('Receiving end does not exist')) {
            console.warn('[AiCan] Context invalid, queueing for retry:', err);
            messageQueue.push(msg);
            startRetryLoop();
          }
        }
      });
    } catch (error) {
      console.error('[AiCan] Send failed, queueing:', error.message);
      messageQueue.push(msg);
      startRetryLoop();
    }
  }

  function startRetryLoop() {
    if (retryInterval) return; // Already running
    retryInterval = setInterval(() => {
      if (!chrome.runtime?.id) {
        console.log('[AiCan] Retry: Runtime still unavailable, waiting...');
        return;
      }
      
      console.log('[AiCan] Retry: Runtime available, processing queue (', messageQueue.length, 'messages)');
      while (messageQueue.length > 0) {
        const msg = messageQueue.shift();
        try {
          chrome.runtime.sendMessage(msg);
        } catch (e) {
          console.warn('[AiCan] Retry failed:', e.message);
          messageQueue.unshift(msg); // Put back
          break; // Stop processing, try again next interval
        }
      }
      
      if (messageQueue.length === 0) {
        clearInterval(retryInterval);
        retryInterval = null;
        console.log('[AiCan] Queue cleared, retry loop stopped');
      }
    }, 2000); // Retry every 2 seconds
  }

  // Send initial detection message using resilient send
  sendWithRetry({ type: 'storybook:detected', title });

  let lastKey = '';
  const obs = new MutationObserver(() => {
    const info = detect();
    if (!info) return;
    const key = `${info.index}|${hash(info.text)}`;
    if (key !== lastKey) {
      lastKey = key;
      sendWithRetry({
        type: 'storybook:slide',
        index: info.index,
        text: info.text
      });
    }
  });
  obs.observe(document.documentElement, { subtree: true, childList: true, characterData: true });

  function detect() {
    // Find "Page X of Y" or fallback to largest text block
    const hint = [...document.querySelectorAll('body *')].find(el => /Page\s+\d+\s+of\s+\d+/i.test(el.textContent || ''));
    let index = Date.now();
    if (hint) {
      const m = hint.textContent.match(/Page\s+(\d+)\s+of\s+(\d+)/i);
      if (m) index = parseInt(m[1], 10);
    }
    const text = biggestParagraph();
    if (!text) return null;
    return { index, text };
  }
  function biggestParagraph() {
    const blocks = [...document.querySelectorAll('p, div, span')]
      .map(el => (el.innerText || '').trim())
      .filter(t => t && t.split(/\s+/).length > 5);
    return blocks.sort((a, b) => b.length - a.length)[0] || '';
  }
  function hash(s){ let h=0; for (let i=0;i<s.length;i++) h=((h<<5)-h)+s.charCodeAt(i)|0; return h; }
})();

