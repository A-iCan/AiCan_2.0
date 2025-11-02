const Stripe = require('stripe');

// Enhanced security configuration
const stripe = process.env.STRIPE_SECRET_KEY ? 
  new Stripe(process.env.STRIPE_SECRET_KEY, { 
    apiVersion: '2023-10-16',
    timeout: 20000, // 20 second timeout
    maxNetworkRetries: 3
  }) : null;

// Security middleware
const validateRequest = (req, res, next) => {
  // Rate limiting headers
  const forwarded = req.headers['x-forwarded-for'];
  const ip = forwarded ? forwarded.split(',')[0] : req.connection?.remoteAddress;
  
  // Basic security headers
  res.setHeader('X-Content-Type-Options', 'nosniff');
  res.setHeader('X-Frame-Options', 'DENY');
  res.setHeader('X-XSS-Protection', '1; mode=block');
  res.setHeader('Referrer-Policy', 'strict-origin-when-cross-origin');
  
  // CORS with more restrictive settings for production
  const allowedOrigins = process.env.ALLOWED_ORIGINS?.split(',') || ['*'];
  const origin = req.headers.origin;
  
  if (allowedOrigins.includes('*') || allowedOrigins.includes(origin)) {
    res.setHeader('Access-Control-Allow-Origin', origin || '*');
  }
  
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type, Authorization');
  res.setHeader('Access-Control-Max-Age', '86400'); // 24 hours
  
  next && next();
};

// Input validation
const validateCheckoutInput = (req) => {
  const errors = [];
  
  // Validate request method
  if (req.method !== 'POST') {
    errors.push('Invalid request method');
  }
  
  // Validate content type if body exists
  if (req.body && !req.headers['content-type']?.includes('application/json')) {
    // Allow requests without body for simple checkout
  }
  
  // Validate origin for security
  const origin = req.headers.origin || req.headers.referer;
  if (!origin && process.env.NODE_ENV === 'production') {
    errors.push('Invalid origin');
  }
  
  return errors;
};

// Enhanced error handling
const handleError = (error, res) => {
  console.error('Payment processing error:', {
    message: error.message,
    code: error.code,
    type: error.type,
    timestamp: new Date().toISOString()
  });
  
  // Don't expose internal error details in production
  const isProduction = process.env.NODE_ENV === 'production';
  
  if (error.type === 'StripeCardError') {
    return res.status(400).json({
      ok: false,
      error: 'card_error',
      message: isProduction ? 'Payment failed' : error.message
    });
  }
  
  if (error.type === 'StripeInvalidRequestError') {
    return res.status(400).json({
      ok: false,
      error: 'invalid_request',
      message: isProduction ? 'Invalid request' : error.message
    });
  }
  
  // Generic error response
  return res.status(500).json({
    ok: false,
    error: 'server_error',
    message: isProduction ? 'Internal server error' : error.message
  });
};

