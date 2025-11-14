# Binh Xap Sam REST API - Environment Configuration

## Local Development

Set `VITE_API_BASE_URL` in `.env.local`:

```bash
VITE_API_BASE_URL=http://localhost:8080
```

## Production

Set `VITE_API_BASE_URL` in your deployment platform (Vercel, Netlify, etc.):

```bash
VITE_API_BASE_URL=https://your-api-domain.com
```

## Default

If not set, defaults to `http://localhost:8080` for local development.

