// content.js — lightweight page automation
// Tries to click a Listen/Play button and paginate through story pages.
// Triggered from popup START (we keep this file simple & resilient).

function q(sel) { return document.querySelector(sel); }
function clickFirst(selectors) {
  for (const s of selectors) {
    const el = q(s);
    if (el) { el.click(); return true; }
  }
  return false;
}

async function autoDrive(pagesMax = 24, perPageWaitMs = 6000) {
  // Start audio once (autoplay policies require a gesture; the user click START triggers this script)
  clickFirst([
    'button:has-text("Listen")',
    'button[aria-label*="Listen"]',
    'button[aria-label*="Play"]',
    'button:has-text("Play")'
  ]);

  // Walk pages
  for (let i = 0; i < pagesMax; i++) {
    await new Promise(r => setTimeout(r, perPageWaitMs));
    const advanced = clickFirst([
      'button[aria-label="Next page"]',
      'button[aria-label*="Next"]',
      'button:has-text("Next")'
    ]);
    if (!advanced) break; // stop if no next
  }
}

// Listen for popup commands
chrome.runtime.onMessage.addListener((msg, _sender, sendReply) => {
  if (msg?.type === 'CONTENT_DRIVE') {
    autoDrive(msg.pagesMax || 24, msg.perPageWaitMs || 6000).then(()=> sendReply({ ok:true }));
    return true;
  }
});

