import type { OpenStoryManifest, StorySlide } from '../types/story';
import { ensureAudioDataUri, ensureImageDataUri } from './dataUri';

/**
 * Generate a 2-second WAV beep tone as data URI
 * Fallback when audio is missing or placeholder
 */
function makeBeepWavDataUri(seconds = 2, freq = 440, sampleRate = 44100, amp = 0.2): string {
  const samples = Math.floor(seconds * sampleRate);
  const headerSize = 44;
  const buffer = new ArrayBuffer(headerSize + samples * 2);
  const view = new DataView(buffer);
  
  const u16 = (o: number, v: number) => view.setInt16(o, v, true);
  const u32 = (o: number, v: number) => view.setInt32(o, v, true);
  const str = (o: number, s: string) => {
    for (let i = 0; i < s.length; i++) view.setUint8(o + i, s.charCodeAt(i));
  };
  
  // RIFF header
  str(0, 'RIFF');
  u32(4, 36 + samples * 2);
  str(8, 'WAVE');
  str(12, 'fmt ');
  u32(16, 16);
  u16(20, 1); // PCM
  u16(22, 1); // Mono
  u32(24, sampleRate);
  u32(28, sampleRate * 2);
  u16(32, 2);
  u16(34, 16);
  str(36, 'data');
  u32(40, samples * 2);
  
  // Generate sine wave
  let off = 44;
  for (let i = 0; i < samples; i++) {
    const s = Math.sin(2 * Math.PI * freq * (i / sampleRate)) * amp;
    u16(off, Math.max(-1, Math.min(1, s)) * 0x7fff);
    off += 2;
  }
  
  // Convert to base64
  const bytes = new Uint8Array(buffer);
  let bin = '';
  for (let i = 0; i < bytes.length; i++) {
    bin += String.fromCharCode(bytes[i]);
  }
  return `data:audio/wav;base64,${btoa(bin)}`;
}

/**
 * Generate SVG gradient card with title and text
 * Fallback when image is missing
 */
function makeFallbackSVG(title: string, text: string): string {
  const esc = (x: string) => x.replace(/[&<>"]/g, m => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[m] || m));
  
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0ea5e9"/>
      <stop offset="100%" stop-color="#8b5cf6"/>
    </linearGradient>
  </defs>
  <rect width="1600" height="900" fill="url(#g)"/>
  <g font-family="ui-sans-serif,system-ui,Segoe UI,Roboto" fill="#fff">
    <text x="80" y="240" font-size="80" font-weight="700">${esc(title)}</text>
    <text x="80" y="340" font-size="40" opacity="0.9">${esc(text.slice(0, 120))}</text>
  </g>
</svg>`;
  
  const b64 = btoa(unescape(encodeURIComponent(svg)));
  return `data:image/svg+xml;base64,${b64}`;
}

/**
 * Normalize any story shape to OpenStoryManifest
 * 
 * Accepts:
 * - {slides: [...]} (already normalized)
 * - {pages: [{text, imageUrl, audioData}]} (API format)
 * - Gemini Storybook format
 * - Any custom format
 * 
 * Guarantees:
 * - All slides have image (generates SVG fallback)
 * - All slides have audio (generates beep fallback)
 * - Schema is OpenStoryManifest
 */
export function normalizeToOpenStoryManifest(input: any): OpenStoryManifest {
  const title = String(input?.title ?? 'Imported Story');
  const createdAt = input?.createdAt ?? new Date().toISOString();
  const slides: StorySlide[] = [];
  
  const pushFromRecord = (rec: any, idx: number) => {
    if (!rec || typeof rec !== 'object') return;
    
    // Text: try multiple keys
    const text = rec.text ?? rec.caption ?? rec.description ?? '';
    
    // Image: try multiple keys
    const rawImage = rec.image ?? rec.imageUrl ?? rec.img ?? rec.poster ?? undefined;
    let image: string | undefined = rawImage ? ensureImageDataUri(String(rawImage)) : undefined;
    
    // Audio: try multiple keys, detect placeholders
    const rawAudio = rec.audio ?? rec.audioUrl ?? rec.voiceover ?? rec.narration ?? rec.audioData ?? undefined;
    let audio: string | undefined = undefined;
    
    if (typeof rawAudio === 'string' && rawAudio.length > 0 && rawAudio !== '...base64_data...') {
      // Use dataUri helper to ensure proper MIME type
      audio = ensureAudioDataUri(rawAudio);
    }
    
    // Generate fallback beep if still missing
    if (!audio) {
      audio = makeBeepWavDataUri(2);
    }
    
    if (!image) {
      image = makeFallbackSVG(rec.title ?? `Page ${idx + 1}`, text);
    }
    
    slides.push({
      id: String(rec.id ?? idx + 1),
      title: rec.title ?? `Page ${idx + 1}`,
      caption: text,
      image,
      audio,
      durationSec: Number(rec.durationSec || 0) || 0,
    });
  };
  
  // Accept both slides[] and pages[]
  if (Array.isArray(input?.slides)) {
    input.slides.forEach((r: any, i: number) => pushFromRecord(r, i));
  } else if (Array.isArray(input?.pages)) {
    input.pages.forEach((r: any, i: number) => pushFromRecord(r, i));
  }
  
  return { title, createdAt, slides, meta: input?.meta };
}

