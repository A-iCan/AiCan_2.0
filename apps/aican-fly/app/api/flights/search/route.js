import { NextResponse } from 'next/server';
import { 
  AiCanError, 
  ErrorCategories, 
  ErrorSeverity,
  HttpClient,
  safeJsonParse,
  logError,
  createApiResponse 
} from '../../../../lib/error-handler.js';

const DUFFEL_API_TOKEN = process.env.DUFFEL_ACCESS_TOKEN || 'duffel_test_Iznxjx2EYvBwdZ7vXW2V7N2BlQ9QWfOdbGvEy_yt5Kb';
const DUFFEL_BASE_URL = 'https://api.duffel.com';

// Enterprise-grade HTTP client with retry logic
const duffelClient = new HttpClient({
  baseURL: DUFFEL_BASE_URL,
  timeout: 15000, // 15 second timeout
  retries: 3,
  retryDelay: 1000
});

/**
 * Parse natural language flight queries
 * Enhanced with validation and error handling
 */
function parseFlightQuery(query) {
  if (!query || typeof query !== 'string') {
    throw new AiCanError(
      'Invalid query format',
      ErrorCategories.VALIDATION,
      ErrorSeverity.WARNING,
      { query, queryType: typeof query }
    );
  }

  const normalized = query.toLowerCase().trim();
  
  if (normalized.length < 3) {
    throw new AiCanError(
      'Query too short',
      ErrorCategories.VALIDATION,
      ErrorSeverity.WARNING,
      { query, queryLength: normalized.length }
    );
  }
  
  // Common airport codes and city mappings
  const airportMappings = {
    'new york': 'NYC', 'nyc': 'NYC', 'jfk': 'JFK', 'lga': 'LGA',
    'los angeles': 'LAX', 'la': 'LAX', 'lax': 'LAX',
    'san francisco': 'SFO', 'sf': 'SFO', 'sfo': 'SFO',
    'chicago': 'ORD', 'ord': 'ORD',
    'miami': 'MIA', 'mia': 'MIA',
    'london': 'LHR', 'lhr': 'LHR',
    'paris': 'CDG', 'cdg': 'CDG',
    'tokyo': 'NRT', 'nrt': 'NRT',
    'ho chi minh': 'SGN', 'saigon': 'SGN', 'sgn': 'SGN',
    'portland': 'PDX', 'pdx': 'PDX'
  };

  // Extract origin and destination
  let origin, destination;
  
  // Pattern: "from X to Y" or "X to Y"
  const toPattern = /(?:from\s+)?([a-zA-Z\s]+?)\s+to\s+([a-zA-Z\s]+)/i;
  const toMatch = normalized.match(toPattern);
  
  if (toMatch) {
    origin = toMatch[1].trim();
    destination = toMatch[2].trim();
  } else {
    // Pattern: "flight X Y" or just "X Y" (assume first is origin)
    const words = normalized.replace(/flight|flights|book|find/g, '').trim().split(/\s+/);
    if (words.length >= 2) {
      origin = words[0];
      destination = words[1];
    }
  }

  // Convert to airport codes
  const originCode = airportMappings[origin] || origin?.toUpperCase();
  const destCode = airportMappings[destination] || destination?.toUpperCase();

  // Validate airport codes (basic 3-letter check)
  if (!originCode || originCode.length < 2) {
    throw new AiCanError(
      'Invalid origin airport code',
      ErrorCategories.VALIDATION,
      ErrorSeverity.WARNING,
      { origin, originCode, query }
    );
  }

  if (!destCode || destCode.length < 2) {
    throw new AiCanError(
      'Invalid destination airport code',
      ErrorCategories.VALIDATION,
      ErrorSeverity.WARNING,
      { destination, destCode, query }
    );
  }

  return {
    origin: originCode,
    destination: destCode,
    departureDate: new Date(Date.now() + 7 * 24 * 60 * 60 * 1000).toISOString().split('T')[0] // 1 week from now
  };
}

/**
 * Search flights using Duffel API with comprehensive error handling
 * Implements circuit breaker pattern and structured logging
 */
