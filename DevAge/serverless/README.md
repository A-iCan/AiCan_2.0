# BSX API - Serverless Deployment

Production-ready serverless API for Binh Xap Xam (Vietnamese Poker) game engine.

## Deployment

**Production URL**: https://binh-xap-sam.vercel.app

## API Endpoints

### Health Check
```bash
GET /api/bsx/health
```

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2025-11-12T12:00:00.000Z",
  "service": "bsx-api",
  "version": "1.0.0"
}
```

### Random Hand Generation
```bash
GET /api/bsx/random-hand
```

**Response:**
```json
{
  "cards": ["AH", "KS", "QD", ..., "2C"],
  "count": 13
}
```

### Hand Analysis
```bash
POST /api/bsx/analyze
Content-Type: application/json

{
  "cards": ["AH", "KH", "QH", "JH", "TH", "9H", "8H", "7H", "6H", "5H", "4H", "3H", "2H"],
  "beam": {
    "backTopK": 80,
    "middleTopK": 80
  }
}
```

### Score Arrangement
```bash
POST /api/bsx/score
Content-Type: application/json

{
  "mine": {
    "back": [...],
    "middle": [...],
    "front": [...]
  },
  "opp": {
    "back": [...],
    "middle": [...],
    "front": [...]
  },
  "profile": "default"
}
```

### Expected Value Estimation
```bash
POST /api/bsx/ev
Content-Type: application/json

{
  "mine": {
    "back": [...],
    "middle": [...],
    "front": [...]
  },
  "samples": 1000,
  "profile": "default"
}
```

## Local Development

```bash
# Install dependencies
cd DevAge/serverless
npm install

# Run locally with Vercel CLI
vercel dev
```

## Deployment to Vercel

```bash
# Deploy to production
vercel --prod
```

## CI/CD

Automatic deployment via GitHub Actions on push to main:
- `.github/workflows/bsx-production-deploy.yml`

## Architecture

- **Engine**: `/DevAge/packages/engine` - Core game logic (TypeScript)
- **API**: `/DevAge/serverless/api/bsx/` - Serverless function wrappers
- **Config**: `/DevAge/serverless/vercel.json` - Vercel routing configuration

## Environment Variables

None required for basic functionality. Optional:
- `ALLOWED_ORIGINS` - CORS allowed origins (comma-separated)
- `GEMINI_API_KEY` - For AI explanation features

## Testing

```bash
# Run engine tests
cd DevAge/packages/engine
npm test

# Test production endpoints
curl https://binh-xap-sam.vercel.app/api/bsx/health
```

## Support

Issues tracked at: https://github.com/A-iCan/AiCan_2.0/issues
