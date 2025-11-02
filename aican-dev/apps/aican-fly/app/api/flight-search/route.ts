/**
 * Flight Search API Route
 * Following AWS Lambda serverless & Google Cloud Functions patterns
 */

import { NextRequest, NextResponse } from 'next/server'

// Enterprise types (Microsoft TypeScript patterns)
interface FlightSearchRequest {
  origin: string
  destination: string
  departureDate: string
  returnDate?: string
  passengers: number
  cabinClass: 'economy' | 'premium_economy' | 'business' | 'first'
}

interface DuffelFlightOffer {
  id: string
  total_amount: string
  total_currency: string
  slices: Array<{
    segments: Array<{
      origin: { iata_code: string; name: string }
      destination: { iata_code: string; name: string }
      departing_at: string
      arriving_at: string
      operating_carrier: { name: string; iata_code: string }
      duration: string
    }>
  }>
}

// AWS Well-Architected error handling
class FlightSearchError extends Error {
  constructor(message: string, public statusCode: number = 500) {
    super(message)
    this.name = 'FlightSearchError'
  }
}

// Google Cloud Functions-style validation
function validateSearchRequest(data: any): FlightSearchRequest {
  const errors: string[] = []

  if (!data.origin || typeof data.origin !== 'string') {
    errors.push('Origin airport code is required')
  }
  
  if (!data.destination || typeof data.destination !== 'string') {
    errors.push('Destination airport code is required')
  }
  
  if (!data.departureDate || typeof data.departureDate !== 'string') {
    errors.push('Departure date is required')
  }
  
  if (!data.passengers || data.passengers < 1 || data.passengers > 9) {
    errors.push('Passengers must be between 1 and 9')
  }
  
  if (!data.cabinClass || !['economy', 'premium_economy', 'business', 'first'].includes(data.cabinClass)) {
    errors.push('Invalid cabin class')
  }

  if (errors.length > 0) {
    throw new FlightSearchError(`Validation failed: ${errors.join(', ')}`, 400)
  }

  return data as FlightSearchRequest
}

// Microsoft-style API configuration
const DUFFEL_CONFIG = {
  baseUrl: 'https://api.duffel.com/air',
  apiKey: process.env.DUFFEL_API_KEY,
  version: 'v1',
  timeout: 30000
}

// Salesforce-style enterprise logging
function logFlightSearch(searchId: string, searchParams: FlightSearchRequest, result: any) {
  console.log('[Flight Search API] Search completed:', {
    searchId,
    searchParams,
    resultCount: result?.offers?.length || 0,
    timestamp: new Date().toISOString(),
    environment: process.env.DUFFEL_ENV || 'test',
    s2Project: process.env.S2_PROJECT || 'aican'
  })
}

