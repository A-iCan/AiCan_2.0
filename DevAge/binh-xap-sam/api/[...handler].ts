import { VercelRequest, VercelResponse } from '@vercel/node';

/**
 * Vercel Serverless Function Handler
 * Routes all /api/* requests to the Node.js Express server
 *
 * This handler manages:
 * - URL routing from Vercel to Express app
 * - Environment variable injection
 * - CORS header propagation
 * - Error handling with proper HTTP status codes
 */

// Import the compiled Express app
import app from '@bxz/api';

/**
 * Main request handler for all /api/* routes
 *
 * Vercel uses catch-all routes ([...handler].ts) to handle dynamic paths.
 * This function converts Vercel's request/response format to Express format.
 */
export default async (req: VercelRequest, res: VercelResponse) => {
  try {
    // Ensure environment variables are set
    process.env.NODE_ENV = process.env.NODE_ENV || 'production';
    process.env.PORT = process.env.PORT || '3000';

    // Inject CORS origin from Vercel environment
    const deploymentUrl = process.env.VERCEL_URL || 'localhost:3000';
    const allowedOrigin = process.env.ALLOWED_ORIGINS || `https://${deploymentUrl}`;
    process.env.ALLOWED_ORIGINS = allowedOrigin;

    // Set required Gemini API key from environment
    if (!process.env.GEMINI_API_KEY) {
      // Gemini is optional; endpoints will return fallback responses
      console.warn('GEMINI_API_KEY not set - /explain endpoint will return fallback responses');
    }

    // Call the Express app with Vercel request/response
    // Vercel automatically adapts the request/response objects to Express format
    await app(req, res);
  } catch (error) {
    // Comprehensive error handling
    const errorMessage = error instanceof Error ? error.message : String(error || 'Unknown error');
    console.error('Vercel API Handler Error:', {
      message: errorMessage,
      path: req.url,
      method: req.method,
      timestamp: new Date().toISOString()
    });

    // Return proper HTTP status and error response
    res.status(500).json({
      error: 'INTERNAL_ERROR',
      message: 'API request failed',
      path: req.url
    });
  }
};
