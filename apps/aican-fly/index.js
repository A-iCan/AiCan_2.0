const Stripe = require('stripe');

// Demo mode check
const DEMO_MODE = process.env.STRIPE_MODE === 'DEMO' || 
  !process.env.STRIPE_SECRET_KEY || 
  process.env.STRIPE_SECRET_KEY.includes('dummy');

const stripe = !DEMO_MODE && process.env.STRIPE_SECRET_KEY ? 
  new Stripe(process.env.STRIPE_SECRET_KEY, { apiVersion: '2023-10-16' }) : null;

module.exports = async (req, res) => {
  const { method, url, query } = req;
  
  // Set CORS headers
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
  
  if (method === 'OPTIONS') {
    return res.status(200).end();
  }
  
  // Health endpoint
  if (url === '/health' || url.startsWith('/health')) {
    return res.status(200).json({ 
      ok: true, 
      service: "AiCanFly", 
      ts: new Date().toISOString() 
    });
  }
  
  // Checkout endpoint
  if (url === '/checkout' && method === 'POST') {
    try {
      const origin = req.headers.origin || 'https://' + req.headers.host;
      
      if (DEMO_MODE) {
        // Demo mode - simulate successful checkout
        const demoSessionId = 'demo_session_' + Date.now();
        const demoUrl = 'https://checkout.stripe.com/demo-session';
        
        console.log('Demo mode: Simulating successful checkout', {
          sessionId: demoSessionId,
          origin: origin
        });
        
        return res.json({ 
          ok: true, 
          id: demoSessionId, 
          url: origin + '/thank-you?session_id=' + demoSessionId,
          demo: true 
        });
      }

      if (!stripe) {
        return res.status(500).json({ 
          ok: false, 
          error: 'stripe_not_configured',
          message: 'Stripe is not properly configured. Check STRIPE_SECRET_KEY environment variable.'
        });
      }
      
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
        success_url: origin + '/thank-you?session_id={CHECKOUT_SESSION_ID}',
        cancel_url: origin + '/',
        automatic_tax: { enabled: true }
      });
      
      return res.json({ ok: true, id: session.id, url: session.url });
    } catch (err) {
      console.error('Checkout error details:', {
        message: err.message,
        type: err.type,
        code: err.code,
        raw: err.raw,
        stack: err.stack,
        stripeConfigured: !!stripe,
        environment: process.env.NODE_ENV
      });
      const code = err?.raw?.code || err?.code || 'checkout_error';
      const msg = err?.raw?.message || err?.message || err.message || 'error';
      return res.status(400).json({ 
        ok: false, 
        error: code, 
        message: msg,
        debug: {
          stripeConfigured: !!stripe,
          environment: process.env.NODE_ENV || 'development'
        }
      });
    }
  }
  
  // Thank you endpoint
  if (url.startsWith('/thank-you')) {
    const sessionId = (query && query.session_id) || 'N/A';
    const html = '<!DOCTYPE html>' +
'<html><head><title>Purchase Complete - AiCan Fly</title></head>' +
'<body style="font-family: system-ui; padding: 2rem; max-width: 500px; margin: 0 auto;">' +
'<h1>🎉 Purchase Complete!</h1>' +
'<p><strong>Session ID:</strong> ' + sessionId + '</p>' +
'<p>Thank you for your purchase! We will email you access details shortly.</p>' +
'<p><a href="/" style="color: #0070f3; text-decoration: none;">← Back to Home</a></p>' +
'</body></html>';

    res.setHeader('Content-Type', 'text/html');
    return res.status(200).send(html);
  }
  
  // Flight search API
  if (url.startsWith('/api/flights/search') && method === 'POST') {
    try {
      let body = '';
      if (req.body) {
        body = req.body;
      } else {
        // Read body for POST requests
        for await (const chunk of req) {
          body += chunk.toString();
        }
        body = JSON.parse(body || '{}');
      }
      
      const { origin, destination, date, depart_after, arrive_by, provider } = body;
      
      if (!origin || !destination || !date) {
        return res.status(400).json({ error: 'missing required fields: origin, destination, date' });
      }
      
      const q = {
        origin: origin.toUpperCase(),
        destination: destination.toUpperCase(), 
        date: date,
        filters: { depart_after, arrive_by },
        provider: provider || 'DUFFEL'
      };
      
      // For now return demo response - this is where flight search integration would go
      return res.json({
        ok: true,
        query: q,
        flights: [
          {
            id: 'demo_flight_1',
            origin: q.origin,
            destination: q.destination,
            depart_time: '09:30',
            arrive_time: '11:45',
            price: 299,
            airline: 'Demo Airlines',
            duration: '2h 15m',
            provider: q.provider
          }
        ],
        note: 'Demo response - integrate with ' + q.provider + ' API for live data'
      });
    } catch (err) {
      return res.status(400).json({ error: 'Invalid request body', details: err.message });
    }
  }
  
  // Home page (default)
  const html = '<!DOCTYPE html>' +
'<html><head><title>AiCan Fly - Buy Now</title></head>' +
'<body style="font-family: system-ui; padding: 2rem; max-width: 500px; margin: 0 auto;">' +
'<h1>AiCan Fly Launch Pass</h1>' +
'<p>$50 one-time payment</p>' +
'<button id="buyBtn" style="padding: 0.8rem 1.2rem; font-size: 16px; background: #0070f3; color: white; border: none; border-radius: 4px; cursor: pointer; width: 100%;">' +
'  Purchase Now' +
'</button>' +
'<p id="status" style="margin-top: 1rem; color: #666;"></p>' +
'<p style="margin-top: 2rem;"><a href="/health" style="color: #0070f3;">Check API Health</a></p>' +
'<script>' +
'document.getElementById("buyBtn").onclick = async function() {' +
'  const btn = this;' +
'  const status = document.getElementById("status");' +
'  btn.disabled = true;' +
'  btn.textContent = "Processing...";' +
'  btn.style.background = "#ccc";' +
'  status.textContent = "";' +
'  ' +
'  try {' +
'    const response = await fetch("/checkout", { method: "POST" });' +
'    const data = await response.json();' +
'    ' +
'    if (data.ok && data.url) {' +
'      status.textContent = "Redirecting to Stripe...";' +
'      window.location.href = data.url;' +
'    } else {' +
'      throw new Error(data.error || "Checkout failed");' +
'    }' +
'  } catch (error) {' +
'    status.textContent = "Error: " + error.message;' +
'    status.style.color = "#e00";' +
'    btn.disabled = false;' +
'    btn.textContent = "Purchase Now";' +
'    btn.style.background = "#0070f3";' +
'  }' +
'};' +
'</script>' +
'</body></html>';

  res.setHeader('Content-Type', 'text/html');
  res.status(200).send(html);
}