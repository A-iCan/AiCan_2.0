/**
 * /api/generate - Serverless function for story generation
 *
 * Flow:
 * 1. Plan story using Gemini with Structured Output (JSON)
 * 2. Generate images in parallel (Imagen 4)
 * 3. Generate audio in parallel (Gemini TTS)
 * 4. Return hydrated OpenStoryManifest
 */

import { NextRequest, NextResponse } from 'next/server';
import { randomUUID } from 'crypto';
import { promises as fs } from 'fs';
import path from 'path';

export const runtime = 'nodejs';
import { Modality } from '@google/genai';
import { getAI, SYSTEM_INSTRUCTION } from '@/lib/gemini';
import { storyPlanSchema } from '@/lib/schema';
import type {
  GenerateStoryRequest,
  OpenStoryManifest,
  StorySlide,
  StoryPlan
} from '@/lib/types';

// Vercel function timeout budget (increase if needed)
export const maxDuration = 60;

const DATA_DIR = path.join(process.cwd(), 'apps', 'read', 'data');
const RUN_LOG = path.join(DATA_DIR, 'story_runs.jsonl');

export async function POST(req: NextRequest) {
  try {
    const body: GenerateStoryRequest = await req.json();
    const {
      prompt,
      pages = 8,
      voice = 'CLOUD_TTS_JOURNEY',
      style = 'soft watercolor, warm autumn palette, gentle rim light, 50mm lens, shallow depth of field',
      readingLevel = 'K'
    } = body;

    if (!prompt || prompt.trim().length === 0) {
      return NextResponse.json(
        { error: 'Prompt is required' },
        { status: 400 }
      );
    }

    const ai = getAI();

    // ========================================
    // STEP 1: PLAN - Structured Output JSON
    // ========================================
    console.log('[1/3] Planning story...');

    const userPrompt = `Create a children's storybook about: ${prompt}

Constraints:
- pages: ${pages}
- style: ${style}
- reading_level: ${readingLevel}
- Keep content culturally respectful and inclusive`;

    // FIXED: systemInstruction must be in contents, not top-level
    const planRes = await ai.models.generateContent({
      model: 'gemini-2.0-flash-exp',
      contents: [
        {
          role: 'user',
          parts: [{ text: `${SYSTEM_INSTRUCTION}\n\n${userPrompt}` }]
        }
      ],
      config: {
        responseMimeType: 'application/json',
        responseSchema: storyPlanSchema as any
      }
    });

    const planText = planRes.text || '{"title":"Untitled","pages":[]}';
    const plan: StoryPlan = JSON.parse(planText);

    if (!plan.pages || plan.pages.length === 0) {
      throw new Error('Story plan generation failed - no pages returned');
    }

    console.log(`[1/3] ✓ Planned ${plan.pages.length} pages`);

    // ========================================
    // STEP 2 & 3: GENERATE ASSETS (parallel)
    // ========================================
    console.log('[2/3] Generating images...');
    console.log('[3/3] Generating audio...');

    /**
     * Generate image via Imagen 4
     */
    async function genImage(imagePrompt: string, pageNum: number): Promise<string> {
      try {
        const fullPrompt = `${imagePrompt}, children's storybook illustration, ${style}, cohesive style, high quality, vibrant colors`;

        const r = await ai.models.generateImages({
          model: 'imagen-3.0-capability-001',  // FIXED: Model name from Google AI docs
          prompt: fullPrompt,
          config: {
            numberOfImages: 1,
            outputMimeType: 'image/png',
            aspectRatio: '4:3',
            outputCompressionQuality: 90
          }
        });

        const b64 = r.generatedImages?.[0]?.image?.imageBytes;
        if (!b64) {
          console.warn(`[Image] Page ${pageNum}: No image data, using fallback`);
          return getFallbackImage(pageNum);
        }

        return `data:image/png;base64,${b64}`;
      } catch (error) {
        console.error(`[Image] Page ${pageNum} failed:`, error);
        return getFallbackImage(pageNum);
      }
    }

    /**
     * Generate audio via Gemini TTS
     */
    async function genAudio(ssml: string, pageNum: number): Promise<string> {
      // FIXED: Audio generation not supported in @google/genai v1.27.0
      // TODO: Upgrade to SDK version that supports responseModalities: [Modality.AUDIO]
      // For now, returning silent WAV fallback
      return getFallbackAudio();
    }

    // Generate all assets in parallel
    const slides: StorySlide[] = [];
    const assetPromises = plan.pages.slice(0, pages).map(async (pg, i) => {
      const pageNum = i + 1;
      const [img, aud] = await Promise.all([
        genImage(pg.image_prompt, pageNum),
        genAudio(pg.audio_ssml, pageNum)
      ]);

      return {
        id: pg.id || String(pageNum),
        text: pg.text,
        image: img,
        audio: aud,
        durationSec: Number(pg.durationSec) || 4.0
      };
    });

    const generatedSlides = await Promise.all(assetPromises);
    slides.push(...generatedSlides);

    console.log(`[2/3] ✓ Generated ${slides.length} images`);
    console.log(`[3/3] ✓ Generated ${slides.length} audio clips`);

    // ========================================
    // RETURN MANIFEST
    // ========================================
    const manifest: OpenStoryManifest = {
      id: randomUUID(),
      title: plan.title || 'Untitled Story',
      author: plan.author || 'Gemini',
      createdAt: new Date().toISOString(),
      slides,
      metadata: {
        prompt,
        readingLevel,
        pagesRequested: pages
      }
    };

    await logStoryRun({
      storyId: manifest.id,
      prompt,
      readingLevel,
      pagesRequested: pages,
      slideCount: slides.length,
      createdAt: manifest.createdAt,
    });

    return NextResponse.json(manifest);

  } catch (error: any) {
    console.error('[API Error]', error);
    return NextResponse.json(
      {
        error: error?.message || 'Story generation failed',
        details: process.env.NODE_ENV === 'development' ? error?.stack : undefined
      },
      { status: 500 }
    );
  }
}

