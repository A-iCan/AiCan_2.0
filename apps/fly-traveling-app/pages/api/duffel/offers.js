// Next.js API route for Duffel flight offers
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
    const { slices, passengers, cabin_class, max_connections, limit } = req.body;
    
    // Validate required fields
    if (!slices || !passengers) {
      return res.status(400).json({ error: 'Missing required fields: slices, passengers' });
    }

    // Construct Duffel API request
    const duffelRequest = {
      slices,
      passengers,
      cabin_class: cabin_class || 'economy',
      max_connections: max_connections || 2
    };

    if (limit) {
      duffelRequest.limit = limit;
    }

    // Call Duffel API
    const duffelUrl = DUFFEL_ENV === 'test' 
      ? 'https://api.duffel.com/air/offer_requests'
      : 'https://api.duffel.com/air/offer_requests';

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
      console.error('Duffel API error:', response.status, errorData);
      return res.status(response.status).json({ 
        error: 'Duffel API error', 
        details: errorData,
        status: response.status 
      });
    }

    const data = await response.json();
    
    // Return offers with metadata
    res.status(200).json({
      success: true,
      request_id: data.data?.id,
      offers: data.data?.offers || [],
      meta: {
        environment: DUFFEL_ENV,
        total_offers: data.data?.offers?.length || 0,
        timestamp: new Date().toISOString()
      }
    });

  } catch (error) {
    console.error('Offers API error:', error);
    res.status(500).json({ 
      error: 'Internal server error', 
      message: error.message 
    });
  }
}