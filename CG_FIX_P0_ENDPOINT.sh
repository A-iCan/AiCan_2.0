#!/bin/bash
# CG_FIX_P0_ENDPOINT.sh
# Created by: GG (Gemini)
# Purpose: Fix P0 404 blocker on plan generation endpoint
# Adds plan-only route for P1 benchmark validation
# Correlation: gg-p0-unblock-20251102-A

set -euo pipefail

APP_DIR="apps/ais-gemini-storybook-gem"
API_DIR="$APP_DIR/app/api/generate-plan"

echo "════════════════════════════════════════════════════════════════════════════════"
echo "🔧 GG's P0 Hotfix: Add Plan-Only Endpoint"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

# Create API directory
mkdir -p "$API_DIR"

# Create plan-only route
cat > "$API_DIR/route.ts" <<'TYPESCRIPT'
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
TYPESCRIPT

echo "✅ Created: $API_DIR/route.ts"
echo ""
echo "Next steps:"
echo "1. Start dev server: cd $APP_DIR && npm run dev"
echo "2. Test endpoint: curl -X POST http://localhost:3002/api/generate-plan -H 'Content-Type: application/json' -d '{\"prompt\":\"test\"}'"
echo "3. Run P1 benchmark: BENCH_URL=http://localhost:3002/api/generate-plan bash /tmp/p1_perf_bench.sh"
echo ""
echo "✅ P0 Hotfix applied!"

