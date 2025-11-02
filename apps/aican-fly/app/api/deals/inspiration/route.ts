import { NextResponse } from 'next/server';
import { duffelClient } from '../../../../src/lib/duffel-client';
import { withGoldenSignals } from '../../../../src/lib/golden-signals';

// Enforce Node.js runtime for AI-calling routes and external API calls
export const runtime = 'nodejs';

interface InspirationRequest {
  origin?: string;
  budget_max?: number;
}

/**
 * GET /api/deals/inspiration
 * Returns inspiration flight deals using real Duffel API data
 */
export const GET = withGoldenSignals('/api/deals/inspiration')(async function(request: Request) {
  try {
    const url = new URL(request.url);
    const origin = url.searchParams.get('origin') || 'LAX'; // Default to LAX
    const budgetMax = url.searchParams.get('budget_max') ? 
      parseFloat(url.searchParams.get('budget_max')!) : undefined;
    
    // Get real flight inspiration data from Duffel
    const offers = await duffelClient.getInspirationOffers(origin, budgetMax);
    
    // Transform Duffel offers to our API format
    const inspirationDeals = offers.map(offer => ({
      id: offer.id,
      destination: offer.slices[0].destination.city_name,
      destination_code: offer.slices[0].destination.iata_code,
      price: {
        amount: offer.total_amount,
        currency: offer.total_currency
      },
      departure_date: offer.slices[0].departure_datetime.split('T')[0],
      return_date: offer.slices[1]?.departure_datetime.split('T')[0] || null,
      airline: offer.slices[0].segments[0]?.marketing_carrier.name || 'Various Airlines',
      airline_code: offer.slices[0].segments[0]?.marketing_carrier.iata_code || 'XX',
      duration: offer.slices[0].duration,
      highlights: generateDestinationHighlights(offer.slices[0].destination.city_name),
      aircraft: offer.slices[0].segments[0]?.aircraft.name || 'Various Aircraft',
      stops: offer.slices[0].segments.length - 1,
      duffel_offer_id: offer.id // Store for booking reference
    }));

    return NextResponse.json({
      status: 'success',
      data: inspirationDeals,
      meta: {
        total: inspirationDeals.length,
        filters_applied: {
          origin: origin,
          budget_max: budgetMax || null
        },
        timestamp: new Date().toISOString(),
        request_id: `insp_${Date.now()}`,
        data_source: 'duffel_api',
        environment: process.env.DUFFEL_ACCESS_TOKEN?.startsWith('duffel_test_') ? 'test' : 'live'
      }
    }, {
      headers: {
        'Access-Control-Allow-Origin': '*',
        'Content-Type': 'application/json',
        'X-Data-Source': 'duffel-live'
      }
    });

  } catch (error) {
    // Fallback to mock data if Duffel API fails
    console.error('Duffel API failed, using fallback:', error);
    
    const fallbackDeals = [
      {
        id: 'fallback_001',
        destination: 'Paris, France',
        destination_code: 'CDG',
        price: { amount: '349.00', currency: 'USD' },
        departure_date: '2025-10-15',
        return_date: '2025-10-22',
        airline: 'Air France',
        airline_code: 'AF',
        highlights: ['Eiffel Tower', 'Louvre Museum', 'Notre Dame'],
        data_source: 'fallback'
      },
      {
        id: 'fallback_002',
        destination: 'Tokyo, Japan',
        destination_code: 'NRT',
        price: { amount: '789.00', currency: 'USD' },
        departure_date: '2025-11-08',
        return_date: '2025-11-18',
        airline: 'Japan Airlines',
        airline_code: 'JL',
        highlights: ['Mount Fuji', 'Temple Tours', 'Cherry Blossoms'],
        data_source: 'fallback'
      }
    ];

    return NextResponse.json({
      status: 'success',
      data: fallbackDeals,
      meta: {
        total: fallbackDeals.length,
        warning: 'Using fallback data due to API unavailability',
        timestamp: new Date().toISOString(),
        data_source: 'fallback'
      }
    }, {
      status: 200,
      headers: {
        'Content-Type': 'application/json',
        'X-Data-Source': 'fallback'
      }
    });
  }
});

/**
 * POST /api/deals/inspiration
 * Search for inspiration deals with specific criteria
 */
export async function POST(request: Request) {
  try {
    const body: InspirationRequest = await request.json();
    
    if (!body.origin) {
      return NextResponse.json({
        status: 'error',
        error: {
          message: 'Missing required field: origin',
          code: 'MISSING_ORIGIN'
        }
      }, { status: 400 });
    }

    // Use the same logic as GET but with POST body parameters
    const offers = await duffelClient.getInspirationOffers(body.origin, body.budget_max);
    
    const inspirationDeals = offers.map(offer => ({
      id: offer.id,
      destination: offer.slices[0].destination.city_name,
      destination_code: offer.slices[0].destination.iata_code,
      price: {
        amount: offer.total_amount,
        currency: offer.total_currency
      },
      departure_date: offer.slices[0].departure_datetime.split('T')[0],
      airline: offer.slices[0].segments[0]?.marketing_carrier.name || 'Various Airlines',
      duffel_offer_id: offer.id
    }));

    return NextResponse.json({
      status: 'success',
      data: inspirationDeals,
      meta: {
        total: inspirationDeals.length,
        data_source: 'duffel_api'
      }
    });

  } catch (error) {
    return NextResponse.json({
      status: 'error',
      error: {
        message: 'Failed to fetch inspiration deals',
        details: error instanceof Error ? error.message : 'Unknown error'
      }
    }, { status: 500 });
  }
}

/**
 * Generate destination highlights based on city name
 */
function generateDestinationHighlights(cityName: string): string[] {
  const highlights: Record<string, string[]> = {
    'Paris': ['Eiffel Tower', 'Louvre Museum', 'Notre Dame', 'Arc de Triomphe'],
    'London': ['Big Ben', 'British Museum', 'Tower Bridge', 'Buckingham Palace'],
    'Tokyo': ['Mount Fuji', 'Temple Tours', 'Cherry Blossoms', 'Shibuya Crossing'],
    'New York': ['Statue of Liberty', 'Central Park', 'Times Square', 'Empire State Building'],
    'Singapore': ['Marina Bay Sands', 'Gardens by the Bay', 'Merlion Park', 'Orchard Road'],
    'Dubai': ['Burj Khalifa', 'Palm Jumeirah', 'Dubai Mall', 'Desert Safari'],
    'Los Angeles': ['Hollywood Sign', 'Venice Beach', 'Griffith Observatory', 'Santa Monica Pier'],
    'Miami': ['South Beach', 'Art Deco District', 'Everglades', 'Little Havana']
  };

  return highlights[cityName] || ['Historic Sites', 'Local Cuisine', 'Cultural Attractions', 'Shopping Districts'];
}