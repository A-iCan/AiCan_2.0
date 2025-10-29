// content.js - v2.1-exp (Text Extraction Experiment)
// Based on v2.0 + DOM text scraping
// Hypothesis: Can extract story text with <2s overhead per page
// Expected timing: 2.2 min per 13-page story (vs 1.75min in v2.0)

const AICAN_PREFIX = '[Gemini Extractor v2.1-exp]';

// Configuration (can be overridden by message)
const DEFAULT_CONFIG = {
  pagesMax: 48,
  perPageWaitMs: 5500,  // Optimized from analysis
  initialWaitMs: 3000,   // Wait for React to render
  appRootTimeout: 30000  // Max wait for #app-root
};

// ========================================
// OPTIMIZED SELECTOR CHAINS (from page source analysis)
// ========================================

const SELECTORS = {
  // App container (React SPA root)
  appRoot: '#app-root',
  
  // Listen/Play button (multiple fallbacks)
  listen: [
    'button[aria-label*="Listen" i]',
    'button[aria-label*="Play" i]',
    'button[aria-label*="Read" i]',
    'div[role="button"][aria-label*="Listen" i]',
    'div[role="button"][aria-label*="Play" i]',
    // Text-based fallbacks
    'button:has-text("Listen")',
    'button:has-text("Play")',
    'div[role="button"]:has-text("Listen")',
    // Generic button search (last resort)
    'button[class*="play"]',
    'button[class*="listen"]'
  ],
  
  // Next page button (multiple fallbacks)
  next: [
    'button[aria-label*="Next" i]',
    'button[aria-label="Next page"]',
    'div[role="button"][aria-label*="Next" i]',
    'button[aria-label*="Forward" i]',
    // Text-based fallbacks
    'button:has-text("Next")',
    'div[role="button"]:has-text("Next")',
    // Icon-based fallbacks
    'button[aria-label*="▶"]',
    'button[class*="next"]',
    'button svg[class*="arrow-right"]'
  ],
  
  // Previous page button (for validation)
  previous: [
    'button[aria-label*="Previous" i]',
    'button[aria-label="Previous page"]',
    'div[role="button"][aria-label*="Previous" i]',
    'button:has-text("Previous")',
    'button[class*="previous"]'
  ],
  
  // Page indicator (for progress tracking)
  pageIndicator: [
    '*[aria-label*="Page" i]',
    'div:has-text("Page")',
    'span:has-text("Page")',
    // Pattern: "Page 1 / 13" or "Page 1 of 13"
    '*:contains("Page")'
  ]
};

// ========================================
// HELPER FUNCTIONS
// ========================================

function log(...args) {
  console.log(AICAN_PREFIX, ...args);
}

function warn(...args) {
  console.warn(AICAN_PREFIX, ...args);
}

function error(...args) {
  console.error(AICAN_PREFIX, ...args);
}

// Wait for selector with timeout
async function waitForSelector(selector, timeout = 10000) {
  const start = Date.now();
  while (Date.now() - start < timeout) {
    if (document.querySelector(selector)) {
      return true;
    }
    await new Promise(r => setTimeout(r, 100));
  }
  return false;
}

