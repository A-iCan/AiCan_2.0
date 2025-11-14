// apps/read/app/api/pipeline/route.ts
// POST /api/pipeline - Extension payload intake with P0 parity gate
// Correlation ID: CORR-20251030-yt-01

import { NextRequest, NextResponse } from 'next/server';

type Slide = { imageDataUri: string; audioDataUri?: string; text?: string };
type Payload = { title?: string; author?: string; slides: Slide[] };

function bad(msg: string, extra: Record<string, unknown> = {}) {
  return NextResponse.json({ ok: false, error: msg, ...extra }, { status: 400 });
}

export async function POST(req: NextRequest) {
  // X-AiCan-Key authentication (per Protocol v0.2)
  const apiKey = req.headers.get('x-aican-key');
  if (!apiKey || apiKey.length < 8) {
    return NextResponse.json(
      { ok: false, error: 'Missing/invalid X-AiCan-Key' }, 
      { status: 401 }
    );
  }

  let payload: Payload;
  try {
    payload = await req.json();
  } catch {
    return bad('Invalid JSON');
  }
  if (!payload?.slides || !Array.isArray(payload.slides)) return bad('Missing slides');

  const images = payload.slides.filter(s => !!s.imageDataUri).length;
  const audios = payload.slides.filter(s => !!s.audioDataUri).length;

  // P0 Parity Gate (evidence-first governance per SOP v22)
  // Rationale: Audio/image mismatch causes video corruption
  // Action: Hard reject (400) to force extension fix
  if (images !== audios) {
    return bad('Parity violation: images !== audio', { images, audios });
  }

  // Success: Accept payload and return job ID
  // TODO: Persist manifest, enqueue render job, integrate bandit on publish
  const jobId = crypto.randomUUID();
  
  return NextResponse.json({ 
    ok: true, 
    jobId,
    slidesCount: payload.slides.length,
    parityCheck: 'PASS'
  });
}
