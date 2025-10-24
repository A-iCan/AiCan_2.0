/**
 * License Verification Serverless Function
 * 
 * Vercel Serverless Function for validating license keys
 * Endpoint: /api/verify-license
 * 
 * Supported Methods:
 * - POST: Verify license key
 * - GET: Return 405 Method Not Allowed (endpoint exists but GET not supported)
 * 
 * Expected Response Codes:
 * - 200: Valid license
 * - 400: Bad Request (missing or invalid parameters)
 * - 401: Unauthorized (invalid license key)
 * - 405: Method Not Allowed (for unsupported HTTP methods)
 * - 500: Internal Server Error
 */

// CORS headers for API access
const CORS_HEADERS = {
  'Access-Control-Allow-Credentials': 'true',
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'POST, OPTIONS',
  'Access-Control-Allow-Headers': 'X-CSRF-Token, X-Requested-With, Accept, Accept-Version, Content-Length, Content-MD5, Content-Type, Date, X-Api-Version, Authorization',
  'Content-Type': 'application/json',
};

/**
 * Main handler function for Vercel serverless deployment
 * @param {Request} req - Vercel request object
 * @param {Response} res - Vercel response object
 */
module.exports = async (req, res) => {
  const { method } = req;

  // Handle CORS preflight
  if (method === 'OPTIONS') {
    return res.status(200).setHeader('Access-Control-Allow-Methods', 'POST, OPTIONS').end();
  }

  // Only allow POST method for license verification
  if (method !== 'POST') {
    return res.status(405).json({
      success: false,
      error: 'Method Not Allowed',
      message: 'This endpoint only accepts POST requests',
      allowedMethods: ['POST', 'OPTIONS'],
    });
  }

  try {
    // Parse request body
    const body = req.body;

    // Validate required fields
    if (!body || typeof body !== 'object') {
      return res.status(400).json({
        success: false,
        error: 'Bad Request',
        message: 'Request body must be a valid JSON object',
      });
    }

    const { licenseKey, productId, userId } = body;

    // Validate license key presence
    if (!licenseKey || typeof licenseKey !== 'string' || licenseKey.trim() === '') {
      return res.status(400).json({
        success: false,
        error: 'Bad Request',
        message: 'Missing or invalid licenseKey parameter',
        required: ['licenseKey'],
        optional: ['productId', 'userId'],
      });
    }

    // Perform license verification
    const verificationResult = await verifyLicense(licenseKey, productId, userId);

    if (!verificationResult.valid) {
      return res.status(401).json({
        success: false,
        error: 'Unauthorized',
        message: 'Invalid or expired license key',
        details: verificationResult.reason,
      });
    }

    // Return successful verification
    return res.status(200).json({
      success: true,
      message: 'License verified successfully',
      data: {
        licenseKey: maskLicenseKey(licenseKey),
        valid: true,
        expiresAt: verificationResult.expiresAt,
        features: verificationResult.features,
        productId: verificationResult.productId,
      },
    });

  } catch (error) {
    console.error('License verification error:', error);
    return res.status(500).json({
      success: false,
      error: 'Internal Server Error',
      message: 'An error occurred while verifying the license',
    });
  }
};

/**
 * Verify license key against database or validation service
 * @param {string} licenseKey - The license key to verify
 * @param {string} productId - Optional product ID
 * @param {string} userId - Optional user ID
 * @returns {Promise<Object>} Verification result
 */
async function verifyLicense(licenseKey, productId, userId) {
  // TODO: Implement actual license verification logic
  // This could involve:
  // - Database lookup
  // - External API call to license service
  // - Cryptographic signature verification
  // - Expiration date checking
  
  // For now, implementing a mock verification for deployment
  // In production, replace this with actual verification logic
  
  const licenseKeyPattern = /^[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}$/;
  
  // Basic format validation
  if (!licenseKeyPattern.test(licenseKey)) {
    return {
      valid: false,
      reason: 'Invalid license key format',
    };
  }

  // Mock verification - replace with actual logic
  // For demo purposes, accept any properly formatted key that starts with 'AICA'
  if (licenseKey.startsWith('AICA')) {
    return {
      valid: true,
      expiresAt: new Date(Date.now() + 365 * 24 * 60 * 60 * 1000).toISOString(),
      features: ['karaoke_processing', 'vietnamese_correction', 'audio_isolation'],
      productId: productId || 'aican-pro',
    };
  }

  return {
    valid: false,
    reason: 'License key not found or invalid',
  };
}

/**
 * Mask license key for security (show only first 4 and last 4 characters)
 * @param {string} licenseKey - Full license key
 * @returns {string} Masked license key
 */
function maskLicenseKey(licenseKey) {
  if (!licenseKey || licenseKey.length < 8) {
    return '****-****-****-****';
  }
  
  const parts = licenseKey.split('-');
  if (parts.length === 4) {
    return `${parts[0]}-****-****-${parts[3]}`;
  }
  
  return licenseKey.substring(0, 4) + '*'.repeat(licenseKey.length - 8) + licenseKey.substring(licenseKey.length - 4);
}
