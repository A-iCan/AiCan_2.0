/**
 * License Verification Endpoint for Chrome Extension
 * Verifies Gumroad license keys for paid extension features
 *
 * POST /api/verify-license
 * Body: { "license_key": "xxxxx-xxxxx-xxxxx-xxxxx" }
 */

export default async function handler(req, res) {
  // Set CORS headers for Chrome extension
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');

  // Handle preflight requests
  if (req.method === 'OPTIONS') {
    res.status(200).end();
    return;
  }

  // Only allow POST requests
  if (req.method !== 'POST') {
    res.status(405).json({
      valid: false,
      error: 'Method not allowed - use POST'
    });
    return;
  }

  // Extract license key from request body
  const { license_key } = req.body;

  if (!license_key) {
    res.status(400).json({
      valid: false,
      error: 'Missing license_key in request body'
    });
    return;
  }

  // Validate license key format (basic check)
  if (typeof license_key !== 'string' || license_key.length < 10) {
    res.status(400).json({
      valid: false,
      error: 'Invalid license_key format'
    });
    return;
  }

  try {
    // Verify license with Gumroad API
    const gumroadProductId = process.env.GUMROAD_PRODUCT_ID;

    if (!gumroadProductId) {
      console.error('GUMROAD_PRODUCT_ID not configured');
      res.status(500).json({
        valid: false,
        error: 'License verification service not configured'
      });
      return;
    }

    // Call Gumroad license verification API
    const gumroadResponse = await fetch(
      'https://api.gumroad.com/v2/licenses/verify',
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded',
        },
        body: new URLSearchParams({
          product_id: gumroadProductId,
          license_key: license_key,
        }),
      }
    );

    const gumroadData = await gumroadResponse.json();

    if (gumroadData.success) {
      // License is valid
      res.status(200).json({
        valid: true,
        license: {
          key: license_key,
          product_id: gumroadData.purchase.product_id,
          email: gumroadData.purchase.email,
          sale_id: gumroadData.purchase.sale_id,
          sale_timestamp: gumroadData.purchase.sale_timestamp,
          variants: gumroadData.purchase.variants,
        },
        message: 'License verified successfully',
      });
    } else {
      // License is invalid or expired
      res.status(403).json({
        valid: false,
        error: 'Invalid or expired license key',
        message: gumroadData.message || 'License verification failed',
      });
    }
  } catch (error) {
    console.error('License verification error:', error);
    res.status(500).json({
      valid: false,
      error: 'License verification service temporarily unavailable',
      message: error.message,
    });
  }
}
