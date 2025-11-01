function storyReady() {
  // Check for AiCan Read storybook container and story content
  const storyContainer = document.querySelector('.storybook-container, [class*="story"]');
  const title = document.querySelector('h1, [class*="title"]');
  const pageContent = document.querySelector('.book, .page, [class*="page"]');
  const images = [...document.querySelectorAll('img')];

  // Check if we have story structure with at least one page and an image
  return !!storyContainer && !!title && !!pageContent && images.length > 0;
}

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (msg.type === "AICAN_STORY_READY?") sendResponse({ ready: storyReady() });
});

(function injectHint() {
  if (!storyReady()) return;
  const b = document.createElement("div");
  b.textContent = "🎬 AiCan: Story Ready (auto publishing)";
  Object.assign(b.style, {
    position:"fixed", right:"12px", bottom:"12px", zIndex:"999999",
    background:"#111", color:"#fff", padding:"8px 12px", borderRadius:"8px",
    fontFamily:"system-ui", fontSize:"12px", opacity:"0.9"
  });
  b.onclick = () => chrome.runtime.sendMessage({ type:"AICAN_MANUAL_TRIGGER" });
  document.body.appendChild(b);
  setTimeout(()=> b.remove(), 8000);
})();

// Auto-capture module
class AutoCaptureMonitor {
  constructor() {
    this.apiEndpoint = '/api/content/capture';
  }

  start() {
    this.monitorGeminiCompletion();
    console.log('✅ Auto-capture active on Gemini');
  }

  monitorGeminiCompletion() {
    const observer = new MutationObserver(() => {
      const completionIndicators = document.querySelectorAll(
        '[data-state="complete"], .generation-complete'
      );
      if (completionIndicators.length > 0) {
        this.captureContent();
      }
    });

    observer.observe(document.body, {
      childList: true,
      subtree: true,
      attributes: true,
      attributeFilter: ['data-state', 'class'],
    });
  }

  async captureContent() {
    try {
      const title = this.extractTitle();
      const pages = this.extractPages();

      const content = {
        timestamp: new Date().toISOString(),
        title: title,
        pages: pages,
        url: window.location.href,
        source: 'aican-read-storybook',
      };

      // Send to backend/popup for processing
      chrome.runtime.sendMessage({
        action: 'capture_content',
        data: content,
      });

      console.log('✅ Story captured:', title, 'Pages:', pages.length);
    } catch (error) {
      console.error('❌ Capture failed:', error);
    }
  }

  extractTitle() {
    const h1 = document.querySelector('h1');
    const titleEl = document.querySelector('[class*="title"]');
    return h1?.textContent?.trim() || titleEl?.textContent?.trim() || 'AiCan Storybook';
  }

  extractPages() {
    // Extract all pages with their content (images, text, audio)
    const pages = [];
    const pageElements = document.querySelectorAll('.page, [class*="page"]');

    pageElements.forEach((pageEl, idx) => {
      const img = pageEl.querySelector('img');
      const text = pageEl.querySelector('.page-text, p, [class*="text"]');

      pages.push({
        index: idx,
        imageUrl: img?.src || '',
        text: text?.textContent?.trim() || '',
        hasAudio: !!pageEl.querySelector('audio, [data-audio]'),
      });
    });

    return pages;
  }
}

// Start monitoring
const monitor = new AutoCaptureMonitor();
monitor.start();
