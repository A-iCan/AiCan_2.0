# AIS Upgrade Pack (V5)

This package secures model calls behind a backend, adds a production-grade closed-face Chinese Poker engine (Binh Xập Xám / Capsa Susun), and exposes a secure, rate-limited, and validated API.

The frontend is a decoupled static client.

## Quick Start

### 1. Backend

```bash
cd backend
yarn install
yarn dev
```

The server runs on `http://localhost:8080`.

### 2. Frontend

  * Ensure Tailwind CDN is removed from `index.html`.
  * Ensure `frontend/src/index.css` is imported in `main.tsx` or `index.tsx`.
  * Run `yarn dev` in the `frontend` directory.

### 3. Environment

  * The backend requires a `.env` file with `GEMINI_API_KEY`.
  * In production, this is provided by Google Secret Manager, as defined in `deploy.yml`.
  * Set `ALLOWED_ORIGIN` for Cross-Origin Resource Sharing (CORS).

### 4. Deploy

  * The `.github/workflows/deploy.yml` workflow handles all Continuous Integration/Continuous Deployment via GitHub Actions.