// Enhanced click function with multiple selector support
async function clickFirst(selectors, description = 'element') {
  log(`Attempting to click ${description}...`);
  
  for (let i = 0; i < selectors.length; i++) {
    const selector = selectors[i];
    
    try {
      // Try standard CSS selector
      const el = document.querySelector(selector);
      if (el) {
        log(`✅ Found via selector [${i + 1}/${selectors.length}]: ${selector}`);
        
        // Scroll into view
        el.scrollIntoView({ behavior: 'smooth', block: 'center' });
        await new Promise(r => setTimeout(r, 200));
        
        // Click
        el.click();
        log(`✅ Clicked ${description} successfully`);
        return true;
      }
      
      // Try :has-text() pseudo-selector (manual implementation)
      if (selector.includes(':has-text("')) {
        const match = selector.match(/(.+):has-text\("([^"]+)"\)/);
        if (match) {
          const [_, baseSelector, text] = match;
          const elements = document.querySelectorAll(baseSelector);
          for (const elem of elements) {
            if (elem.textContent.includes(text)) {
              log(`✅ Found via text match [${i + 1}/${selectors.length}]: "${text}"`);
              elem.scrollIntoView({ behavior: 'smooth', block: 'center' });
              await new Promise(r => setTimeout(r, 200));
              elem.click();
              log(`✅ Clicked ${description} successfully`);
              return true;
            }
          }
        }
      }
      
      // Try :contains() pseudo-selector (manual implementation)
      if (selector.includes(':contains("')) {
        const match = selector.match(/(.+):contains\("([^"]+)"\)/);
        if (match) {
          const [_, baseSelector, text] = match;
          const elements = document.querySelectorAll(baseSelector);
          for (const elem of elements) {
            if (elem.textContent.includes(text)) {
              log(`✅ Found via contains [${i + 1}/${selectors.length}]: "${text}"`);
              elem.scrollIntoView({ behavior: 'smooth', block: 'center' });
              await new Promise(r => setTimeout(r, 200));
              elem.click();
              log(`✅ Clicked ${description} successfully`);
              return true;
            }
          }
        }
      }
      
    } catch (err) {
      warn(`Selector failed [${i + 1}/${selectors.length}]: ${selector}`, err.message);
    }
  }
  
  error(`❌ Could not find ${description} with any selector`);
  return false;
}

// Get current page number (for progress tracking)
function getCurrentPageNumber() {
  for (const selector of SELECTORS.pageIndicator) {
    const el = document.querySelector(selector);
    if (el) {
      const text = el.textContent || el.innerText;
      const match = text.match(/Page\s+(\d+)\s+[\/of]\s+(\d+)/i);
      if (match) {
        return {
          current: parseInt(match[1]),
          total: parseInt(match[2])
        };
      }
    }
  }
  return null;
}

// EXPERIMENTAL: Extract story text from current page
function extractPageText() {
  log('🧪 [EXP] Extracting page text...');
  
  const startTime = performance.now();
  
  // Strategy 1: Look for main text container
  const textSelectors = [
    // Story-specific containers
    '[data-story-text]',
    '[data-page-text]',
    '.story-text',
    '.page-text',
    '.storybook-text',
    // Generic content containers
    '[role="main"] p',
    '[role="region"] p',
    'main p',
    '#app-root p',
    // Fallback: all paragraphs
    'p'
  ];
  
  const textElements = [];
  
  for (const selector of textSelectors) {
    const elements = document.querySelectorAll(selector);
    if (elements.length > 0) {
      log(`🧪 [EXP] Found ${elements.length} text elements via: ${selector}`);
      
      // Extract text from each element
      for (const el of elements) {
        const text = (el.textContent || el.innerText || '').trim();
        
        // Filter out empty, short, or UI text
        if (text.length > 20 && !isUIText(text)) {
          textElements.push(text);
        }
      }
      
      // If we found substantial text, stop searching
      if (textElements.length > 0) break;
    }
  }
  
  // Combine text (usually just one paragraph per page)
  const fullText = textElements.join('\n\n');
  
  const duration = performance.now() - startTime;
  log(`🧪 [EXP] Text extraction complete: ${fullText.length} chars in ${duration.toFixed(0)}ms`);
  
  return {
    text: fullText,
    length: fullText.length,
    duration
  };
}

// Helper: Detect UI text (to filter out)
function isUIText(text) {
  const uiPatterns = [
    /^(page|next|previous|listen|play|stop|settings)/i,
    /^google/i,
    /^sign (in|out)/i,
    /^account/i,
    /^privacy|terms|cookie/i
  ];
  
  return uiPatterns.some(rx => rx.test(text));
}

// ========================================
// MAIN AUTO-DRIVE FUNCTION
// ========================================

