/**
 * Cheapest Flight Search API
 * Optimized for finding lowest fares on specific routes
 */
import { NextRequest, NextResponse } from 'next/server';

// Mock data for development - replace with real Amadeus/Duffel API
const generateCheapFlights = (from: string, to: string, date: string) => {
  const airlines = [
    { code: 'VN', name: 'Vietnam Airlines', basePrice: 1200 },
    { code: 'UA', name: 'United Airlines', basePrice: 950 },
    { code: 'DL', name: 'Delta Air Lines', basePrice: 980 },
    { code: 'AA', name: 'American Airlines', basePrice: 920 },
    { code: 'AS', name: 'Alaska Airlines', basePrice: 890 }
  ];

  const flights = airlines.map((airline, index) => {
    const price = airline.basePrice + Math.floor(Math.random() * 200);
    const stops = index === 0 ? 1 : Math.floor(Math.random() * 2) + 1;

    return {
      id: `${airline.code}${Math.floor(Math.random() * 9000) + 1000}`,
      airline: airline.name,
      carrierCode: airline.code,
      price: {
        total: price,
        currency: 'USD',
        base: price - 150,
        taxes: 150
      },
      departure: {
        airport: from,
        iataCode: from,
        terminal: Math.floor(Math.random() * 4) + 1,
        at: `${date}T${10 + index}:30:00`
      },
      arrival: {
        airport: to,
        iataCode: to,
        terminal: Math.floor(Math.random() * 4) + 1,
        at: `${date}T${20 + index}:45:00`
      },
      duration: `PT${14 + stops * 2}H${15 + index * 5}M`,
      stops,
      segments: stops === 0 ? 1 : stops + 1,
      cabinClass: 'ECONOMY',
      availableSeats: Math.floor(Math.random() * 20) + 1,
      bookingClass: 'T',
      fareBasis: `T${airline.code}ECON`,
      validatingCarrier: airline.code
    };
  });

  // Sort by price
  return flights.sort((a, b) => a.price.total - b.price.total);
};

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const { origin, destination, departureDate, returnDate, passengers = 1 } = body;

    // Validate required fields
    if (!origin || !destination || !departureDate) {
      return NextResponse.json(
        { error: 'Origin, destination, and departure date are required' },
        { status: 400 }
      );
    }

    console.log(`[CheapestSearch] Searching ${origin} → ${destination} on ${departureDate}`);

    // Generate mock flights (replace with real API call)
    const outboundFlights = generateCheapFlights(origin, destination, departureDate);

    let returnFlights = [];
    if (returnDate) {
      returnFlights = generateCheapFlights(destination, origin, returnDate);
    }

    // Find cheapest combination
    const cheapestOutbound = outboundFlights[0];
    const cheapestReturn = returnFlights[0];

    const totalPrice = cheapestOutbound.price.total + (cheapestReturn?.price.total || 0);

    return NextResponse.json({
      success: true,
      data: {
        outbound: outboundFlights.slice(0, 5), // Top 5 cheapest
        return: returnFlights.slice(0, 5),
        cheapest: {
          outbound: cheapestOutbound,
          return: cheapestReturn,
          totalPrice,
          currency: 'USD',
          bookingLink: `/checkout?flight=${cheapestOutbound.id}&price=${totalPrice}`
        },
        searchId: `SEARCH_${Date.now()}`,
        expiresAt: new Date(Date.now() + 30 * 60 * 1000).toISOString() // 30 min expiry
      }
    });

  } catch (error) {
    console.error('[CheapestSearch] Error:', error);
    return NextResponse.json(
      { error: 'Failed to search flights' },
      { status: 500 }
    );
  }
}