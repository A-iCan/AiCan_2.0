import { NextRequest, NextResponse } from 'next/server';
import { GeminiClient } from '../../lib/gemini';

// AiCan Fly - Arrival-Time Flight Search API
// POST /api/arrivals - Plan flights by arrival constraint

interface ArrivalSearchRequest {
  origin: string;
  destination: string;
  arriveByLocal: string; // ISO 8601 with timezone
  prefs?: {
    minLayoverMins?: number;
    maxStops?: number;
    preferredAirlines?: string[];
    budgetMax?: number;
  };
}

interface FlightPlan {
  flights: {
    segment: number;
    airline: string;
    flight: string;
    origin: string;
    destination: string;
    departure: string;
    arrival: string;
    duration: string;
  }[];
  reasoning: string;
  totalDuration: string;
  warnings: string[];
  metadata: {
    searchTime: string;
    model: string;
    confidence: 'high' | 'medium' | 'low';
  };
}

export async function POST(req: NextRequest): Promise<NextResponse> {
  const startTime = Date.now();

  try {
    const body: ArrivalSearchRequest = await req.json();

    // Validate required fields
    if (!body.origin || !body.destination || !body.arriveByLocal) {
      return NextResponse.json({
        error: 'Missing required fields',
        required: ['origin', 'destination', 'arriveByLocal'],
        example: {
          origin: 'PDX',
          destination: 'HND',
          arriveByLocal: '2025-11-03T18:00:00+09:00',
          prefs: {
            minLayoverMins: 75,
            maxStops: 2
          }
        }
      }, { status: 400 });
    }

    // Validate arrival time format
    try {
      new Date(body.arriveByLocal);
    } catch (error) {
      return NextResponse.json({
        error: 'Invalid arriveByLocal format',
        expected: 'ISO 8601 with timezone (e.g., 2025-11-03T18:00:00+09:00)'
      }, { status: 400 });
    }

    console.log(`✈️ Arrival search: ${body.origin}→${body.destination} by ${body.arriveByLocal}`);

    // Initialize Gemini client
    const gemini = new GeminiClient();

    // Plan flights by arrival time
    const plan = await gemini.planByArrival({
      origin: body.origin,
      destination: body.destination,
      arriveByLocal: body.arriveByLocal,
      prefs: body.prefs
    });

    const processingTime = Date.now() - startTime;

    // Build response with metadata
    const response: FlightPlan = {
      ...plan,
      metadata: {
        searchTime: `${processingTime}ms`,
        model: process.env.GEMINI_API_MODEL || 'gemini-2.0-flash-exp',
        confidence: processingTime < 2000 ? 'high' :
                   processingTime < 5000 ? 'medium' : 'low'
      }
    };

    console.log(`✅ Arrival search complete: ${response.flights.length} segments, ${processingTime}ms`);

    return NextResponse.json({
      ok: true,
      plan: response,
      query: {
        origin: body.origin,
        destination: body.destination,
        arriveByLocal: body.arriveByLocal
      },
      timestamp: new Date().toISOString()
    });

  } catch (error) {
    const processingTime = Date.now() - startTime;
    console.error('Arrival search error:', error);

    return NextResponse.json({
      ok: false,
      error: 'Flight search failed',
      details: (error as Error).message,
      processingTime: `${processingTime}ms`,
      timestamp: new Date().toISOString()
    }, { status: 500 });
  }
}

// Health check for arrival search
export async function GET(): Promise<NextResponse> {
  try {
    const hasGeminiKey = !!process.env.GEMINI_API_KEY;
    const model = process.env.GEMINI_API_MODEL || 'gemini-2.0-flash-exp';

    return NextResponse.json({
      service: 'AiCan Fly Arrival Search',
      status: 'healthy',
      config: {
        gemini_configured: hasGeminiKey,
        model: model,
        features: [
          'arrival-time planning',
          'smart layovers',
          'timezone handling',
          'connection warnings'
        ]
      },
      timestamp: new Date().toISOString()
    });

  } catch (error) {
    return NextResponse.json({
      service: 'AiCan Fly Arrival Search',
      status: 'unhealthy',
      error: (error as Error).message,
      timestamp: new Date().toISOString()
    }, { status: 500 });
  }
}
