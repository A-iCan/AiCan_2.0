#!/usr/bin/env bash
set -euo pipefail
CMD="${1:-}"; shift || true
case "$CMD" in
  guard) scripts/runtime_guard.sh ;;
  link)  (cd apps/aican-fly && vercel link --yes --prod) ;;
  envs)  (
    cd apps/aican-fly || exit 1
    [[ -n "${GEMINI_API_KEY:-}" ]] && for e in development preview production; do printf "%s" "$GEMINI_API_KEY" | vercel env add GEMINI_API_KEY "$e"; done
    [[ -n "${DUFFEL_TOKEN:-}" ]] && for e in development preview production; do printf "%s" "$DUFFEL_TOKEN" | vercel env add DUFFEL_TOKEN "$e"; done
    [[ -n "${JWT_SECRET:-}" ]] && for e in development preview production; do printf "%s" "$JWT_SECRET" | vercel env add JWT_SECRET "$e"; done
    vercel env pull .env.local
  ) ;;
  smoke) (
    set -e; PORT=${PORT:-3007}
    curl -fsS http://localhost:$PORT/api/health | jq .
    curl -fsS -X POST http://localhost:$PORT/api/arrivals -H 'content-type: application/json' \
      -d '{"origin":"SGN","destination":"PDX","arriveByLocal":"'"$(date -v+7d +%Y-%m-%dT18:00)"'"}' | jq .
  ) ;;
  deploy) (cd apps/aican-fly && vercel --prod --yes) ;;
  *) echo "Usage: fly {guard|link|envs|smoke|deploy}"; exit 1 ;;
esac
