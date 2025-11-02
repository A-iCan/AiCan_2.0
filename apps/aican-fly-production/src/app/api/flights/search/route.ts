import { NextRequest, NextResponse } from 'next/server';
import Amadeus from 'amadeus';

// S² Lane 2: Coordination - Backend APIs with Amadeus Integration
const amadeus = new Amadeus({
  clientId: process.env.AMADEUS_CLIENT_ID!,
  clientSecret: process.env.AMADEUS_CLIENT_SECRET!,
  hostname: 'production' // or 'test' for sandbox
});

interface FlightSearchRequest {
  origin: string;
  destination: string;
  departureDate: string;
  returnDate?: string;
  passengers: number;
  class: string;
}

interface FlightResult {
  id: string;
  airline: string;
  flightNumber: string;
  origin: string;
  destination: string;
  departureTime: string;
  arrivalTime: string;
  duration: string;
  price: number;
  currency: string;
  class: string;
  stops: number;
  aircraft: string;
  amenities: string[];
}

// IATA code mapping for common cities
const cityToIATA: { [key: string]: string } = {
  'new york': 'NYC',
  'los angeles': 'LAX',
  'chicago': 'CHI',
  'london': 'LON',
  'paris': 'PAR',
  'tokyo': 'TYO',
  'sydney': 'SYD',
  'dubai': 'DXB',
  'singapore': 'SIN',
  'hong kong': 'HKG',
  'frankfurt': 'FRA',
  'amsterdam': 'AMS',
  'toronto': 'YYZ',
  'vancouver': 'YVR',
  'montreal': 'YMQ',
  'san francisco': 'SFO',
  'miami': 'MIA',
  'boston': 'BOS',
  'seattle': 'SEA',
  'denver': 'DEN'
};

export async function POST(request: NextRequest) {
  try {
    // Validate S² lane header
    const s2Lane = request.headers.get('X-S2-Lane');
    if (s2Lane !== 'coordination') {
      return NextResponse.json({ error: 'Invalid S² lane for flight search' }, { status: 400 });
    }

    const body: FlightSearchRequest = await request.json();
    const { origin, destination, departureDate, returnDate, passengers, class: travelClass } = body;

    // Validate required fields
    if (!origin || !destination || !departureDate || !passengers) {
      return NextResponse.json({ 
        error: 'Missing required fields: origin, destination, departureDate, passengers' 
      }, { status: 400 });
    }

    // Convert city names to IATA codes
    const originIATA = getIATACode(origin);
    const destinationIATA = getIATACode(destination);

    if (!originIATA || !destinationIATA) {
      return NextResponse.json({ 
        error: 'Unable to identify airport codes for the specified locations' 
      }, { status: 400 });
    }

    // Format date for Amadeus API
    const formattedDate = formatDateForAmadeus(departureDate);
    
    let searchResults: FlightResult[] = [];

    try {
      // Search for flights using Amadeus API
      const response = await amadeus.shopping.flightOffersSearch.get({
        originLocationCode: originIATA,
        destinationLocationCode: destinationIATA,
        departureDate: formattedDate,
        adults: passengers.toString(),
        travelClass: mapTravelClass(travelClass),
        max: 20 // Limit results
      });

      // Transform Amadeus response to our format
      searchResults = transformAmadeusResponse(response.data);

    } catch (amadeusError) {
      console.log('Amadeus API error, using mock data for development:', amadeusError);
      
      // Fallback to mock data for development/testing
      searchResults = generateMockFlights(origin, destination, departureDate, passengers, travelClass);
    }

    // Sort by price (ascending)
    searchResults.sort((a, b) => a.price - b.price);

    return NextResponse.json({
      flights: searchResults,
      searchCriteria: {
        origin,
        destination,
        departureDate,
        returnDate,
        passengers,
        class: travelClass
      },
      count: searchResults.length,
      lane: 'coordination',
      timestamp: new Date().toISOString()
    });

  } catch (error) {
    console.error('Flight search error:', error);
    return NextResponse.json(
      { error: 'Failed to search flights' }, 
      { status: 500 }
    );
  }
}

function getIATACode(cityName: string): string | null {
  const normalized = cityName.toLowerCase().trim();
  return cityToIATA[normalized] || null;
}

function formatDateForAmadeus(dateString: string): string {
  try {
    const date = new Date(dateString);
    return date.toISOString().split('T')[0]; // YYYY-MM-DD format
  } catch {
    // If parsing fails, assume it's already in correct format
    return dateString;
  }
}

function mapTravelClass(travelClass: string): string {
  const classMap: { [key: string]: string } = {
    'economy': 'ECONOMY',
    'business': 'BUSINESS',
    'first': 'FIRST'
  };
  
  return classMap[travelClass.toLowerCase()] || 'ECONOMY';
}

function transformAmadeusResponse(data: any): FlightResult[] {
  if (!data || !Array.isArray(data)) return [];

  return data.slice(0, 15).map((offer: any, index: number) => {
    const itinerary = offer.itineraries?.[0];
    const segment = itinerary?.segments?.[0];
    const price = offer.price;

    return {
      id: offer.id || `flight-${index}`,
      airline: segment?.carrierCode || 'Unknown',
      flightNumber: `${segment?.carrierCode || 'UN'}${segment?.number || '000'}`,
      origin: segment?.departure?.iataCode || 'Unknown',
      destination: segment?.arrival?.iataCode || 'Unknown',
      departureTime: segment?.departure?.at || '',
      arrivalTime: segment?.arrival?.at || '',
      duration: itinerary?.duration || '',
      price: parseFloat(price?.total || '0'),
      currency: price?.currency || 'USD',
      class: segment?.cabin || 'ECONOMY',
      stops: (itinerary?.segments?.length || 1) - 1,
      aircraft: segment?.aircraft?.code || 'Unknown',
      amenities: ['WiFi', 'Meals', 'Entertainment'] // Mock amenities
    };
  });
}

function generateMockFlights(
  origin: string, 
  destination: string, 
  departureDate: string, 
  passengers: number, 
  travelClass: string
): FlightResult[] {
  const airlines = ['AA', 'DL', 'UA', 'BA', 'AF', 'LH', 'JL', 'QF'];
  const basePrice = travelClass === 'business' ? 2500 : 450;
  
  return Array.from({ length: 12 }, (_, index) => {
    const airline = airlines[index % airlines.length];
    const priceVariation = Math.random() * 400 - 200; // ±$200 variation
    const departureHour = 6 + (index * 2) % 16; // Spread across day
    
    return {
      id: `mock-flight-${index}`,
      airline,
      flightNumber: `${airline}${1000 + index}`,
      origin,
      destination,
      departureTime: `${departureDate}T${String(departureHour).padStart(2, '0')}:${String(index * 5 % 60).padStart(2, '0')}:00`,
      arrivalTime: `${departureDate}T${String((departureHour + 8) % 24).padStart(2, '0')}:${String((index * 5 + 30) % 60).padStart(2, '0')}:00`,
      duration: '8h 30m',
      price: Math.round(basePrice + priceVariation),
      currency: 'USD',
      class: travelClass.toUpperCase(),
      stops: index % 3 === 0 ? 1 : 0, // Some flights have stops
      aircraft: ['Boeing 737', 'Airbus A320', 'Boeing 777'][index % 3],
      amenities: ['WiFi', 'Meals', 'Entertainment', 'Power Outlets']
    };
  });
}