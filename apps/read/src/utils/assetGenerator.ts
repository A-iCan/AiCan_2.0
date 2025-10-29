// Asset Generator - Bridge between Extractor Bundle → OpenStoryManifest
// Per integration audit 2025-10-27
import { GoogleGenerativeAI } from '@google/generative-ai';
import type { ExtractorBundle, OpenStoryManifest, StorySlide } from '../types/story';

const apiKey = typeof window !== 'undefined' ? (process.env.NEXT_PUBLIC_GEMINI_API_KEY || '') : '';
const genAI = apiKey ? new GoogleGenerativeAI(apiKey) : null;

export interface ImageOptions {
  styleImage?: { dataUrl: string; mimeType: string };
  characterImage?: { dataUrl: string; mimeType: string };
}

export interface GeneratedAssets {
  imageUrl: string | null;
  audioData: string | null;
  duration: number;
}

// P0 FIX: Offline asset enrichment for Generate Story path
// Calls /api/enhanceAssets to add SVG images + WAV audio

/**
 * Generate SVG gradient card with title and caption (client-side)
 * Dev-mode fallback when API not available
 */
function generateSVGCard(title: string, caption: string): string {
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
    <text x="80" y="340" font-size="40" opacity="0.9">${esc(caption)}</text>
  </g>
</svg>`;
  
  return `data:image/svg+xml;base64,${btoa(unescape(encodeURIComponent(svg)))}`;
}

/**
 * Generate WAV beep tone (client-side)
 * Dev-mode fallback when API not available
 */
function generateWAVBeep(seconds: number = 2, freq: number = 440): string {
  const sampleRate = 44100;
  const samples = Math.floor(seconds * sampleRate);
  const headerSize = 44;
  const buffer = new ArrayBuffer(headerSize + samples * 2);
  const view = new DataView(buffer);
  
  const writeStr = (off: number, s: string) => {
    for (let i = 0; i < s.length; i++) {
      view.setUint8(off + i, s.charCodeAt(i));
    }
  };
  const write16 = (off: number, v: number) => view.setInt16(off, v, true);
  const write32 = (off: number, v: number) => view.setInt32(off, v, true);
  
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
  write16(32, 2);
  write16(34, 16);
  writeStr(36, 'data');
  write32(40, samples * 2);
  
  // Generate sine wave
  let offset = 44;
  for (let i = 0; i < samples; i++) {
    const t = i / sampleRate;
    const s = Math.sin(2 * Math.PI * freq * t) * 0.2;
    view.setInt16(offset, Math.max(-1, Math.min(1, s)) * 0x7fff, true);
    offset += 2;
  }
  
  // Convert to base64
  const bytes = new Uint8Array(buffer);
  let binary = '';
  for (let i = 0; i < bytes.length; i++) {
    binary += String.fromCharCode(bytes[i]);
  }
  return `data:audio/wav;base64,${btoa(binary)}`;
}

/**
 * Enrich slides client-side (dev-mode fallback)
 */
function enrichSlidesClientSide(slides: StorySlide[]): StorySlide[] {
  return slides.map((s, i) => ({
    ...s,
    image: s.image || generateSVGCard(s.title || `Slide ${i + 1}`, s.caption || ''),
    audio: s.audio || generateWAVBeep(2),
    durationSec: s.durationSec || 0
  }));
}

/**
 * Enhance slides with offline-generated assets (SVG + WAV)
 * Eliminates "Painting..." placeholders
 * 
 * Tries API first, falls back to client-side generation in dev mode
 */
export async function enhanceSlides(slides: StorySlide[]): Promise<StorySlide[]> {
  try {
    const r = await fetch('/api/enhanceAssets', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ slides })
    });
    
    if (r.ok) {
      const data = await r.json() as { slides: StorySlide[] };
      console.log('✅ Assets enriched via API');
      return data.slides || [];
    }
    
    // API not available (404 in dev mode) - use client-side fallback
    if (r.status === 404) {
      console.warn('⚠️  API not available, using client-side enrichment (dev mode)');
      return enrichSlidesClientSide(slides);
    }
    
    throw new Error(await r.text().catch(() => `HTTP ${r.status}`));
  } catch (error) {
    console.error('Slide enhancement failed, using client-side fallback:', error);
    // Always fall back to client-side generation
    return enrichSlidesClientSide(slides);
  }
}

/**
 * Enrich an entire manifest with offline assets
 * Used by Generate Story path
 */
export async function enrichManifest(manifest: OpenStoryManifest): Promise<OpenStoryManifest> {
  try {
    const slides = await enhanceSlides(manifest.slides || []);
    return { ...manifest, slides };
  } catch (error) {
    console.error('Manifest enrichment failed:', error);
    return manifest; // Return original if enrichment fails
  }
}

// Bundle → Manifest conversion utilities (for URL import path)

function base64ToBlobUrl(b64: string, contentType: string): string {
  const bin = atob(b64);
  const len = bin.length;
  const bytes = new Uint8Array(len);
  for (let i = 0; i < len; i++) bytes[i] = bin.charCodeAt(i);
  const blob = new Blob([bytes], { type: contentType || 'application/octet-stream' });
  return URL.createObjectURL(blob);
}

function slidesFromBundle(bundle: ExtractorBundle): StorySlide[] {
  const blobMap = new Map<string, string>();
  (bundle.assets || []).forEach(a => {
    blobMap.set(a.localPath, base64ToBlobUrl(a.base64, a.contentType));
  });

  const resolve = (s?: string) => {
    if (!s) return s;
    if (s.startsWith('data:') || s.startsWith('blob:') || s.startsWith('http')) return s;
    return blobMap.get(s) || s;
  };

  const out: StorySlide[] = [];
  const candidate = bundle.storyCandidate as any;

  const tryPush = (rec: any) => {
    if (!rec || typeof rec !== 'object') return;
    const image = resolve(rec.image || rec.img || rec.imageUrl || rec.poster);
    const audio = resolve(rec.audio || rec.audioUrl || rec.voiceover || rec.narration);
    const caption = rec.caption || rec.text || rec.description || '';
    const title = rec.title || rec.heading || rec.name || '';
    if (image || audio || caption) {
      out.push({
        id: rec.id || String(out.length + 1),
        title,
        image,
        audio,
        caption,
        durationSec: Number(rec.durationSec || 0) || 0,
      });
    }
  };

  const tryArray = (arr?: any[]) => Array.isArray(arr) && arr.forEach(tryPush);

  if (candidate) {
    tryArray((candidate as any).slides);
    tryArray((candidate as any).pages);
    tryArray((candidate as any).frames);
  }
  if (!out.length && Array.isArray(bundle.jsonBlocks)) {
    for (const b of bundle.jsonBlocks) {
      const j = (b as any).json;
      if (!j || typeof j !== 'object') continue;
      const keys = Object.keys(j).join(' ').toLowerCase();
      if (/(slides|pages|story|narration|chapters|frames)/.test(keys)) {
        tryArray((j as any).slides);
        tryArray((j as any).pages);
        tryArray((j as any).frames);
        if (out.length) break;
      }
    }
  }
  if (!out.length) {
    // final fallback: gallery of images from assets
    (bundle.assets || [])
      .filter(a => (a.contentType || '').startsWith('image/'))
      .slice(0, 48)
      .forEach((a, i) => out.push({
        id: `img-${i + 1}`, 
        title: `Image ${i + 1}`,
        image: blobMap.get(a.localPath), 
        caption: ''
      }));
  }
  return out;
}

/**
 * Extract URL to OpenStoryManifest
 * Calls /api/extract → bundle → manifest
 */
export async function extractToManifest(sourceUrl: string): Promise<OpenStoryManifest> {
  const r = await fetch('/api/extract', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ url: sourceUrl, zip: false })
  });
  if (!r.ok) throw new Error(await r.text().catch(() => `HTTP ${r.status}`));
  const bundle = await r.json() as ExtractorBundle;
  const slides = slidesFromBundle(bundle);
  return {
    title: bundle.metadata?.sourceUrl || 'Imported Story',
    createdAt: bundle.metadata?.fetchedAt,
    slides,
    meta: { originalBundle: bundle.metadata }
  };
}

/**
 * Generate image using Gemini 2.5 Flash Image API
 * Extracted from sourceCode.ts lines 142-149
 */
export async function generateImage(
  text: string,
  options?: ImageOptions
): Promise<string | null> {
  try {
    console.log('[CU2-AI] Generating image for:', text.slice(0, 50) + '...');
    
    if (!apiKey) {
      console.error('[CU2-AI] ❌ API key not found in import.meta.env.VITE_GEMINI_API_KEY');
      return null;
    }
    
    const fullPrompt = `Children's book illustration: ${text}. Vibrant, child-friendly watercolor style.`;
    
    const imageParts: any[] = [];
    if (options?.styleImage) {
      imageParts.push({
        inlineData: {
          mimeType: options.styleImage.mimeType,
          data: options.styleImage.dataUrl.split(',')[1]
        }
      });
    }
    if (options?.characterImage) {
      imageParts.push({
        inlineData: {
          mimeType: options.characterImage.mimeType,
          data: options.characterImage.dataUrl.split(',')[1]
        }
      });
    }
    imageParts.push({ text: fullPrompt });

    // FIX: Use imagen-3.0-generate-002 (released Feb 6, 2025)
    // This is the PUBLIC API version of Imagen 3
    const model = genAI.getGenerativeModel({ model: 'imagen-3.0-generate-002' });
    
    const result = await model.generateContent({
      contents: [{ role: 'user', parts: imageParts }]
    });

    const response = await result.response;
    const imageData = response.candidates?.[0]?.content?.parts?.[0];
    
    if (imageData && 'inlineData' in imageData) {
      const dataUri = `data:${imageData.inlineData.mimeType};base64,${imageData.inlineData.data}`;
      console.log('[CU2-AI] ✅ Image generated (imagen-3.0-generate-002):', dataUri.length, 'chars');
      return dataUri;
    }
    
    console.warn('[CU2-AI] ⚠️  Image generation returned no data');
    return null;
  } catch (error) {
    console.error('[CU2-AI] ❌ Image generation failed:', error);
    return null;
  }
}