async function searchDuffelFlights(origin, destination, departureDate) {
  const startTime = Date.now();
  let requestId = null;

  try {
    // Validate input parameters
    if (!origin || !destination || !departureDate) {
      throw new AiCanError(
        'Missing required flight search parameters',
        ErrorCategories.VALIDATION,
        ErrorSeverity.ERROR,
        { origin, destination, departureDate }
      );
    }

    // Create flight search request
    const searchResponse = await duffelClient.request('/air/offer_requests', {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${DUFFEL_API_TOKEN}`,
        'Accept': 'application/json',
        'Content-Type': 'application/json',
        'Duffel-Version': 'v2',
        'User-Agent': 'AiCan-Fly/1.0'
      },
      body: JSON.stringify({
        data: {
          slices: [{
            origin,
            destination,
            departure_date: departureDate
          }],
          passengers: [{ type: 'adult' }],
          cabin_class: 'economy'
        }
      })
    });

    const searchData = await safeJsonParse(searchResponse, 'Duffel offer request');
    
    if (!searchData.data || !searchData.data.id) {
      throw new AiCanError(
        'Invalid response from Duffel API: missing offer request ID',
        ErrorCategories.EXTERNAL_API,
        ErrorSeverity.ERROR,
        { searchData }
      );
    }
    
    requestId = searchData.data.id;

    // Wait for offers to be generated (Duffel async processing)
    await new Promise(resolve => setTimeout(resolve, 2000));

    // Get the flight offers
    const offersResponse = await duffelClient.request(`/air/offers?offer_request_id=${requestId}`, {
      headers: {
        'Authorization': `Bearer ${DUFFEL_API_TOKEN}`,
        'Accept': 'application/json',
        'Duffel-Version': 'v2',
        'User-Agent': 'AiCan-Fly/1.0'
      }
    });

    const offersData = await safeJsonParse(offersResponse, 'Duffel flight offers');
    
    if (!offersData.data || !Array.isArray(offersData.data)) {
      throw new AiCanError(
        'Invalid offers response from Duffel API',
        ErrorCategories.EXTERNAL_API,
        ErrorSeverity.WARNING,
        { offersData, requestId }
      );
    }

    // Transform offers to our format with safe data extraction
    const flights = offersData.data.slice(0, 5).map((offer, index) => {
      try {
        const firstSegment = offer.slices?.[0]?.segments?.[0];
        
        return {
          id: offer.id || `offer-${index}`,
          airline: firstSegment?.marketing_carrier?.name || 'Unknown Airline',
          flightNumber: firstSegment?.marketing_carrier_flight_number || 'N/A',
          departure: firstSegment?.origin?.city_name || origin,
          arrival: firstSegment?.destination?.city_name || destination,
          departureTime: firstSegment?.departing_at 
            ? new Date(firstSegment.departing_at).toLocaleTimeString('en-US', { 
                hour: '2-digit', 
                minute: '2-digit',
                timeZone: 'UTC'
              })
            : 'N/A',
          arrivalTime: firstSegment?.arriving_at
            ? new Date(firstSegment.arriving_at).toLocaleTimeString('en-US', { 
                hour: '2-digit', 
                minute: '2-digit',
                timeZone: 'UTC'
              })
            : 'N/A',
          duration: offer.slices?.[0]?.duration || 'N/A',
          price: Math.round(parseFloat(offer.total_amount) || 0)
        };
      } catch (transformError) {
        // Log individual offer transformation errors but don't fail entire search
        logError(
          new AiCanError(
            `Failed to transform flight offer`,
            ErrorCategories.PARSING,
            ErrorSeverity.WARNING,
            { offer, transformError: transformError.message, index }
          ),
          { operation: 'flight-offer-transform' }
        );
        
        return null;
      }
    }).filter(Boolean); // Remove null entries

    const duration = Date.now() - startTime;
    
    // Log successful search metrics
    console.log(`Flight search completed: ${flights.length} offers in ${duration}ms`);
    
    return flights;

  } catch (error) {
    const duration = Date.now() - startTime;
    
    // Enhance error with flight search context
    const enhancedError = error instanceof AiCanError 
      ? error 
      : new AiCanError(
          `Flight search failed: ${error.message}`,
          ErrorCategories.EXTERNAL_API,
          ErrorSeverity.ERROR,
          { 
            originalError: error.message,
            origin, 
            destination, 
            departureDate,
            requestId,
            duration 
          }
        );

    logError(enhancedError, { 
      operation: 'duffel-flight-search',
      origin,
      destination,
      departureDate,
      duration
    });
    
    throw enhancedError;
  }
}

/**
 * Main flight search API endpoint
 * Implements comprehensive error handling and monitoring
 */
export async function POST(request) {
  const startTime = Date.now();
  let traceId = `flight-search-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
  
  try {
    // Parse and validate request body
    let requestBody;
    try {
      requestBody = await request.json();
    } catch (parseError) {
      throw new AiCanError(
        'Invalid JSON in request body',
        ErrorCategories.PARSING,
        ErrorSeverity.WARNING,
        { parseError: parseError.message }
      );
    }

    const { query } = requestBody;
    
    if (!query || typeof query !== 'string') {
      return NextResponse.json(
        createApiResponse(
          false,
          null,
          "Please tell me where you'd like to fly! For example: 'New York to Los Angeles' or 'flight from NYC to LAX'",
          { traceId }
        )
      );
    }

    // Parse flight query
    const { origin, destination, departureDate } = parseFlightQuery(query);
    
    // Search for flights using enhanced API client
    const flights = await searchDuffelFlights(origin, destination, departureDate);
    
    const duration = Date.now() - startTime;
    
    if (flights.length === 0) {
      return NextResponse.json(
        createApiResponse(
          true,
          [],
          `I couldn't find any flights from ${origin} to ${destination} for ${departureDate}. Would you like to try different dates or destinations?`,
          { 
            traceId, 
            searchParams: { origin, destination, departureDate },
            duration,
            flightCount: 0
          }
        )
      );
    }

    return NextResponse.json(
      createApiResponse(
        true,
        flights,
        `Great! I found ${flights.length} flight options from ${origin} to ${destination} for ${departureDate}:`,
        {
          traceId,
          searchParams: { origin, destination, departureDate },
          duration,
          flightCount: flights.length
        }
      )
    );

  } catch (error) {
    const duration = Date.now() - startTime;
    
    // Log error with full context
    logError(error, {
      operation: 'flight-search-api',
      traceId,
      duration,
      url: request.url,
      userAgent: request.headers.get('user-agent')
    });

    // Return user-friendly error response
    const userMessage = error instanceof AiCanError && error.category === ErrorCategories.VALIDATION
      ? error.message
      : "I'm having trouble connecting to the flight search system right now. Please try again in a moment, or let me know if you'd like help with something else!";

    return NextResponse.json(
      createApiResponse(
        false,
        null,
        userMessage,
        {
          traceId,
          duration,
          errorCategory: error.category || ErrorCategories.INTERNAL,
          ...(process.env.NODE_ENV === 'development' && { 
            debugInfo: {
              errorMessage: error.message,
              stack: error.stack?.split('\n').slice(0, 3)
            }
          })
        }
      ),
      { status: error.category === ErrorCategories.VALIDATION ? 400 : 500 }
    );
  }
}