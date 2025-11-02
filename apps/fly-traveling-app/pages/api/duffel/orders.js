// Next.js API route for Duffel order creation
export default async function handler(req, res) {
  if (req.method !== 'POST') {
    return res.status(405).json({ error: 'Method not allowed' });
  }

  const DUFFEL_API_KEY = process.env.DUFFEL_API_KEY;
  const DUFFEL_ENV = process.env.DUFFEL_ENV || 'test';

  if (!DUFFEL_API_KEY) {
    return res.status(500).json({ error: 'DUFFEL_API_KEY not configured' });
  }

  try {
    const { offer_id, passengers, payment } = req.body;
    
    // Validate required fields
    if (!offer_id || !passengers) {
      return res.status(400).json({ error: 'Missing required fields: offer_id, passengers' });
    }

    // In test mode, return a mock order
    if (DUFFEL_ENV === 'test') {
      const mockOrder = {
        id: `ord_test_${Date.now()}`,
        booking_reference: `TEST${Math.random().toString(36).substring(2, 8).toUpperCase()}`,
        total_amount: "100.00",
        total_currency: "USD",
        created_at: new Date().toISOString(),
        live_mode: false,
        owner: {
          email: passengers[0]?.email || 'test@example.com',
          family_name: passengers[0]?.family_name || 'Nguyen',
          given_name: passengers[0]?.given_name || 'Teano'
        },
        passengers: passengers.map((p, index) => ({
          id: `pas_test_${Date.now()}_${index}`,
          ...p,
          seat_selections: []
        })),
        slices: [{
          id: `sli_test_${Date.now()}`,
          origin: { iata_code: 'SGN', city_name: 'Ho Chi Minh City' },
          destination: { iata_code: 'PDX', city_name: 'Portland' },
          departure_datetime: '2025-09-08T10:00:00Z',
          arrival_datetime: '2025-09-08T18:00:00Z',
          duration: 'PT28H00M',
          segments: [{
            id: `seg_test_${Date.now()}`,
            aircraft: { name: 'Boeing 787-9 Dreamliner' },
            airline: { name: 'Test Airways', iata_code: 'TA' },
            flight_number: 'TA123'
          }]
        }],
        conditions: {
          change_before_departure: null,
          refund_before_departure: null
        },
        environment: 'test'
      };

      return res.status(200).json({
        success: true,
        order: mockOrder,
        meta: {
          environment: DUFFEL_ENV,
          mock: true,
          timestamp: new Date().toISOString(),
          booking_reference: mockOrder.booking_reference
        }
      });
    }

    // Construct Duffel API request for production
    const duffelRequest = {
      selected_offers: [offer_id],
      passengers: passengers.map(passenger => ({
        ...passenger,
        id: undefined // Remove any existing IDs
      })),
      type: 'instant'
    };

    if (payment) {
      duffelRequest.payments = [payment];
    }

    // Call Duffel API
    const duffelUrl = 'https://api.duffel.com/air/orders';

    const response = await fetch(duffelUrl, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${DUFFEL_API_KEY}`,
        'Duffel-Version': 'v2'
      },
      body: JSON.stringify(duffelRequest)
    });

    if (!response.ok) {
      const errorData = await response.text();
      console.error('Duffel Orders API error:', response.status, errorData);
      return res.status(response.status).json({ 
        error: 'Duffel API error', 
        details: errorData,
        status: response.status 
      });
    }

    const data = await response.json();
    
    res.status(200).json({
      success: true,
      order: data.data,
      meta: {
        environment: DUFFEL_ENV,
        timestamp: new Date().toISOString(),
        booking_reference: data.data?.booking_reference
      }
    });

  } catch (error) {
    console.error('Orders API error:', error);
    res.status(500).json({ 
      error: 'Internal server error', 
      message: error.message 
    });
  }
}