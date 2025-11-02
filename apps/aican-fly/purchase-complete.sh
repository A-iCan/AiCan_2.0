#!/usr/bin/env bash
# AiCan Fly - Complete Live Flight Purchase Flow
# Creates passengers first, then purchases the flight
set -euo pipefail

DUFFEL_API="https://api.duffel.com"
DUFFEL_VERSION="v2"
AUTH_HEADER="Authorization: Bearer ${DUFFEL_ACCESS_TOKEN:?DUFFEL_ACCESS_TOKEN missing}"

# Use the fresh offer ID
OFFER_ID="off_0000Ay2TKnE7tdTqCyiHZN"

echo "🎯 AiCan Fly - Complete Live Flight Purchase Flow"
echo "📍 Offer: $OFFER_ID"
echo

# Step 1: Create passenger records first
echo "1. Creating passenger records..."

# Adult 1
ADULT1=$(curl -sS -X POST "${DUFFEL_API}/air/passengers" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -H "Duffel-Version: ${DUFFEL_VERSION}" \
  -H "${AUTH_HEADER}" \
  -d '{
    "data": {
      "title": "mr",
      "given_name": "John",
      "family_name": "Traveler",
      "gender": "m",
      "born_on": "1985-01-15",
      "email": "john.traveler@example.com",
      "phone_number": "+15550101"
    }
  }')

ADULT1_ID=$(echo "$ADULT1" | jq -r '.data.id')
echo "✅ Adult 1 created: $ADULT1_ID"

# Adult 2  
ADULT2=$(curl -sS -X POST "${DUFFEL_API}/air/passengers" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -H "Duffel-Version: ${DUFFEL_VERSION}" \
  -H "${AUTH_HEADER}" \
  -d '{
    "data": {
      "title": "mrs", 
      "given_name": "Jane",
      "family_name": "Traveler",
      "gender": "f",
      "born_on": "1987-03-22",
      "email": "jane.traveler@example.com",
      "phone_number": "+15550102"
    }
  }')

ADULT2_ID=$(echo "$ADULT2" | jq -r '.data.id')
echo "✅ Adult 2 created: $ADULT2_ID"

# Child
CHILD=$(curl -sS -X POST "${DUFFEL_API}/air/passengers" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -H "Duffel-Version: ${DUFFEL_VERSION}" \
  -H "${AUTH_HEADER}" \
  -d '{
    "data": {
      "title": "miss",
      "given_name": "Emma", 
      "family_name": "Traveler",
      "gender": "f",
      "born_on": "2023-09-01",
      "email": "john.traveler@example.com",
      "phone_number": "+15550101"
    }
  }')

CHILD_ID=$(echo "$CHILD" | jq -r '.data.id')
echo "✅ Child created: $CHILD_ID"

# Infant
INFANT=$(curl -sS -X POST "${DUFFEL_API}/air/passengers" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -H "Duffel-Version: ${DUFFEL_VERSION}" \
  -H "${AUTH_HEADER}" \
  -d '{
    "data": {
      "title": "miss",
      "given_name": "Baby",
      "family_name": "Traveler", 
      "gender": "f",
      "born_on": "2024-06-01",
      "email": "john.traveler@example.com",
      "phone_number": "+15550101"
    }
  }')

INFANT_ID=$(echo "$INFANT" | jq -r '.data.id')
echo "✅ Infant created: $INFANT_ID"
echo

# Step 2: Refresh offer to get current price
echo "2. Refreshing offer to verify current price..."
CURRENT_OFFER=$(curl -sS "${DUFFEL_API}/air/offers/${OFFER_ID}" \
  -H "Accept: application/json" \
  -H "Duffel-Version: ${DUFFEL_VERSION}" \
  -H "${AUTH_HEADER}")

CURRENT_PRICE=$(echo "$CURRENT_OFFER" | jq -r '.data.total_amount')
CURRENCY=$(echo "$CURRENT_OFFER" | jq -r '.data.total_currency')
echo "✅ Current price: $CURRENT_PRICE $CURRENCY"
echo

# Step 3: Create the order with passenger IDs
echo "3. Creating flight order with live payment..."
ORDER_RESPONSE=$(curl -sS -X POST "${DUFFEL_API}/air/orders" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -H "Duffel-Version: ${DUFFEL_VERSION}" \
  -H "${AUTH_HEADER}" \
  -d '{
    "data": {
      "type": "instant",
      "selected_offers": ["'$OFFER_ID'"],
      "payments": [{
        "type": "balance",
        "amount": "'$CURRENT_PRICE'",
        "currency": "'$CURRENCY'"
      }],
      "passengers": [
        {"id": "'$ADULT1_ID'"},
        {"id": "'$ADULT2_ID'"},
        {"id": "'$CHILD_ID'"},
        {"id": "'$INFANT_ID'"}
      ],
      "infant_passenger_ids": [{"infant_id": "'$INFANT_ID'", "adult_id": "'$ADULT1_ID'"}],
      "metadata": {
        "reference": "AICAN-FLY-SGN-PDX-'$(date +%s)'",
        "app": "AiCan Fly",
        "terminal": "4"
      }
    }
  }')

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
  exit 1
fi