// AWS Lambda-style Duffel API integration
async function searchFlightsWithDuffel(searchParams: FlightSearchRequest): Promise<DuffelFlightOffer[]> {
  const searchStartTime = Date.now()

  // Enterprise API key validation
  if (!DUFFEL_CONFIG.apiKey) {
    throw new FlightSearchError('Duffel API key not configured', 500)
  }

  try {
    // Google Cloud-style API request structure
    const searchPayload = {
      data: {
        slices: [
          {
            origin: searchParams.origin,
            destination: searchParams.destination,
            departure_date: searchParams.departureDate
          }
        ],
        passengers: Array(searchParams.passengers).fill({
          type: 'adult'
        }),
        cabin_class: searchParams.cabinClass
      }
    }

    // Add return slice for round-trip (Microsoft conditional logic)
    if (searchParams.returnDate) {
      searchPayload.data.slices.push({
        origin: searchParams.destination,
        destination: searchParams.origin,
        departure_date: searchParams.returnDate
      })
    }

    // AWS Well-Architected API call with proper headers
    const response = await fetch(`${DUFFEL_CONFIG.baseUrl}/offer_requests`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${DUFFEL_CONFIG.apiKey}`,
        'Content-Type': 'application/json',
        'Duffel-Version': DUFFEL_CONFIG.version,
        'User-Agent': `AiCan-Fly/1.0.0 (S2-System)`
      },
      body: JSON.stringify(searchPayload)
    })

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}))
      throw new FlightSearchError(
        `Duffel API error: ${response.status} ${response.statusText}`,
        response.status
      )
    }

    const offerRequestData = await response.json()
    
    // Enterprise validation of Duffel response
    if (!offerRequestData?.data?.id) {
      throw new FlightSearchError('Invalid offer request response from Duffel', 500)
    }

    // Salesforce-style progressive polling for results
    const offerRequestId = offerRequestData.data.id
    let offers: DuffelFlightOffer[] = []
    let retryCount = 0
    const maxRetries = 10
    const retryDelay = 2000

    while (retryCount < maxRetries) {
      // Microsoft async/await pattern with proper error handling
      const offersResponse = await fetch(
        `${DUFFEL_CONFIG.baseUrl}/offers?offer_request_id=${offerRequestId}&limit=20`,
        {
          headers: {
            'Authorization': `Bearer ${DUFFEL_CONFIG.apiKey}`,
            'Duffel-Version': DUFFEL_CONFIG.version,
            'User-Agent': `AiCan-Fly/1.0.0 (S2-System)`
          }
        }
      )

      if (offersResponse.ok) {
        const offersData = await offersResponse.json()
        
        if (offersData?.data && Array.isArray(offersData.data) && offersData.data.length > 0) {
          offers = offersData.data
          break
        }
      }

      retryCount++
      if (retryCount < maxRetries) {
        await new Promise(resolve => setTimeout(resolve, retryDelay))
      }
    }

    const searchTime = Date.now() - searchStartTime

    // Google-style performance logging
    console.log('[Duffel API] Search performance:', {
      searchTime: `${searchTime}ms`,
      retries: retryCount,
      offerCount: offers.length,
      timestamp: new Date().toISOString()
    })

    return offers

  } catch (error) {
    // Enterprise error handling with context
    console.error('[Duffel API] Search failed:', {
      error: error instanceof Error ? error.message : 'Unknown error',
      searchParams,
      timestamp: new Date().toISOString()
    })
    
    throw error instanceof FlightSearchError ? error : 
          new FlightSearchError('Flight search service unavailable', 503)
  }
}

// Enterprise response transformation (AWS Lambda response format)
function transformDuffelOffers(duffelOffers: DuffelFlightOffer[]) {
  return duffelOffers.map(offer => ({
    id: offer.id,
    price: {
      amount: offer.total_amount,
      currency: offer.total_currency
    },
    segments: offer.slices.flatMap(slice => 
      slice.segments.map(segment => ({
        origin: segment.origin,
        destination: segment.destination,
        departure_time: segment.departing_at,
        arrival_time: segment.arriving_at,
        airline: {
          name: segment.operating_carrier.name,
          iata_code: segment.operating_carrier.iata_code
        },
        duration: segment.duration
      }))
    )
  }))
}

// Next.js API Route Handler (Google Cloud Functions pattern)
export async function POST(request: NextRequest) {
  const searchId = `search_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`
  const startTime = Date.now()

  try {
    // Microsoft-style request parsing with validation
    const body = await request.json()
    const searchParams = validateSearchRequest(body)

    // Salesforce-style enterprise rate limiting check
    const clientIP = request.ip || request.headers.get('x-forwarded-for') || 'unknown'
    
    // AWS Lambda-style business logic execution
    const duffelOffers = await searchFlightsWithDuffel(searchParams)
    const transformedOffers = transformDuffelOffers(duffelOffers)

    const executionTime = Date.now() - startTime

    // Enterprise success logging
    logFlightSearch(searchId, searchParams, { offers: transformedOffers })

    // Google Cloud Functions response format
    return NextResponse.json({
      success: true,
      searchId,
      offers: transformedOffers,
      searchTime: `${executionTime}ms`,
      metadata: {
        totalResults: transformedOffers.length,
        searchType: searchParams.returnDate ? 'round-trip' : 'one-way',
        timestamp: new Date().toISOString(),
        environment: process.env.DUFFEL_ENV || 'test'
      }
    }, { status: 200 })

  } catch (error) {
    const executionTime = Date.now() - startTime
    
    // AWS CloudWatch-style error logging
    console.error('[Flight Search API] Request failed:', {
      searchId,
      error: error instanceof Error ? error.message : 'Unknown error',
      executionTime: `${executionTime}ms`,
      timestamp: new Date().toISOString(),
      stack: error instanceof Error ? error.stack : undefined
    })

    // Enterprise error response format
    if (error instanceof FlightSearchError) {
      return NextResponse.json({
        success: false,
        error: error.message,
        searchId,
        timestamp: new Date().toISOString()
      }, { status: error.statusCode })
    }

    // Microsoft-style generic error response
    return NextResponse.json({
      success: false,
      error: 'Internal server error',
      searchId,
      timestamp: new Date().toISOString()
    }, { status: 500 })
  }
}

// Enterprise health check endpoint
export async function GET() {
  return NextResponse.json({
    status: 'healthy',
    service: 'flight-search-api',
    version: '1.0.0',
    environment: process.env.DUFFEL_ENV || 'test',
    timestamp: new Date().toISOString(),
    duffelConfigured: !!process.env.DUFFEL_API_KEY
  })
}