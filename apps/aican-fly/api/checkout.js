import Stripe from 'stripe';

const stripe = new Stripe(process.env.STRIPE_SECRET_KEY, { 
  apiVersion: '2023-10-16' 
});

export default async function handler(req, res) {
  if (req.method !== 'POST') {
    return res.status(405).json({ ok: false, error: 'method_not_allowed' });
  }

  try {
    if (!process.env.STRIPE_SECRET_KEY) {
      return res.status(500).json({ ok: false, error: 'stripe_not_configured' });
    }

    const origin = req.headers.origin || `https://${req.headers.host}`;
    
    const session = await stripe.checkout.sessions.create({
      mode: 'payment',
      line_items: [{
        price_data: {
          currency: 'usd',
          product_data: { name: 'AiCan Fly — Launch Pass' },
          unit_amount: 5000
        }, 
        quantity: 1
      }],
      success_url: `${origin}/api/thank-you?session_id={CHECKOUT_SESSION_ID}`,
      cancel_url: `${origin}/`,
      automatic_tax: { enabled: true }
    });
    
    return res.json({ ok: true, id: session.id, url: session.url });
  } catch (err) {
    console.error('Checkout error:', err);
    const code = err?.raw?.code || err?.code || 'checkout_error';
    const msg = err?.raw?.message || err?.message || 'error';
    return res.status(400).json({ ok: false, error: code, message: msg });
  }
}