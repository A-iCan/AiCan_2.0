/**
 * Pattern Storage API for AiCan Read
 * Stores DevTool metrics from extracted storybooks to improve generation quality
 * 
 * MVP-B: AiCan Read × Storybook Patterns Integration
 * Correlation ID: read-pattern-api
 */

import { NextRequest, NextResponse } from 'next/server';

// Pattern interface based on DevTool extractor metrics
interface StorybookPattern {
  pattern_id: string;
  source_url?: string;
  extracted_at: string;
  devtool_metrics: {
    apiCount?: number;
    warningCount?: number;
    componentCount?: number;
    lcp_ms?: number;
    cls?: number;
    fid_ms?: number;
    performance_score?: number;
  };
  story_metadata?: {
    title?: string;
    pages?: number;
    theme_keywords?: string[];
    quality_score?: number;
  };
  usage_count: number;
  last_used?: string;
  created_at: string;
}

// In-memory store (replace with Vercel KV or Supabase in production)
const patternStore = new Map<string, StorybookPattern>();

/**
 * GET /api/storybook-patterns
 * Retrieve patterns by ID or search
 */
export async function GET(req: NextRequest) {
  try {
    const { searchParams } = new URL(req.url);
    const patternId = searchParams.get('pattern_id');
    const limit = parseInt(searchParams.get('limit') || '10');

    if (patternId) {
      // Get specific pattern
      const pattern = patternStore.get(patternId);
      
      if (!pattern) {
        return NextResponse.json(
          { error: 'Pattern not found' },
          { status: 404 }
        );
      }

      // Update usage
      pattern.usage_count++;
      pattern.last_used = new Date().toISOString();
      patternStore.set(patternId, pattern);

      return NextResponse.json({ pattern });
    }

    // Get all patterns (limited)
    const patterns = Array.from(patternStore.values())
      .sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())
      .slice(0, limit);

    return NextResponse.json({ 
      patterns,
      total: patternStore.size,
      returned: patterns.length
    });

  } catch (error) {
    console.error('Pattern retrieval error:', error);
    return NextResponse.json(
      { error: 'Failed to retrieve patterns' },
      { status: 500 }
    );
  }
}

/**
 * POST /api/storybook-patterns
 * Store a new pattern from DevTool extraction
 */
export async function POST(req: NextRequest) {
  try {
    const body = await req.json();
    
    // Validate required fields
    if (!body.devtool_metrics) {
      return NextResponse.json(
        { error: 'devtool_metrics is required' },
        { status: 400 }
      );
    }

    // Generate pattern ID
    const pattern_id = body.pattern_id || `pattern_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    
    const pattern: StorybookPattern = {
      pattern_id,
      source_url: body.source_url,
      extracted_at: body.extracted_at || new Date().toISOString(),
      devtool_metrics: {
        apiCount: body.devtool_metrics.apiCount || 0,
        warningCount: body.devtool_metrics.warningCount || 0,
        componentCount: body.devtool_metrics.componentCount || 0,
        lcp_ms: body.devtool_metrics.lcp_ms,
        cls: body.devtool_metrics.cls,
        fid_ms: body.devtool_metrics.fid_ms,
        performance_score: body.devtool_metrics.performance_score
      },
      story_metadata: body.story_metadata || {},
      usage_count: 0,
      created_at: new Date().toISOString()
    };

    // Store pattern
    patternStore.set(pattern_id, pattern);

    console.log(`[Pattern Storage] Stored pattern ${pattern_id}`);
    console.log(`[Pattern Storage] DevTool metrics: ${JSON.stringify(pattern.devtool_metrics)}`);

    return NextResponse.json({ 
      success: true,
      pattern_id,
      message: 'Pattern stored successfully',
      total_patterns: patternStore.size
    }, { status: 201 });

  } catch (error) {
    console.error('Pattern storage error:', error);
    return NextResponse.json(
      { error: 'Failed to store pattern' },
      { status: 500 }
    );
  }
}

/**
 * DELETE /api/storybook-patterns?pattern_id=xxx
 * Remove a pattern (cleanup)
 */
export async function DELETE(req: NextRequest) {
  try {
    const { searchParams } = new URL(req.url);
    const patternId = searchParams.get('pattern_id');

    if (!patternId) {
      return NextResponse.json(
        { error: 'pattern_id is required' },
        { status: 400 }
      );
    }

    const deleted = patternStore.delete(patternId);

    if (!deleted) {
      return NextResponse.json(
        { error: 'Pattern not found' },
        { status: 404 }
      );
    }

    return NextResponse.json({ 
      success: true,
      message: 'Pattern deleted',
      remaining: patternStore.size
    });

  } catch (error) {
    console.error('Pattern deletion error:', error);
    return NextResponse.json(
      { error: 'Failed to delete pattern' },
      { status: 500 }
    );
  }
}