async function autoDrive(config = DEFAULT_CONFIG) {
  log('🚀 Starting auto-drive with optimized timing...');
  log('Config:', config);
  
  try {
    // STEP 1: Wait for React app to initialize
    log('⏳ Step 1: Waiting for React app (#app-root)...');
    const appReady = await waitForSelector(SELECTORS.appRoot, config.appRootTimeout);
    
    if (!appReady) {
      error('❌ React app did not initialize in time');
      return { success: false, error: 'App timeout' };
    }
    
    log('✅ React app initialized');
    
    // STEP 2: Wait for storybook content to render
    log(`⏳ Step 2: Waiting ${config.initialWaitMs}ms for content to render...`);
    await new Promise(r => setTimeout(r, config.initialWaitMs));
    log('✅ Content should be rendered');
    
    // STEP 3: Click Listen/Play button
    log('⏳ Step 3: Attempting to click Listen/Play button...');
    const listenClicked = await clickFirst(SELECTORS.listen, 'Listen/Play button');
    
    if (!listenClicked) {
      warn('⚠️  Could not find Listen button (may already be playing)');
    } else {
      log('✅ Listen button clicked, waiting for audio to start...');
      await new Promise(r => setTimeout(r, 2000)); // Wait for audio init
    }
    
    // STEP 4: Paginate through story
    log('⏳ Step 4: Starting pagination...');
    let pagesVisited = 1; // Already on page 1
    
    for (let i = 0; i < config.pagesMax; i++) {
      // Get current page (if available)
      const pageInfo = getCurrentPageNumber();
      if (pageInfo) {
        log(`📄 Current page: ${pageInfo.current} / ${pageInfo.total}`);
        pagesVisited = pageInfo.current;
        
        // Stop if we're on the last page
        if (pageInfo.current >= pageInfo.total) {
          log(`✅ Reached last page (${pageInfo.total})`);
          break;
        }
      } else {
        log(`📄 Page ${i + 1} (indicator not found)`);
      }
      
      // Wait for content to load
      log(`⏳ Waiting ${config.perPageWaitMs}ms for content to load...`);
      await new Promise(r => setTimeout(r, config.perPageWaitMs));
      
      // Try to click Next
      log(`⏳ Attempting to click Next button...`);
      const advanced = await clickFirst(SELECTORS.next, 'Next button');
      
      if (!advanced) {
        log(`✅ No Next button found, assuming last page reached`);
        break;
      }
      
      pagesVisited++;
      log(`✅ Advanced to page ${pagesVisited + 1}`);
    }
    
    // STEP 5: Final wait for last page assets
    log('⏳ Step 5: Final wait for last page assets...');
    await new Promise(r => setTimeout(r, config.perPageWaitMs));
    
    log('✅ Auto-drive complete!');
    log(`📊 Stats: ${pagesVisited} pages visited`);
    
    return {
      success: true,
      pagesVisited,
      duration: Date.now() - performance.now()
    };
    
  } catch (err) {
    error('❌ Auto-drive failed:', err);
    return {
      success: false,
      error: err.message
    };
  }
}

// ========================================
// MESSAGE LISTENER
// ========================================

chrome.runtime.onMessage.addListener((msg, _sender, sendReply) => {
  if (msg?.type === 'CONTENT_DRIVE') {
    log('📨 Received CONTENT_DRIVE message');
    
    const config = {
      pagesMax: msg.pagesMax || DEFAULT_CONFIG.pagesMax,
      perPageWaitMs: msg.perPageWaitMs || DEFAULT_CONFIG.perPageWaitMs,
      initialWaitMs: msg.initialWaitMs || DEFAULT_CONFIG.initialWaitMs,
      appRootTimeout: msg.appRootTimeout || DEFAULT_CONFIG.appRootTimeout
    };
    
    autoDrive(config).then(result => {
      log('📨 Sending result back to background');
      sendReply(result);
    });
    
    return true; // Keep channel open for async response
  }
});

// ========================================
// AUTO-START (if enabled)
// ========================================

// Check if auto-start is enabled for this URL
(async function checkAutoStart() {
  try {
    const { autoMode, autoModeUrl } = await chrome.storage.sync.get(['autoMode', 'autoModeUrl']);
    
    if (autoMode && autoModeUrl) {
      const patterns = [
        /https?:\/\/gemini\.google\.com\/share\/[a-z0-9]+/i,
        /https?:\/\/.*\.google\.com\/.*storybook/i
      ];
      
      const shouldAutoStart = patterns.some(rx => rx.test(window.location.href));
      
      if (shouldAutoStart) {
        log('🎯 Auto-mode enabled for this URL, starting capture...');
        // Wait a bit for user to see the page
        await new Promise(r => setTimeout(r, 2000));
        const result = await autoDrive();
        log('Auto-drive result:', result);
      }
    }
  } catch (err) {
    error('Auto-start check failed:', err);
  }
})();

log('✅ Content script v2.0 loaded and ready');

