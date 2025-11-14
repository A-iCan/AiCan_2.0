// Auto-poster for Gemini Storybook → /api/pipeline
// Protocol v0.2: POST with X-AiCan-Key header
// Correlation ID: CORR-20251030-gemini-01

(async () => {
  const BASE_URL = localStorage.getItem('AICAN_BASE_URL') || 'https://read.vercel.app';
  const AICAN_KEY = localStorage.getItem('AICAN_API_KEY') || 'dev-key-12345678';
  
  console.log('[AiCan Auto-Post] Initializing...');
  console.log('[AiCan] BASE_URL:', BASE_URL);
  
  // Collect slides from Gemini Storybook DOM
  const collectSlides = () => {
    // Look for story cards (adjust selectors based on actual Gemini UI)
    const cards = [...document.querySelectorAll('[data-storybook-card], .story-card, .slide')];
    
    if (cards.length === 0) {
      console.warn('[AiCan] No story cards found. Trying fallback selectors...');
      // Fallback: find images and audio elements
      const images = [...document.querySelectorAll('img[src^="data:"], img[src^="blob:"]')];
      const audios = [...document.querySelectorAll('audio[src^="data:"], audio[src^="blob:"]')];
      
      const maxSlides = Math.max(images.length, audios.length);
      return Array.from({length: maxSlides}, (_, i) => ({
        imageDataUri: images[i]?.src || null,
        audioDataUri: audios[i]?.src || null,
        text: images[i]?.alt || `Slide ${i+1}`
      }));
    }
    
    return cards.map((card, i) => {
      const img = card.querySelector('img')?.src;
      const audio = card.querySelector('audio')?.src;
      const text = card.querySelector('[data-narration], p, .text')?.innerText?.trim() || `Slide ${i+1}`;
      return { 
        imageDataUri: img || null, 
        audioDataUri: audio || null, 
        text 
      };
    });
  };
  
  const slides = collectSlides();
  const images = slides.filter(s => s.imageDataUri).length;
  const audios = slides.filter(s => s.audioDataUri).length;
  
  console.log('[AiCan] Collected slides:', slides.length);
  console.log('[AiCan] Images:', images, 'Audio:', audios);
  
  // Client-side parity check (informational only - server enforces)
  if (images !== audios) {
    console.warn('[AiCan] ⚠️  PARITY MISMATCH:', {images, audios});
    console.warn('[AiCan] Server will reject this payload');
    // Still send - let server enforce and provide better error
  }
  
  const payload = {
    title: document.title || 'Gemini Story',
    author: 'Gemini',
    slides
  };
  
  try {
    console.log('[AiCan] Posting to:', `${BASE_URL}/api/pipeline`);
    
    const res = await fetch(`${BASE_URL}/api/pipeline`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-AiCan-Key': AICAN_KEY
      },
      body: JSON.stringify(payload)
    });
    
    const json = await res.json();
    
    console.log('[AiCan] Pipeline response:', {
      status: res.status,
      body: json,
      parity: {images, audios}
    });
    
    if (res.status === 200 && json.ok) {
      console.log('✅ [AiCan] Pipeline accepted! JobId:', json.jobId);
      // Show success badge or notification
      chrome.runtime.sendMessage({
        type: 'PIPELINE_SUCCESS',
        jobId: json.jobId,
        slides: slides.length
      });
    } else if (res.status === 400 && json.error?.includes('Parity')) {
      console.error('❌ [AiCan] Parity violation rejected by server:', json);
      chrome.runtime.sendMessage({
        type: 'PARITY_ERROR',
        images,
        audios
      });
    } else if (res.status === 401) {
      console.error('❌ [AiCan] Auth failed - check X-AiCan-Key');
    } else {
      console.error('❌ [AiCan] Pipeline error:', res.status, json);
    }
    
  } catch (e) {
    console.error('[AiCan] Network error:', e);
    // Retry logic could go here
  }
})();

