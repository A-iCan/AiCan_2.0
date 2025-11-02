
export const runtime = 'nodejs';

export async function POST(request: Request) {
  try {
    const body = await request.json();
    const { origin, destination, departure_date } = body;
    
    // Validate required fields
    if (!origin || !destination || !departure_date) {
      return new Response(JSON.stringify({
        error: 'Missing required fields: origin, destination, departure_date'
      }), {
        status: 400,
        headers: { 'content-type': 'application/json' }
      });
    }
    
    // Mock response for now - will be replaced with live Duffel API
    const mockOffers = [
      {
        id: 'off_123',
        total_amount: '299.00',
        currency: 'USD',
        airline: 'American Airlines',
        departure_time: '08:00',
        arrival_time: '11:30',
        duration: '3h 30m'
      },
      {
        id: 'off_456', 
        total_amount: '345.00',
        currency: 'USD',
        airline: 'United Airlines',
        departure_time: '14:15',
        arrival_time: '17:45', 
        duration: '3h 30m'
      }
    ];
    
    return new Response(JSON.stringify({
      success: true,
      offers: mockOffers,
      search: { origin, destination, departure_date }
    }), {
      headers: { 'content-type': 'application/json' }
    });
    
  } catch (error) {
    return new Response(JSON.stringify({
      error: 'Internal server error',
      message: error instanceof Error ? error.message : 'Unknown error'
    }), {
      status: 500,
      headers: { 'content-type': 'application/json' }
    });
  }
}
