// P0 Fix: Offline asset enrichment (SVG images + WAV audio)
// Eliminates "Painting..." placeholders and enables auto-advance
// Per Tu's P0 patch set 2025-10-27

/**
 * Generate a 2-second WAV beep tone as base64
 * @param {Object} options - Audio generation options
 * @returns {string} Base64-encoded WAV file
 */
function wavBeepBase64({ seconds = 2, freq = 440, sampleRate = 44100, amp = 0.2 }) {
  const samples = Math.floor(seconds * sampleRate);
  const headerSize = 44;
  const buffer = new ArrayBuffer(headerSize + samples * 2);
  const view = new DataView(buffer);

  function writeStr(offset, str) {
    for (let i = 0; i < str.length; i++) {
      view.setUint8(offset + i, str.charCodeAt(i));
    }
  }
  function write16(offset, value) {
    view.setInt16(offset, value, true);
  }
  function write32(offset, value) {
    view.setInt32(offset, value, true);
  }

  // RIFF header
  writeStr(0, 'RIFF');
  write32(4, 36 + samples * 2);
  writeStr(8, 'WAVE');
  writeStr(12, 'fmt ');
  write32(16, 16);
  write16(20, 1); // PCM
  write16(22, 1); // Mono
  write32(24, sampleRate);
  write32(28, sampleRate * 2);
  write16(32, 2); // Block align
  write16(34, 16); // Bits per sample
  writeStr(36, 'data');
  write32(40, samples * 2);

  // Generate sine wave
  let offset = 44;
  for (let i = 0; i < samples; i++) {
    const time = i / sampleRate;
    const sampleValue = Math.sin(2 * Math.PI * freq * time) * amp;
    view.setInt16(offset, Math.max(-1, Math.min(1, sampleValue)) * 0x7fff, true);
    offset += 2;
  }

  // Convert to base64
  const bytes = new Uint8Array(buffer);
  let binary = '';
  for (let i = 0; i < bytes.length; i++) {
    binary += String.fromCharCode(bytes[i]);
  }
  return btoa(binary);
}

/**
 * Generate an SVG gradient card with title and caption as base64
 * @param {Object} options - Card generation options
 * @returns {string} Base64-encoded SVG
 */
function svgCardBase64({ title = '', caption = '' }) {
  const escapeHtml = (text = '') =>
    text.replace(/[&<>"]/g, (match) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[match]));
  
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0ea5e9"/>
      <stop offset="100%" stop-color="#8b5cf6"/>
    </linearGradient>
  </defs>
  <rect width="1600" height="900" fill="url(#g)"/>
  <g font-family="ui-sans-serif,system-ui,Segoe UI,Roboto" fill="#fff">
    <text x="80" y="240" font-size="80" font-weight="700">${escapeHtml(title)}</text>
    <text x="80" y="340" font-size="40" opacity="0.9">${escapeHtml(caption)}</text>
  </g>
</svg>`;
  
  return btoa(unescape(encodeURIComponent(svg)));
}

/**
 * Serverless function to enrich slides with offline-generated assets
 * Returns SVG images and WAV audio as data URIs
 */
export default async function handler(req, res) {
  try {
    if (req.method !== 'POST') {
      return res.status(405).end('Method Not Allowed');
    }

    const { slides = [] } = req.body || {};

    if (!Array.isArray(slides) || !slides.length) {
      return res.status(400).json({ error: 'slides[] required' });
    }

    // Enrich each slide with SVG image + WAV audio
    const enriched = slides.map((s, i) => {
      const img = `data:image/svg+xml;base64,${svgCardBase64({
        title: s.title || `Slide ${i + 1}`,
        caption: s.caption || s.text || ''
      })}`;
      
      const audio = `data:audio/wav;base64,${wavBeepBase64({ seconds: 2 })}`;

      return {
        ...s,
        image: s.image || img,
        audio: s.audio || audio,
        durationSec: s.durationSec || 0 // Audio will drive auto-advance
      };
    });

    return res.status(200).json({ slides: enriched });
  } catch (e) {
    console.error('Asset enrichment failed:', e);
    return res.status(500).json({ error: String(e?.message || e) });
  }
}