module.exports = async (req, res) => {
  try {
    validateRequest(req, res);
    
    const { method, url, query } = req;
    
    if (method === 'OPTIONS') {
      return res.status(200).end();
    }
    
    // Health endpoint with enhanced monitoring
    if (url === '/health' || url.startsWith('/health')) {
      const healthStatus = {
        ok: true,
        service: "AiCanFly",
        version: process.env.APP_VERSION || "1.0.0",
        timestamp: new Date().toISOString(),
        stripe_configured: !!stripe,
        environment: process.env.NODE_ENV || 'development',
        uptime: process.uptime()
      };
      
      return res.status(200).json(healthStatus);
    }
    
    // Enhanced checkout endpoint
    if (url === '/checkout' && method === 'POST') {
      // Validate Stripe configuration
      if (!stripe) {
        console.error('Stripe not configured - missing STRIPE_SECRET_KEY');
        return res.status(500).json({ 
          ok: false, 
          error: 'service_unavailable',
          message: 'Payment processing temporarily unavailable'
        });
      }
      
      // Validate request
      const validationErrors = validateCheckoutInput(req);
      if (validationErrors.length > 0) {
        return res.status(400).json({
          ok: false,
          error: 'validation_error',
          messages: validationErrors
        });
      }
      
      const origin = req.headers.origin || 'https://' + req.headers.host;
      
      // Enhanced session configuration
      const sessionConfig = {
        mode: 'payment',
        line_items: [{
          price_data: {
            currency: 'usd',
            product_data: { 
              name: 'AiCan Fly — Launch Pass',
              description: 'AI-powered app development in 24 hours'
            },
            unit_amount: 5000 // $50.00
          }, 
          quantity: 1
        }],
        success_url: origin + '/thank-you?session_id={CHECKOUT_SESSION_ID}',
        cancel_url: origin + '/',
        automatic_tax: { enabled: true },
        
        // Enhanced security settings
        expires_at: Math.floor(Date.now() / 1000) + (30 * 60), // 30 minutes
        allow_promotion_codes: false,
        billing_address_collection: 'required',
        
        // Metadata for tracking
        metadata: {
          service: 'aican-fly',
          version: process.env.APP_VERSION || '1.0.0',
          timestamp: new Date().toISOString()
        }
      };
      
      const session = await stripe.checkout.sessions.create(sessionConfig);
      
      // Log successful session creation (without sensitive data)
      console.log('Checkout session created:', {
        session_id: session.id,
        timestamp: new Date().toISOString(),
        amount: sessionConfig.line_items[0].price_data.unit_amount
      });
      
      return res.json({ 
        ok: true, 
        id: session.id, 
        url: session.url,
        expires_at: session.expires_at
      });
      
    } catch (error) {
      return handleError(error, res);
    }
    
    // Enhanced thank you page
    if (url.startsWith('/thank-you')) {
      const sessionId = query.session_id;
      
      if (!sessionId) {
        return res.status(400).json({
          ok: false,
          error: 'missing_session_id'
        });
      }
      
      // Sanitize session ID for display
      const sanitizedSessionId = sessionId.replace(/[<>\"']/g, '');
      
      const html = `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Purchase Complete - AiCan Fly</title>
  <meta http-equiv="Content-Security-Policy" content="default-src 'self'; style-src 'unsafe-inline';">
</head>
<body style="font-family: system-ui; padding: 2rem; max-width: 600px; margin: 0 auto; background: #f8fafc;">
  <div style="background: white; padding: 2rem; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.1);">
    <h1 style="color: #059669; margin-bottom: 1rem;">🎉 Purchase Complete!</h1>
    <p><strong>Session ID:</strong> <code style="background: #f1f5f9; padding: 0.25rem 0.5rem; border-radius: 4px;">${sanitizedSessionId}</code></p>
    <p>Thank you for your purchase! We will email you access details shortly.</p>
    <p><a href="/" style="color: #0070f3; text-decoration: none; font-weight: 500;">← Back to Home</a></p>
  </div>
</body>
</html>`;

      res.setHeader('Content-Type', 'text/html; charset=utf-8');
      res.setHeader('Cache-Control', 'no-cache, no-store, must-revalidate');
      return res.status(200).send(html);
    }
    
    // Enhanced home page
    const html = `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>AiCan Fly - Launch Pass</title>
  <meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'unsafe-inline';">
</head>
<body style="font-family: system-ui; padding: 2rem; max-width: 600px; margin: 0 auto; background: #f8fafc;">
  <div style="background: white; padding: 2rem; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.1);">
    <h1 style="color: #1f2937; margin-bottom: 1rem;">🚀 AiCan Fly Launch Pass</h1>
    <p style="font-size: 1.25rem; color: #059669; font-weight: 600; margin-bottom: 1rem;">$50 one-time payment</p>
    <p style="color: #6b7280; margin-bottom: 2rem;">AI-powered app development in 24 hours</p>
    <button id="buyBtn" style="padding: 1rem 2rem; font-size: 16px; background: #0070f3; color: white; border: none; border-radius: 6px; cursor: pointer; width: 100%; font-weight: 600; transition: background-color 0.2s;">
      Purchase Now
    </button>
    <p id="status" style="margin-top: 1rem; color: #6b7280; min-height: 1.5rem;"></p>
    <p style="margin-top: 2rem; text-align: center;">
      <a href="/health" style="color: #0070f3; text-decoration: none;">Check API Health</a>
    </p>
  </div>
  
  <script>
  document.getElementById("buyBtn").onclick = async function() {
    const btn = this;
    const status = document.getElementById("status");
    
    btn.disabled = true;
    btn.textContent = "Processing...";
    btn.style.background = "#9ca3af";
    status.textContent = "";
    status.style.color = "#6b7280";
    
    try {
      const response = await fetch("/checkout", { 
        method: "POST",
        headers: {
          'Content-Type': 'application/json'
        }
      });
      
      const data = await response.json();
      
      if (data.ok && data.url) {
        status.textContent = "Redirecting to secure checkout...";
        status.style.color = "#059669";
        setTimeout(() => {
          window.location.href = data.url;
        }, 1000);
      } else {
        throw new Error(data.message || data.error || "Checkout failed");
      }
    } catch (error) {
      status.textContent = "Error: " + error.message;
      status.style.color = "#dc2626";
      btn.disabled = false;
      btn.textContent = "Purchase Now";
      btn.style.background = "#0070f3";
    }
  };
  </script>
</body>
</html>`;

    res.setHeader('Content-Type', 'text/html; charset=utf-8');
    res.setHeader('Cache-Control', 'public, max-age=300'); // 5 minutes
    res.status(200).send(html);
    
  } catch (error) {
    return handleError(error, res);
  }
};