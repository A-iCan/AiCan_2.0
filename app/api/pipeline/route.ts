import type { NextRequest } from "next/server";

export const runtime = "nodejs"; // orchestrator only (no ffmpeg)

const RENDER_SERVICE_URL = process.env.RENDER_SERVICE_URL; // e.g. https://aican-render.run/render
const EXTRACTOR_URL = process.env.EXTRACTOR_ENDPOINT;      // optional: allow render svc to call this instead

export async function POST(req: NextRequest) {
  try {
    const body = await req.json();
    const { sourceUrl, manifest } = body;
    
    // If a manifest is provided without sourceUrl and a render service is configured,
    // forward the manifest directly to the render service (supports data: URIs)
    if (manifest && !sourceUrl && RENDER_SERVICE_URL) {
      const renderUrl = RENDER_SERVICE_URL; // expected to point to /render
      const r = await fetch(renderUrl, {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ manifest })
      });
      const data = await r.json().catch(() => ({}));
      if (!r.ok) {
        return new Response(JSON.stringify({ error: data.error || `render ${r.status}` }), { status: 502 });
      }
      return new Response(JSON.stringify(data), { status: 200 });
    }

    // H007: Temporary backward compat - accept direct manifest for local testing when no render service
    if (manifest && !sourceUrl && !RENDER_SERVICE_URL) {
      console.log('[Pipeline] Direct manifest mode (local testing)', { slides: manifest.slides?.length });
      return new Response(JSON.stringify({
        success: true,
        message: 'Manifest received (direct mode)',
        slides: manifest.slides?.length || 0
      }), {
        status: 200,
        headers: { 'content-type': 'application/json' }
      });
    }
    
    if (!sourceUrl) return new Response(JSON.stringify({ error:"sourceUrl required" }), { status:400 });

    // If no render service configured, return helpful error
    if (!RENDER_SERVICE_URL) {
      return new Response(JSON.stringify({ 
        error:"RENDER_SERVICE_URL not configured",
        note:"Deploy render service (Cloud Run/EC2) and set env var"
      }), { status:503 });
    }

    // Forward to Render Service (keeps Vercel light)
    const r = await fetch(RENDER_SERVICE_URL, {
      method:"POST",
      headers:{ "content-type":"application/json" },
      body: JSON.stringify({ sourceUrl, extractor: EXTRACTOR_URL })
    });

    const data = await r.json().catch(()=> ({}));
    if (!r.ok) return new Response(JSON.stringify({ error: data.error || `render ${r.status}` }), { status:502 });

    // P0: Audio parity hard-fail - critical validation
    // Enforce: audio.length === images.length (prevents sync failures)
    if (data.manifest) {
      const { slides } = data.manifest;
      if (Array.isArray(slides)) {
        const mismatches = slides.filter((s: any, i: number) => {
          const hasAudio = !!(s.audio);
          const hasImage = !!(s.image);
          if (hasAudio !== hasImage) return true; // Audio without image or vice versa
          return false;
        });

        if (mismatches.length > 0) {
          return new Response(JSON.stringify({
            error: "AUDIO_PARITY_VIOLATION",
            message: `${mismatches.length} slides have audio/image mismatch. All slides must have both or neither.`,
            failed_slides: mismatches.map((s: any, i: number) => ({
              slide_index: i,
              has_audio: !!s.audio,
              has_image: !!s.image
            })),
            gate_status: "FAILED"
          }), { status:400 });
        }
      }
    }

    return new Response(JSON.stringify(data), { status:200 });
  } catch (e:any) {
    return new Response(JSON.stringify({ error: e?.message || "pipeline error" }), { status:500 });
  }
}

export async function GET() {
  return new Response(JSON.stringify({
    status: "ok",
    service: "AiCan Pipeline API (Orchestrator)",
    version: "2.0.0",
    config: {
      render_service: !!RENDER_SERVICE_URL,
      extractor: !!EXTRACTOR_URL
    }
  }), { status: 200 });
}
