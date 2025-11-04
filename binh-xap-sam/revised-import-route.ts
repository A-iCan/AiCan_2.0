import { NextRequest, NextResponse } from 'next/server';
import crypto from 'crypto';

// Manifest v1 structure validation
type ManifestV1 = {
  spec: 'aican.manifest/1.0';
  source: { url: string; collectedAt: string; agent: string };
  story: { title?: string; author?: string };
  slides: Array<{
    ix: number;
    image: { url: string; hash?: string };
    audio: { url: string; hash?: string; dur_s?: number };
    text?: string;
  }>;
  checksums?: { story: string; slides: string };
};

// REVISED: No parity validation - just structure check
function isValidManifest(obj: any): obj is ManifestV1 {
  if (!obj || typeof obj !== 'object') return false;
  if (obj.spec !== 'aican.manifest/1.0') return false;
  if (!obj.source || typeof obj.source !== 'object') return false;
  if (!Array.isArray(obj.slides)) return false;
  if (obj.slides.length === 0) return false;

  // Check slide structure
  for (const slide of obj.slides) {
    if (!Number.isInteger(slide.ix)) return false;
    if (!slide.image || typeof slide.image !== 'object') return false;
    if (!slide.image.url || typeof slide.image.url !== 'string') return false;
    // Audio is optional now - no parity check
  }

  return true;
}

export async function POST(req: NextRequest) {
  try {
    const body = await req.json();

    // Validate manifest structure only (no parity)
    if (!isValidManifest(body)) {
      return NextResponse.json(
        {
          ok: false,
          error: 'Invalid manifest: must match aican.manifest/1.0 schema'
        },
        { status: 400 }
      );
    }

    // REMOVED: Parity check - let render job handle mismatches
    // Old code that's gone:
    // const parityCheck = validateParity(body);
    // if (!parityCheck.ok) return { error: parityCheck.error };

    // Generate job ID for async processing
    const jobId = crypto.randomUUID();

    // Log acceptance
    console.log(`[import] Accepted manifest: ${body.story?.title || 'Untitled'}`);
    console.log(`[import]   Slides: ${body.slides.length}`);
    console.log(`[import]   Images: ${body.slides.filter((s: any) => s.image?.url).length}`);
    console.log(`[import]   Audio: ${body.slides.filter((s: any) => s.audio?.url).length}`);
    console.log(`[import]   Job ID: ${jobId}`);

    // TODO: Persist manifest to storage (GCS, database, /tmp)
    // TODO: Enqueue render job (Cloud Tasks, Bull Queue, or direct)

    return NextResponse.json(
      {
        ok: true,
        jobId,
        slides: body.slides.length,
        message: 'Manifest accepted; render job enqueued (implementation pending)'
      },
      { status: 202 } // Accepted, processing
    );
  } catch (error) {
    console.error('[import] Error:', error);
    return NextResponse.json(
      {
        ok: false,
        error: 'Internal server error'
      },
      { status: 500 }
    );
  }
}
