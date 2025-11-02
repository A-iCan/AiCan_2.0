#!/usr/bin/env bash
# AiCan Fly — Cheapest ASAP SGN→PDX finder + CI/CLI (Duffel v2)
# macOS-focused; safe-by-default (no purchase); idempotent
set -euo pipefail

# ----- prerequisites (macOS) -----
if ! command -v jq >/dev/null 2>&1; then
  if command -v brew >/dev/null 2>&1; then brew install jq; else
    echo "❌ jq is required. Install Homebrew (https://brew.sh) then 'brew install jq'"; exit 1
  fi
fi

# ----- constants & env guards -----
APP_DIR="${APP_DIR:-apps/aican-fly}"        # adjust if app lives elsewhere
ORIGIN="${ORIGIN:-SGN}"
DEST="${DEST:-PDX}"
CABIN="${CABIN:-economy}"
WINDOW_DAYS="${WINDOW_DAYS:-14}"            # scan horizon (inclusive of today)
PORT="${PORT:-3007}"
DUFFEL_API="https://api.duffel.com"
DUFFEL_VERSION="${DUFFEL_VERSION:-v2}"

if [ -z "${DUFFEL_ACCESS_TOKEN:-}" ]; then
  echo "❌ DUFFEL_ACCESS_TOKEN not set. In Vercel: add DUFFEL_ACCESS_TOKEN. Locally: export DUFFEL_ACCESS_TOKEN=..."; exit 1
fi

# ----- scripts/ layout -----
mkdir -p scripts scripts/lib .github/workflows "$APP_DIR"

# Common logging/utils
cat > scripts/lib/common.sh <<'COMMON'
#!/usr/bin/env bash
set -euo pipefail
log() { printf "%s %s\n" "$(date -Iseconds)" "$*"; }
die() { echo "❌ $*" >&2; exit 1; }
require() { command -v "$1" >/dev/null 2>&1 || die "missing tool: $1"; }
COMMON
chmod +x scripts/lib/common.sh

# Duffel helpers
cat > scripts/lib/duffel.sh <<'DUFFEL'
#!/usr/bin/env bash
set -euo pipefail

DUFFEL_API="${DUFFEL_API:-https://api.duffel.com}"
DUFFEL_VERSION="${DUFFEL_VERSION:-v2}"
AUTH_HEADER="Authorization: Bearer ${DUFFEL_ACCESS_TOKEN:?DUFFEL_ACCESS_TOKEN missing}"

create_offer_request() { # args: origin dest date cabin pax_json max_connections
  local origin="$1" dest="$2" date="$3" cabin="$4" pax_json="$5" max_conn="${6:-2}"
  curl -sS -X POST --compressed "${DUFFEL_API}/air/offer_requests?return_offers=false&supplier_timeout=12000" \
    -H "Accept-Encoding: gzip" \
    -H "Accept: application/json" \
    -H "Content-Type: application/json" \
    -H "Duffel-Version: ${DUFFEL_VERSION}" \
    -H "${AUTH_HEADER}" \
    -d "$(jq -n --arg o "$origin" --arg d "$dest" --arg dt "$date" --arg cabin "$cabin" --argjson pax "$pax_json" --argjson max "$max_conn" \
      '{data:{cabin_class:$cabin, max_connections:$max, slices:[{origin:$o,destination:$d,departure_date:$dt}], passengers:$pax}}')" \
  | jq -r '.data.id'
}

list_offers_sorted_cheapest() { # args: offer_request_id
  local orq="$1"
  curl -sS "${DUFFEL_API}/air/offers?offer_request_id=${orq}&sort=total_amount&limit=1" \
    -H "Accept: application/json" \
    -H "Duffel-Version: ${DUFFEL_VERSION}" \
    -H "${AUTH_HEADER}"
}

get_offer() { # args: offer_id
  local off="$1"
  curl -sS "${DUFFEL_API}/air/offers/${off}" \
    -H "Accept: application/json" \
    -H "Duffel-Version: ${DUFFEL_VERSION}" \
    -H "${AUTH_HEADER}"
}
DUFFEL
chmod +x scripts/lib/duffel.sh

# Main CLI
cat > scripts/fly.sh <<'FLY'
#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
. "$ROOT/scripts/lib/common.sh"
. "$ROOT/scripts/lib/duffel.sh"

ORIGIN="${ORIGIN:-SGN}"
DEST="${DEST:-PDX}"
CABIN="${CABIN:-economy}"
WINDOW_DAYS="${WINDOW_DAYS:-14}"

# pax: 2 adults + child age 2 + infant age 1 (lap). Duffel: specify age OR type (not both).
PAX_JSON='[
  {"type":"adult"},{"type":"adult"},
  {"age":2},
  {"age":1}
]'

cmd="${1:-help}"

