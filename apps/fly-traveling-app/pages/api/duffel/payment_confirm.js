// Next.js API route for Duffel payment confirmation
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
    const { payment_intent_id, payment_method } = req.body;
    
    // Validate required fields
    if (!payment_intent_id) {
      return res.status(400).json({ error: 'Missing required field: payment_intent_id' });
    }

    // In test mode, return a mock confirmation
    if (DUFFEL_ENV === 'test') {
      const mockConfirmation = {
        id: payment_intent_id,
        status: 'succeeded',
        amount: 10000, // $100.00 in cents
        currency: 'USD',
        confirmed_at: new Date().toISOString(),
        payment_method: payment_method || {
          id: `pm_test_${Date.now()}`,
          type: 'card',
          card: {
            brand: 'visa',
            last4: '4242',
            exp_month: 12,
            exp_year: 2025
          }
        },
        environment: 'test'
      };

      return res.status(200).json({
        success: true,
        payment: mockConfirmation,
        meta: {
          environment: DUFFEL_ENV,
          mock: true,
          timestamp: new Date().toISOString()
        }
      });
    }

    // Construct Duffel API request for production
    const duffelRequest = {
      payment_method: payment_method || {
        type: 'balance' // Use balance for test payments
      }
    };

    // Call Duffel API
    const duffelUrl = `https://api.duffel.com/payments/payment_intents/${payment_intent_id}/confirm`;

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
      console.error('Duffel Payment Confirm API error:', response.status, errorData);
      return res.status(response.status).json({ 
        error: 'Duffel API error', 
        details: errorData,
        status: response.status 
      });
    }

    const data = await response.json();
    
    res.status(200).json({
      success: true,
      payment: data.data,
      meta: {
        environment: DUFFEL_ENV,
        timestamp: new Date().toISOString()
      }
    });

  } catch (error) {
    console.error('Payment Confirm API error:', error);
    res.status(500).json({ 
      error: 'Internal server error', 
      message: error.message 
    });
  }
}