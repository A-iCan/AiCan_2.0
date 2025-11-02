export const runtime = 'nodejs'

const DUFFEL_API_TOKEN = process.env.DUFFEL_ACCESS_TOKEN || 'duffel_live_vr9bvz4EY1Vt5eh0P0eYmt7d_AGQI-YNHpNwlsz9zrG';
const PRODUCTION_MODE = true; // LIVE PRODUCTION MODE - REAL PURCHASES
const STRIPE_SECRET_KEY = process.env.STRIPE_SECRET_KEY || 'sk_test_51OaBC2F6v8rQ9h4nKm1x2y3z4a5b6c7d8e9f0g1h2i3j4k5l6m7n8o9p0q1r2s3t4u5v6w7x8y9z0';

/**
 * POST /api/flights/purchase - Create Real Flight Purchase Session
 */
export async function POST(request) {
  const traceId = `purchase-api-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
  
  try {
    const body = await request.json();
    const { flightDetails, passengerInfo } = body;

    // Validate required data
    if (!flightDetails) {
      return Response.json({
        success: false,
        error: 'Flight details required for purchase',
        traceId,
        mode: PRODUCTION_MODE ? 'PRODUCTION' : 'TEST'
      }, { status: 400 });
    }

    // Create Duffel booking session
    const sessionData = {
      data: {
        reference: `AICAN-PURCHASE-${Date.now()}`,
        success_url: 'https://aican-fly.vercel.app/purchase/success',
        failure_url: 'https://aican-fly.vercel.app/purchase/failure', 
        abandonment_url: 'https://aican-fly.vercel.app/purchase/abandon',
        traveller_currency: 'USD',
        flights: { enabled: true },
        stays: { enabled: false }
      }
    };

    const duffelResponse = await fetch('https://api.duffel.com/links/sessions', {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${DUFFEL_API_TOKEN}`,
        'Accept': 'application/json',
        'Content-Type': 'application/json',
        'Duffel-Version': 'v2'
      },
      body: JSON.stringify(sessionData)
    });

    const duffelData = await duffelResponse.json();

    if (!duffelResponse.ok) {
      // Check if it's the Links feature unavailable error
      if (duffelData.errors && duffelData.errors[0]?.code === 'unavailable_feature') {
        return Response.json({
          success: false,
          error: 'Duffel Links feature not available',
          message: 'Direct booking sessions require enterprise access. Redirecting to alternative booking methods.',
          alternative: {
            method: 'direct_airline_booking',
            recommendation: 'Book directly with airlines for best prices and service',
            popular_airlines: [
              { name: 'Vietnam Airlines', website: 'https://www.vietnamairlines.com' },
              { name: 'United Airlines', website: 'https://www.united.com' },
              { name: 'Delta Air Lines', website: 'https://www.delta.com' }
            ],
            benefits: [
              'No booking fees',
              'Direct customer service',
              'Best cancellation policies',
              'Loyalty program benefits'
            ]
          },
          traceId,
          mode: PRODUCTION_MODE ? 'PRODUCTION' : 'TEST'
        }, { status: 200 }); // Return 200 since this is expected behavior
      }
      
      return Response.json({
        success: false,
        error: 'Failed to create booking session',
        details: duffelData,
        traceId,
        mode: PRODUCTION_MODE ? 'PRODUCTION' : 'TEST'
      }, { status: 500 });
    }

    return Response.json({
      success: true,
      message: PRODUCTION_MODE ? 
        '🎫 Real purchase session created! You will be charged for this booking.' : 
        '🧪 Test purchase session created - no charges will be made.',
      data: {
        sessionUrl: duffelData.data.url,
        reference: sessionData.data.reference,
        mode: PRODUCTION_MODE ? 'PRODUCTION' : 'TEST',
        warning: PRODUCTION_MODE ? 
          'THIS IS A REAL PURCHASE - YOUR CARD WILL BE CHARGED' : 
          'This is test mode - no actual charges'
      },
      metadata: {
        traceId,
        timestamp: new Date().toISOString(),
        environment: PRODUCTION_MODE ? 'production' : 'test'
      }
    });

  } catch (error) {
    console.error('❌ Purchase session creation failed:', error);
    
    return Response.json({
      success: false,
      error: 'Purchase session creation failed',
      traceId,
      mode: PRODUCTION_MODE ? 'PRODUCTION' : 'TEST'
    }, { status: 500 });
  }
}

/**
 * GET /api/flights/purchase - Check Purchase Capabilities
 */
export async function GET() {
  return Response.json({
    service: 'AiCan Fly Purchase API',
    status: 'operational',
    mode: PRODUCTION_MODE ? 'PRODUCTION' : 'TEST',
    capabilities: {
      realPurchases: PRODUCTION_MODE,
      testPurchases: true,
      paymentProcessing: PRODUCTION_MODE,
      eTickets: PRODUCTION_MODE,
      refunds: PRODUCTION_MODE
    },
    warning: PRODUCTION_MODE ? 
      'PRODUCTION MODE: Real charges will be processed' : 
      'TEST MODE: No actual charges',
    timestamp: new Date().toISOString()
  });
}