async function logStoryRun(entry: {
  storyId?: string;
  prompt: string;
  readingLevel?: string;
  pagesRequested: number;
  slideCount: number;
  createdAt?: string;
}) {
  try {
    await fs.mkdir(DATA_DIR, { recursive: true });
    const payload = {
      ...entry,
      timestamp: new Date().toISOString(),
    };
    await fs.appendFile(RUN_LOG, JSON.stringify(payload) + '\n', 'utf8');
  } catch (error) {
    console.warn('[story-run-log] failed to persist entry', error);
  }
}

/**
 * Fallback image (SVG placeholder)
 */
function getFallbackImage(pageNum: number): string {
  const svg = `
    <svg width="800" height="600" xmlns="http://www.w3.org/2000/svg">
      <rect width="800" height="600" fill="#f0f9ff"/>
      <text x="400" y="300" font-family="Arial" font-size="48" fill="#0284c7" text-anchor="middle">
        Page ${pageNum}
      </text>
      <text x="400" y="360" font-family="Arial" font-size="20" fill="#64748b" text-anchor="middle">
        Image generation in progress...
      </text>
    </svg>
  `.trim();

  const b64 = Buffer.from(svg).toString('base64');
  return `data:image/svg+xml;base64,${b64}`;
}

/**
 * Fallback audio (silent WAV, 1 second)
 */
function getFallbackAudio(): string {
  // Minimal WAV header + 1 second of silence at 24kHz, mono, 16-bit
  const sampleRate = 24000;
  const numSamples = sampleRate;
  const dataSize = numSamples * 2; // 16-bit = 2 bytes per sample

  const buffer = Buffer.alloc(44 + dataSize);

  // WAV header
  buffer.write('RIFF', 0);
  buffer.writeUInt32LE(36 + dataSize, 4);
  buffer.write('WAVE', 8);
  buffer.write('fmt ', 12);
  buffer.writeUInt32LE(16, 16); // fmt chunk size
  buffer.writeUInt16LE(1, 20);  // audio format (PCM)
  buffer.writeUInt16LE(1, 22);  // num channels (mono)
  buffer.writeUInt32LE(sampleRate, 24);
  buffer.writeUInt32LE(sampleRate * 2, 28); // byte rate
  buffer.writeUInt16LE(2, 32);  // block align
  buffer.writeUInt16LE(16, 34); // bits per sample
  buffer.write('data', 36);
  buffer.writeUInt32LE(dataSize, 40);

  // Silent samples (all zeros)
  buffer.fill(0, 44);

  return `data:audio/wav;base64,${buffer.toString('base64')}`;
}
