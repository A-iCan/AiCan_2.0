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
