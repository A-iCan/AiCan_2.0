// Next.js API route for Duffel payment intents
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
    const { currency, amount } = req.body;
    
    // Validate required fields
    if (!currency || !amount) {
      return res.status(400).json({ error: 'Missing required fields: currency, amount' });
    }

    // In test mode, return a mock payment intent
    if (DUFFEL_ENV === 'test') {
      const mockPaymentIntent = {
        id: `pi_test_${Date.now()}`,
        amount: parseFloat(amount),
        currency: currency.toUpperCase(),
        status: 'requires_payment_method',
        client_secret: `pi_test_${Date.now()}_secret_test`,
        created: new Date().toISOString(),
        environment: 'test'
      };

      return res.status(200).json({
        success: true,
        payment_intent: mockPaymentIntent,
        meta: {
          environment: DUFFEL_ENV,
          mock: true,
          timestamp: new Date().toISOString()
        }
      });
    }

    // Construct Duffel API request for production
    const duffelRequest = {
      currency: currency.toUpperCase(),
      amount: Math.round(parseFloat(amount) * 100) // Convert to cents
    };

    // Call Duffel API
    const duffelUrl = 'https://api.duffel.com/payments/payment_intents';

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
      console.error('Duffel Payment Intent API error:', response.status, errorData);
      return res.status(response.status).json({ 
        error: 'Duffel API error', 
        details: errorData,
        status: response.status 
      });
    }

    const data = await response.json();
    
    res.status(200).json({
      success: true,
      payment_intent: data.data,
      meta: {
        environment: DUFFEL_ENV,
        timestamp: new Date().toISOString()
      }
    });

  } catch (error) {
    console.error('Payment Intents API error:', error);
    res.status(500).json({ 
      error: 'Internal server error', 
      message: error.message 
    });
  }
}