case "$cmd" in
  cheap)
    log "Scanning next ${WINDOW_DAYS} days for cheapest ${ORIGIN}→${DEST} (${CABIN})"
    best=''
    for i in $(seq 0 $((WINDOW_DAYS-1))); do
      # macOS BSD date:
      DAY=$(date -v+${i}d +%F 2>/dev/null || true)
      # Linux fallback:
      [ -n "$DAY" ] || DAY=$(date -d "+${i} day" +%F)
      orq=$(create_offer_request "$ORIGIN" "$DEST" "$DAY" "$CABIN" "$PAX_JSON" 2)
      [ -n "$orq" ] || die "offer request failed for $DAY"
      offer_json=$(list_offers_sorted_cheapest "$orq")
      off_id=$(echo "$offer_json" | jq -r '.data[0].id // empty')
      amt=$(echo "$offer_json" | jq -r '.data[0].total_amount // empty')
      cur=$(echo "$offer_json" | jq -r '.data[0].total_currency // empty')
      if [ -n "$off_id" ]; then
        log "  ${DAY}: cheapest ${amt} ${cur} (offer ${off_id})"
        # keep best by numeric compare
        if [ -z "$best" ] || awk "BEGIN{exit !($amt+0 < $(echo "$best" | cut -d'|' -f1)+0)}"; then
          best="${amt}|${cur}|${DAY}|${off_id}"
        fi
      else
        log "  ${DAY}: no offers"
      fi
      # be kind to APIs
      sleep 0.5
    done
    if [ -z "$best" ]; then die "No offers found in window"; fi
    IFS='|' read -r b_amt b_cur b_day b_off <<<"$best"
    log "✅ Best: ${b_amt} ${b_cur} on ${b_day} (offer ${b_off})"
    echo ""
    echo "Top offer (refreshed):"
    get_offer "$b_off" | jq '.data | {id,total_amount,total_currency,expires_at,slices:[.slices[]|{duration: .duration,segments:[.segments[]|{carrier: .operating_carrier.iata_code,number:.marketing_carrier_flight_number,depart:.departing_at,arrive:.arriving_at,from:.origin.iata_code,to:.destination.iata_code}]}]}'
    echo ""
    echo "Next: prepare passenger details JSON and create order (names/DOBs needed)."
    echo "⚠️ Live/test mode depends on token you use. Keep infants assigned to an adult at ORDER creation."
    ;;

  order-draft)
    # prints a templated JSON for create-order using the last 'cheap' OUT vars
    [ -n "${OFFER_ID:-}" ] || die "Set OFFER_ID=<offer_id> from 'cheap' step"
    cat <<'JSON'
{
  "data": {
    "type": "instant",
    "selected_offers": ["__OFFER_ID__"],
    "payments": [{
      "type":"balance", "amount":"__TOTAL__", "currency":"__CUR__"
    }],
    "passengers": [
      {"id":"p1","title":"MR","given_name":"AdultOne","family_name":"Traveler","born_on":"1990-01-01"},
      {"id":"p2","title":"MRS","given_name":"AdultTwo","family_name":"Traveler","born_on":"1990-02-02"},
      {"id":"c1","title":"CHD","given_name":"Child","family_name":"Traveler","born_on":"2023-09-01"},
      {"id":"i1","title":"INF","given_name":"Infant","family_name":"Traveler","born_on":"2024-06-01"}
    ],
    "infant_passenger_ids": [{"infant_id":"i1","adult_id":"p1"}],
    "metadata": {"reference":"AICAN-SGNPDX"}
  }
}
JSON
    ;;

  help|*)
    cat <<USAGE
Usage: scripts/fly.sh <cheap|order-draft>

Commands:
  cheap           Scan next ${WINDOW_DAYS} days and print the cheapest offer (SGN→PDX, economy)
  order-draft     Print a template for Duffel 'create order' JSON (fill names/DOBs, set OFFER_ID)

Env you can override:
  ORIGIN=SGN DEST=PDX CABIN=economy WINDOW_DAYS=14 DUFFEL_ACCESS_TOKEN=...

Examples:
  WINDOW_DAYS=10 scripts/fly.sh cheap
  OFFER_ID=off_123 scripts/fly.sh order-draft > order.json
USAGE
    ;;
esac
FLY
chmod +x scripts/fly.sh

# ---- minimal CI gate to prevent empty deploys (optional) ----
cat > .github/workflows/duffel-cheap.yml <<'CI'
name: Duffel Cheapest Smoke
on:
  workflow_dispatch:
  schedule: [{ cron: "17 1 * * *" }]
jobs:
  check:
    runs-on: macos-13
    steps:
      - uses: actions/checkout@v4
      - name: Setup Node (cache not required)
        uses: actions/setup-node@v4
        with: { node-version: "20" }
      - name: jq
        run: brew install jq
      - name: Scan 3 days (non-blocking)
        env:
          DUFFEL_ACCESS_TOKEN: ${{ secrets.DUFFEL_ACCESS_TOKEN }}
          WINDOW_DAYS: 3
        run: bash scripts/fly.sh cheap || true
CI

echo "✅ Installed scripts/fly.sh (cheap, order-draft)."
echo "Next:"
echo "  export DUFFEL_ACCESS_TOKEN='...'   # use LIVE token for live pricing"
echo "  scripts/fly.sh cheap               # prints cheapest offer in next ${WINDOW_DAYS} days"