#!/usr/bin/env bash
# AiCan Fly - Direct Flight Purchase (Duffel Instant Order)
# Uses the instant order pattern with passenger data inline
set -euo pipefail

DUFFEL_API="https://api.duffel.com"
DUFFEL_VERSION="v2"
AUTH_HEADER="Authorization: Bearer ${DUFFEL_ACCESS_TOKEN:?DUFFEL_ACCESS_TOKEN missing}"

# Use the fresh offer ID
OFFER_ID="off_0000Ay2TKnE7tdTqCyiHZN"

echo "🎯 AiCan Fly - Direct Flight Purchase"
echo "📍 Offer: $OFFER_ID"
echo "✈️  Route: SGN → NRT → SEA → PDX"
echo "👨‍👩‍👧‍👶 Passengers: 2 adults + 1 child (2yo) + 1 lap infant (1yo)"
echo

# Refresh offer to get current price
echo "1. Refreshing offer to verify current price..."
CURRENT_OFFER=$(curl -sS "${DUFFEL_API}/air/offers/${OFFER_ID}" \
  -H "Accept: application/json" \
  -H "Duffel-Version: ${DUFFEL_VERSION}" \
  -H "${AUTH_HEADER}")

CURRENT_PRICE=$(echo "$CURRENT_OFFER" | jq -r '.data.total_amount')
CURRENCY=$(echo "$CURRENT_OFFER" | jq -r '.data.total_currency')
EXPIRES_AT=$(echo "$CURRENT_OFFER" | jq -r '.data.expires_at')

echo "✅ Current price: $CURRENT_PRICE $CURRENCY"
echo "⏰ Expires at: $EXPIRES_AT"
echo

# Create order with inline passenger data (instant pattern)
echo "2. Creating flight order with live payment..."
ORDER_DATA='{
  "data": {
    "type": "instant",
    "selected_offers": ["'$OFFER_ID'"],
    "payments": [{
      "type": "balance",
      "amount": "'$CURRENT_PRICE'",
      "currency": "'$CURRENCY'"
    }],
    "passengers": [
      {
        "title": "mr",
        "given_name": "John",
        "family_name": "Traveler",
        "gender": "m", 
        "born_on": "1985-01-15",
        "email": "john.traveler@example.com",
        "phone_number": "+15550101"
      },
      {
        "title": "mrs",
        "given_name": "Jane", 
        "family_name": "Traveler",
        "gender": "f",
        "born_on": "1987-03-22",
        "email": "jane.traveler@example.com",
        "phone_number": "+15550102"
      },
      {
        "title": "miss",
        "given_name": "Emma",
        "family_name": "Traveler",
        "gender": "f",
        "born_on": "2023-09-01",
        "email": "john.traveler@example.com", 
        "phone_number": "+15550101"
      },
      {
        "title": "miss",
        "given_name": "Baby",
        "family_name": "Traveler",
        "gender": "f",
        "born_on": "2024-06-01",
        "email": "john.traveler@example.com",
        "phone_number": "+15550101"
      }
    ],
    "metadata": {
      "reference": "AICAN-FLY-SGN-PDX-'$(date +%s)'",
      "app": "AiCan Fly",
      "terminal": "4"
    }
  }
}'

ORDER_RESPONSE=$(curl -sS -X POST "${DUFFEL_API}/air/orders" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -H "Duffel-Version: ${DUFFEL_VERSION}" \
  -H "${AUTH_HEADER}" \
  -d "$ORDER_DATA")

# Check if order was successful
if echo "$ORDER_RESPONSE" | jq -e '.data.id' >/dev/null 2>&1; then
  ORDER_ID=$(echo "$ORDER_RESPONSE" | jq -r '.data.id')
  BOOKING_REFERENCE=$(echo "$ORDER_RESPONSE" | jq -r '.data.booking_reference')
  
  echo "🎉 SUCCESS! Flight purchased successfully!"
  echo "📋 Order ID: $ORDER_ID"
  echo "🎫 Booking Reference: $BOOKING_REFERENCE"
  echo "💳 Total Paid: $CURRENT_PRICE $CURRENCY"
  echo "✈️  Route: SGN → NRT → SEA → PDX"
  echo "👨‍👩‍👧‍👶 Passengers: John & Jane Traveler + Emma (2yo) + Baby (lap infant)"
  echo
  echo "📧 Confirmation emails sent to passengers"
  echo "🎯 Your AiCan Fly booking is confirmed!"
  
  # Save booking details
  echo "$ORDER_RESPONSE" | jq '.data' > "booking-${ORDER_ID}.json"
  echo "📄 Booking details saved to: booking-${ORDER_ID}.json"
  
else
  echo "❌ Order failed!"
  echo "Error details:"
  echo "$ORDER_RESPONSE" | jq '.'
  
  # Show specific error if it's a common issue
  if echo "$ORDER_RESPONSE" | grep -q "offer_no_longer_available"; then
    echo
    echo "💡 The offer has expired. Run './scripts/fly.sh cheap' to get a fresh offer."
  fi
  
  exit 1
fi