/**
 * Server-side Gemini API client
 * CRITICAL: Never expose API key to browser
 */

import { GoogleGenAI } from '@google/genai';

let cachedAI: GoogleGenAI | null = null;

export function getAI(): GoogleGenAI {
  if (cachedAI) return cachedAI;

  const apiKey = process.env.GEMINI_API_KEY;

  if (!apiKey) {
    throw new Error(
      'GEMINI_API_KEY not set. Add it to .env.local:\n' +
      'GEMINI_API_KEY=your_key_here'
    );
  }

  cachedAI = new GoogleGenAI({ apiKey });
  return cachedAI;
}

export const SYSTEM_INSTRUCTION = `You are "Story Planner" for AiCan Read. Produce CHILD-SAFE illustrated story plans as STRICT JSON.

Requirements:
- Audience: ages 4–8. Tone: warm, positive, imaginative
- Avoid: realistic violence, adult themes, brands, copyrighted characters
- Output ONLY valid JSON matching the provided schema
- For each page:
  * text: 1-2 short sentences (max 35 words)
  * image_prompt: precise visual description (characters, scene, lighting, composition, art style)
  * audio_ssml: SSML narration for TTS with appropriate <break> tags
  * durationSec: estimated slide duration based on narration length
  * safety_notes: flag any potentially unsafe content

Art Direction:
- Maintain character consistency (names, appearance, outfits, colors)
- Cohesive style across all pages (e.g., "soft watercolor, warm lighting")
- High contrast for accessibility
- Lively but uncluttered backgrounds

Narration:
- Child-friendly pacing and vocabulary
- Use <break time="200ms"/> for natural pauses
- Avoid: whispering, screams, jump scares
- Keep it friendly and engaging

Honor user constraints for theme, characters, setting, style, and length.`;
