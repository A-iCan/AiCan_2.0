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
