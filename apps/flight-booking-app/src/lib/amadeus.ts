/**
 * AMADEUS GDS INTEGRATION
 * Scientific Implementation - Replace Mock Flight Data
 * 
 * Based on research: Amadeus serves 190 markets globally
 * Industry standard for enterprise flight booking systems
 */

interface AmadeusConfig {
  clientId: string;
  clientSecret: string;
  environment: 'test' | 'production';
}

interface FlightSearchCriteria {
  origin: string;
  destination: string;
  departureDate: string;
  returnDate?: string;
  adults: number;
  children?: number;
  infants?: number;
  travelClass?: 'ECONOMY' | 'PREMIUM_ECONOMY' | 'BUSINESS' | 'FIRST';
  maxPrice?: number;
  currencyCode?: string;
}

interface AmadeusFlightOffer {
  id: string;
  source: string;
  instantTicketingRequired: boolean;
  nonHomogeneous: boolean;
  oneWay: boolean;
  lastTicketingDate?: string;
  numberOfBookableSeats: number;
  itineraries: AmadeusItinerary[];
  price: AmadeusPrice;
  pricingOptions: AmadeusPricingOptions;
  validatingAirlineCodes: string[];
  travelerPricings: AmadeusTravelerPricing[];
}

interface AmadeusItinerary {
  duration: string;
  segments: AmadeusSegment[];
}

interface AmadeusSegment {
  departure: AmadeusLocationTime;
  arrival: AmadeusLocationTime;
  carrierCode: string;
  number: string;
  aircraft: AmadeusAircraft;
  operating?: AmadeusOperating;
  duration: string;
  id: string;
  numberOfStops: number;
  blacklistedInEU: boolean;
}

interface AmadeusLocationTime {
  iataCode: string;
  terminal?: string;
  at: string;
}

interface AmadeusAircraft {
  code: string;
}

interface AmadeusOperating {
  carrierCode: string;
}

interface AmadeusPrice {
  currency: string;
  total: string;
  base: string;
  fees: AmadeusFee[];
  grandTotal: string;
}

interface AmadeusFee {
  amount: string;
  type: string;
}

interface AmadeusPricingOptions {
  fareType: string[];
  includedCheckedBagsOnly: boolean;
}

interface AmadeusTravelerPricing {
  travelerId: string;
  fareOption: string;
  travelerType: string;
  price: AmadeusPrice;
  fareDetailsBySegment: AmadeusFareDetails[];
}

interface AmadeusFareDetails {
  segmentId: string;
  cabin: string;
  fareBasis: string;
  class: string;
  includedCheckedBags: AmadeusCheckedBags;
}

interface AmadeusCheckedBags {
  quantity: number;
}

// Environment validation
const validateAmadeusEnvironment = (): AmadeusConfig => {
  const requiredVars = ['AMADEUS_API_KEY', 'AMADEUS_API_SECRET'];
  const missing = requiredVars.filter(key => !process.env[key]);
  
  if (missing.length > 0) {
    throw new Error(`Missing Amadeus environment variables: ${missing.join(', ')}`);
  }

  return {
    clientId: process.env.AMADEUS_API_KEY!,
    clientSecret: process.env.AMADEUS_API_SECRET!,
    environment: (process.env.AMADEUS_ENVIRONMENT as 'test' | 'production') || 'test'
  };
};

// OAuth token management
let accessToken: string | null = null;
let tokenExpiry: number = 0;

const getAccessToken = async (config: AmadeusConfig): Promise<string> => {
  // Check if current token is still valid
  if (accessToken && Date.now() < tokenExpiry) {
    return accessToken;
  }

  const baseUrl = config.environment === 'production' 
    ? 'https://api.amadeus.com'
    : 'https://test.api.amadeus.com';

  try {
    const response = await fetch(`${baseUrl}/v1/security/oauth2/token`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
      body: new URLSearchParams({
        grant_type: 'client_credentials',
        client_id: config.clientId,
        client_secret: config.clientSecret,
      }),
    });

    if (!response.ok) {
      const errorData = await response.text();
      throw new Error(`Amadeus OAuth failed: ${response.status} - ${errorData}`);
    }

    const tokenData = await response.json();
    accessToken = tokenData.access_token;
    tokenExpiry = Date.now() + (tokenData.expires_in * 1000) - 60000; // 1 minute buffer

    return accessToken;
  } catch (error) {
    console.error('Amadeus authentication failed:', {
      error: error instanceof Error ? error.message : 'Unknown error',
      environment: config.environment,
      timestamp: new Date().toISOString()
    });
    throw error;
  }
};

