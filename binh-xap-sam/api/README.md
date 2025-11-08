# Binh Xap Sam REST API - Environment Configuration

## Local Development

Set `VITE_API_BASE_URL` in `.env.local`:

```bash
VITE_API_BASE_URL=http://localhost:3001
```

## Production

Set `VITE_API_BASE_URL` in your deployment platform (Vercel, Netlify, etc.):

```bash
VITE_API_BASE_URL=https://your-api-domain.com
```

## Default

If not set, defaults to `http://localhost:3001` for local development and the current origin in production.

