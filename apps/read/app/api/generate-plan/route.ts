/**
 * /api/generate-plan - Lightweight endpoint for story plan generation only
 * 
 * Purpose: P1 validation and performance testing
 * Returns: StoryPlan JSON only (no images, no audio)
 * Target: <100ms response time for hypothesis testing
 * 
 * Correlation ID: gg-p0-fix-api-20251102T2255Z
 * SOP: v22.2.3
 */

import { NextRequest, NextResponse } from 'next/server';
import { getAI, SYSTEM_INSTRUCTION } from '@/lib/gemini';
import { storyPlanSchema } from '@/lib/schema';
import type { StoryPlan } from '@/lib/types';

// Fast timeout for plan-only generation
export const maxDuration = 15;

export async function POST(req: NextRequest) {
  try {
    const body = await req.json();
    const {
      prompt,
      pages = 8,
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
    const startTime = Date.now();

    // Generate story plan using Gemini Structured Output
    const userPrompt = `Create a children's storybook about: ${prompt}

Constraints:
- pages: ${pages}
- style: ${style}
- reading_level: ${readingLevel}
- Keep content culturally respectful and inclusive`;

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

    const duration = Date.now() - startTime;

    return NextResponse.json({
      ok: true,
      plan,
      metadata: {
        duration_ms: duration,
        pages_generated: plan.pages.length,
        model: 'gemini-2.0-flash-exp',
        timestamp: new Date().toISOString()
      }
    });

  } catch (error: any) {
    console.error('[API Error]', error);
    return NextResponse.json(
      {
        ok: false,
        error: error?.message || 'Story plan generation failed',
        details: process.env.NODE_ENV === 'development' ? error?.stack : undefined
      },
      { status: 500 }
    );
  }
}

// GET endpoint for health check
export async function GET() {
  return NextResponse.json({
    ok: true,
    endpoint: '/api/generate-plan',
    purpose: 'Lightweight story plan generation for P1 validation',
    status: 'operational',
    timestamp: new Date().toISOString()
  });
}