// Flight search implementation
export const searchFlights = async (
  criteria: FlightSearchCriteria
): Promise<AmadeusFlightOffer[]> => {
  try {
    const config = validateAmadeusEnvironment();
    const token = await getAccessToken(config);
    
    const baseUrl = config.environment === 'production' 
      ? 'https://api.amadeus.com'
      : 'https://test.api.amadeus.com';

    // Build query parameters
    const searchParams = new URLSearchParams({
      originLocationCode: criteria.origin,
      destinationLocationCode: criteria.destination,
      departureDate: criteria.departureDate,
      adults: criteria.adults.toString(),
      max: '10', // Limit results for performance
      currencyCode: criteria.currencyCode || 'USD'
    });

    if (criteria.returnDate) {
      searchParams.append('returnDate', criteria.returnDate);
    }

    if (criteria.children) {
      searchParams.append('children', criteria.children.toString());
    }

    if (criteria.infants) {
      searchParams.append('infants', criteria.infants.toString());
    }

    if (criteria.travelClass) {
      searchParams.append('travelClass', criteria.travelClass);
    }

    if (criteria.maxPrice) {
      searchParams.append('maxPrice', criteria.maxPrice.toString());
    }

    const response = await fetch(
      `${baseUrl}/v2/shopping/flight-offers?${searchParams.toString()}`,
      {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
      }
    );

    if (!response.ok) {
      const errorData = await response.text();
      throw new Error(`Amadeus search failed: ${response.status} - ${errorData}`);
    }

    const searchResults = await response.json();
    
    // Log successful search (not mock data)
    console.log('Real Amadeus flight search completed:', {
      origin: criteria.origin,
      destination: criteria.destination,
      resultCount: searchResults.data?.length || 0,
      timestamp: new Date().toISOString()
    });

    return searchResults.data || [];

  } catch (error) {
    console.error('Amadeus flight search failed:', {
      error: error instanceof Error ? error.message : 'Unknown error',
      criteria: {
        origin: criteria.origin,
        destination: criteria.destination,
        departureDate: criteria.departureDate
      },
      timestamp: new Date().toISOString()
    });
    
    throw error;
  }
};

// Airport search for autocomplete
export const searchAirports = async (keyword: string): Promise<any[]> => {
  try {
    const config = validateAmadeusEnvironment();
    const token = await getAccessToken(config);
    
    const baseUrl = config.environment === 'production' 
      ? 'https://api.amadeus.com'
      : 'https://test.api.amadeus.com';

    const response = await fetch(
      `${baseUrl}/v1/reference-data/locations?subType=AIRPORT&keyword=${encodeURIComponent(keyword)}`,
      {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
      }
    );

    if (!response.ok) {
      throw new Error(`Amadeus airport search failed: ${response.status}`);
    }

    const results = await response.json();
    return results.data || [];

  } catch (error) {
    console.error('Amadeus airport search failed:', {
      error: error instanceof Error ? error.message : 'Unknown error',
      keyword,
      timestamp: new Date().toISOString()
    });
    
    return []; // Return empty array for graceful degradation
  }
};

// Transform Amadeus data to our internal Flight interface
export const transformAmadeusToFlight = (offer: AmadeusFlightOffer): any => {
  const firstItinerary = offer.itineraries[0];
  const firstSegment = firstItinerary.segments[0];
  const lastSegment = firstItinerary.segments[firstItinerary.segments.length - 1];

  return {
    id: offer.id,
    airline: firstSegment.carrierCode,
    flightNumber: `${firstSegment.carrierCode}${firstSegment.number}`,
    departure: {
      airport: firstSegment.departure.iataCode,
      city: firstSegment.departure.iataCode, // Would need additional API call for city names
      time: firstSegment.departure.at,
      terminal: firstSegment.departure.terminal
    },
    arrival: {
      airport: lastSegment.arrival.iataCode,
      city: lastSegment.arrival.iataCode,
      time: lastSegment.arrival.at,
      terminal: lastSegment.arrival.terminal
    },
    duration: firstItinerary.duration,
    stops: firstItinerary.segments.length - 1,
    price: {
      amount: parseFloat(offer.price.total),
      currency: offer.price.currency
    },
    availableSeats: offer.numberOfBookableSeats,
    aircraft: firstSegment.aircraft.code,
    amenities: {
      wifi: false, // Would need additional data or airline-specific logic
      power: false,
      entertainment: false
    },
    baggage: {
      carry_on: '1 x 8kg',
      checked: offer.travelerPricings[0]?.fareDetailsBySegment[0]?.includedCheckedBags?.quantity || 0
    },
    rating: 4.0, // Would need integration with airline rating service
    source: 'amadeus_gds'
  };
};