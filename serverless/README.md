# Serverless Functions

This directory contains Vercel serverless functions for the AiCan platform.

## Structure

```
serverless/
└── api/
    └── verify-license.js  # License verification endpoint
```

## Endpoints

### `/api/verify-license`

Validates license keys for AiCan products.

**Method:** POST  
**Content-Type:** application/json

**Request Body:**
```json
{
  "licenseKey": "AICA-1234-5678-9012",
  "productId": "aican-pro",
  "userId": "optional-user-id"
}
```

**Response Codes:**
- `200` - Valid license
- `400` - Bad request (missing/invalid parameters)
- `401` - Unauthorized (invalid license key)
- `405` - Method not allowed (non-POST requests)
- `500` - Internal server error

**Success Response (200):**
```json
{
  "success": true,
  "message": "License verified successfully",
  "data": {
    "licenseKey": "AICA-****-****-9012",
    "valid": true,
    "expiresAt": "2026-10-24T...",
    "features": ["karaoke_processing", "vietnamese_correction", "audio_isolation"],
    "productId": "aican-pro"
  }
}
```

**Error Response (400):**
```json
{
  "success": false,
  "error": "Bad Request",
  "message": "Missing or invalid licenseKey parameter",
  "required": ["licenseKey"],
  "optional": ["productId", "userId"]
}
```

**Error Response (401):**
```json
{
  "success": false,
  "error": "Unauthorized",
  "message": "Invalid or expired license key",
  "details": "Invalid license key format"
}
```

**Error Response (405):**
```json
{
  "success": false,
  "error": "Method Not Allowed",
  "message": "This endpoint only accepts POST requests",
  "allowedMethods": ["POST", "OPTIONS"]
}
```

## Testing

Use the provided verification script:

```bash
# Test deployed endpoint
./verify-deployment.sh https://devage-api.vercel.app

# Test custom endpoint
./verify-deployment.sh https://your-custom-domain.vercel.app
```

Or test manually with curl:

```bash
# Valid license test
curl -X POST https://devage-api.vercel.app/api/verify-license \
  -H "Content-Type: application/json" \
  -d '{"licenseKey": "AICA-1234-5678-9012"}'

# Invalid method test (should return 405)
curl -X GET https://devage-api.vercel.app/api/verify-license
```

## Development

### Local Testing

You can test the function locally using Vercel CLI:

```bash
# Install Vercel CLI
npm install -g vercel

# Run locally
vercel dev

# Test local endpoint
curl -X POST http://localhost:3000/api/verify-license \
  -H "Content-Type: application/json" \
  -d '{"licenseKey": "AICA-1234-5678-9012"}'
```

### Deployment

The function is automatically deployed via Vercel when changes are pushed to the repository.

Manual deployment:

```bash
# Deploy to preview
vercel

# Deploy to production
vercel --prod
```

## Configuration

The function uses the `vercel.json` configuration in the project root for:
- Routing `/api/*` to `/serverless/api/*.js`
- CORS headers
- Build settings

## Security Notes

⚠️ **Current Implementation**: The function uses a mock verification system for demonstration purposes.

**For Production Use:**
1. Implement real license database lookup
2. Add encryption for license keys
3. Implement rate limiting
4. Add request signing/authentication
5. Set up monitoring and alerting
6. Configure environment variables for sensitive data

## Environment Variables

For production deployment, configure these in Vercel dashboard:

```bash
# Database
DATABASE_URL=postgresql://...

# License Service (if using external API)
LICENSE_API_URL=https://...
LICENSE_API_KEY=...

# Encryption
LICENSE_ENCRYPTION_KEY=...
```

## Monitoring

Monitor the function in Vercel dashboard:
- Function invocations
- Error rates
- Response times
- Log outputs

## Support

For issues or questions about the license verification endpoint:
1. Check the logs in Vercel dashboard
2. Run the verification script to test connectivity
3. Review the deployment guide in `GITHUB_COPILOT_DEPLOY_PROMPT.md`