/**
 * Generate audio narration using Gemini TTS
 * Extracted from sourceCode.ts lines 151-159
 */
export async function generateAudio(
  text: string,
  voice: string = 'Kore'
): Promise<string | null> {
  try {
    console.log('[CU2-AI] Generating audio for:', text.slice(0, 50) + '...');
    
    if (!apiKey) {
      console.error('[CU2-AI] ❌ API key not found in import.meta.env.VITE_GEMINI_API_KEY');
      return null;
    }
    
    // FIX: TTS requires responseModalities configuration (not available in current SDK version)
    // For now, return null to use placeholder until TTS is properly configured
    console.log('[CU2-AI] ℹ️  TTS not configured (responseModalities not supported in current SDK)');
    console.log('[CU2-AI] ℹ️  Falling back to placeholder beep audio');
    
    // TODO: When Google adds TTS support to @google/generative-ai SDK, configure here:
    // const model = genAI.getGenerativeModel({ model: 'gemini-tts-model' });
    // const result = await model.generateContent({
    //   contents: [{ parts: [{ text }] }],
    //   generationConfig: { responseModalities: ['AUDIO'], speechConfig: {...} }
    // });
    
    return null;
  } catch (error) {
    console.error('[CU2-AI] ❌ Audio generation failed:', error);
    return null;
  }
}

/**
 * Generate both image and audio in parallel
 * Extracted from sourceCode.ts lines 161-162
 */
export async function generatePageAssets(
  pageText: string,
  voice: string = 'Kore',
  imageOptions?: ImageOptions
): Promise<GeneratedAssets> {
  const start = performance.now();
  
  const [imageUrl, audioData] = await Promise.all([
    generateImage(pageText, imageOptions),
    generateAudio(pageText, voice)
  ]);
  
  const duration = performance.now() - start;
  
  return { imageUrl, audioData, duration };
}
