import { NextRequest, NextResponse } from "next/server";

/**
 * Plan-Only Generation Endpoint (P0 Hotfix)
 * Returns StoryPlan JSON instantly without asset synthesis
 * For P1 performance benchmark validation
 * 
 * Created by: GG (Gemini)
 * Correlation: gg-p0-unblock-20251102-A
 */

export async function POST(req: NextRequest) {
  try {
    const { title, prompt, pages } = await req.json();
    
    const numPages = pages || 12;
    const storyPages = [];
    
    for (let i = 1; i <= numPages; i++) {
      storyPages.push({
        page: i,
        text: `Page ${i}: ${prompt || 'Story content here'}`,
        imagePrompt: `Illustration for page ${i} showing: ${prompt}`,
        durationSec: 5
      });
    }
    
    const plan = {
      title: title || "Generated Story",
      pages: storyPages,
      generatedAt: new Date().toISOString(),
      planOnly: true
    };
    
    return NextResponse.json(plan, { status: 200 });
  } catch (error: any) {
    return NextResponse.json(
      { error: error?.message || "Plan generation failed" },
      { status: 500 }
    );
  }
}

export async function GET() {
  return NextResponse.json({
    endpoint: "/api/generate-plan",
    description: "Plan-only generation (no assets)",
    method: "POST",
    body: {
      title: "string (optional)",
      prompt: "string",
      pages: "number (optional, default: 12)"
    }
  });
}
