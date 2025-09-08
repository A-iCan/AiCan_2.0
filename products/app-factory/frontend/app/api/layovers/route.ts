import { NextResponse } from "next/server";
import { callGemini } from "@/lib/gemini";
import { safeRequestJson } from "@/lib/utils/safeJson";

export async function POST(req: Request) {
  try {
    const body = await safeRequestJson(req);
    const { from, to, maxLayovers = 2, minLayoverTime = 60, preferences = {} } = body;

    if (!from || !to) {
      return NextResponse.json({
        error: "Missing required fields: from, to"
      }, { status: 400 });
    }

    // Call Gemini to optimize layover strategy
    const prompt = `Plan optimal layover strategy for flight booking.
    Origin: ${from}
    Destination: ${to}
    Max layovers: ${maxLayovers}
    Min layover time: ${minLayoverTime} minutes
    Preferences: ${JSON.stringify(preferences)}

    Return a JSON response with layover recommendations including:
    - Best hub airports for connections
    - Recommended layover durations by airport
    - Risk assessment for tight connections
    - Alternative routing options
    - Cost vs time tradeoffs for each option`;

    const result = await callGemini(prompt, body);

    return NextResponse.json({
      ok: true,
      service: "layover-optimizer",
      query: { from, to, maxLayovers, minLayoverTime, preferences },
      result: result,
      timestamp: new Date().toISOString()
    });

  } catch (error) {
    console.error('Layovers API error:', error);
    return NextResponse.json({
      error: "Layover optimization failed",
      details: error instanceof Error ? error.message : "Unknown error"
    }, { status: 500 });
  }
}

export async function GET(req: Request) {
  const { searchParams } = new URL(req.url);
  const from = searchParams.get('from');
  const to = searchParams.get('to');
  const maxLayovers = searchParams.get('maxLayovers') || '2';
  const minLayoverTime = searchParams.get('minLayoverTime') || '60';

  if (!from || !to) {
    return NextResponse.json({
      error: "Query parameters required: from, to",
      example: "/api/layovers?from=LAX&to=NRT&maxLayovers=1&minLayoverTime=90"
    }, { status: 400 });
  }

  // Convert GET to POST format
  return POST({
    json: async () => ({
      from,
      to,
      maxLayovers: parseInt(maxLayovers),
      minLayoverTime: parseInt(minLayoverTime)
    })
  } as Request);
}
