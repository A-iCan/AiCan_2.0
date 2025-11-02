/**
 * Duffel API Client for AiCan Fly
 * Handles real flight search, booking, and payment operations
 * Documentation: https://duffel.com/docs/api
 */

import { monitoring } from './monitoring'

interface DuffelConfig {
  accessToken: string
  baseUrl: string
  version: string
  environment: 'test' | 'live'
}

interface FlightSearchRequest {
  origin: string
  destination: string
  departureDate: string
  returnDate?: string
  passengers: {
    adults: number
    children?: number
    infants?: number
  }
  cabinClass?: 'economy' | 'premium_economy' | 'business' | 'first'
  currency?: string
}

interface DuffelOffer {
  id: string
  total_amount: string
  total_currency: string
  slices: Array<{
    origin: {
      iata_code: string
      name: string
      city_name: string
    }
    destination: {
      iata_code: string
      name: string
      city_name: string
    }
    departure_datetime: string
    arrival_datetime: string
    duration: string
    segments: Array<{
      aircraft: {
        name: string
      }
      marketing_carrier: {
        name: string
        iata_code: string
      }
      origin: {
        iata_code: string
        name: string
      }
      destination: {
        iata_code: string
        name: string
      }
      departure_datetime: string
      arrival_datetime: string
    }>
  }>
  passengers: Array<{
    type: 'adult' | 'child' | 'infant_without_seat'
  }>
}

interface DuffelSearchResponse {
  data: DuffelOffer[]
  meta?: {
    count: number
  }
}

interface DuffelBookingRequest {
  selected_offers: string[]
  passengers: Array<{
    id?: string
    title: 'mr' | 'ms' | 'mrs' | 'miss' | 'dr'
    given_name: string
    family_name: string
    born_on: string
    email: string
    phone_number: string
    identity_documents?: Array<{
      type: 'passport'
      unique_identifier: string
      issuing_country_code: string
    }>
  }>
  payments: Array<{
    type: 'balance'
    amount: string
    currency: string
  }>
}

interface DuffelBookingResponse {
  data: {
    id: string
    reference: string
    booking_reference: string
    total_amount: string
    total_currency: string
    created_at: string
    confirmed_at?: string
    live_mode: boolean
    slices: DuffelOffer['slices']
    passengers: Array<{
      id: string
      given_name: string
      family_name: string
      loyalty_programme_accounts?: Array<{
        account_number: string
        airline_iata_code: string
      }>
    }>
  }
}

class DuffelClient {
  private config: DuffelConfig
  private rateLimitRemaining = 60
  private rateLimitReset = Date.now() + 60000

  constructor() {
    const accessToken = process.env.DUFFEL_ACCESS_TOKEN
    if (!accessToken) {
      throw new Error('DUFFEL_ACCESS_TOKEN environment variable is required')
    }

    this.config = {
      accessToken,
      baseUrl: 'https://api.duffel.com',
      version: 'v1',
      environment: accessToken.startsWith('duffel_test_') ? 'test' : 'live'
    }

    monitoring.info('Duffel client initialized', {
      environment: this.config.environment,
      version: this.config.version
    })
  }

  /**
   * Make authenticated request to Duffel API
   */
  private async makeRequest<T>(
    method: 'GET' | 'POST' | 'PUT' | 'DELETE',
    endpoint: string,
    data?: any
  ): Promise<T> {
    const url = `${this.config.baseUrl}/${this.config.version}/${endpoint}`
    const startTime = Date.now()

    // Check rate limits
    if (this.rateLimitRemaining <= 1 && Date.now() < this.rateLimitReset) {
      const waitTime = this.rateLimitReset - Date.now()
      monitoring.warn('Duffel rate limit reached, waiting', { waitTime })
      await new Promise(resolve => setTimeout(resolve, waitTime))
    }

    const headers: Record<string, string> = {
      'Authorization': `Bearer ${this.config.accessToken}`,
      'Content-Type': 'application/json',
      'Accept': 'application/json',
      'Duffel-Version': 'v2',
      'User-Agent': 'AiCan-Fly/1.0.0'
    }

    try {
      const response = await fetch(url, {
        method,
        headers,
        body: data ? JSON.stringify(data) : undefined
      })

      // Update rate limit info
      const remaining = response.headers.get('x-ratelimit-remaining')
      const reset = response.headers.get('x-ratelimit-reset')
      
      if (remaining) this.rateLimitRemaining = parseInt(remaining)
      if (reset) this.rateLimitReset = parseInt(reset) * 1000

      const duration = Date.now() - startTime

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}))
        
        monitoring.error('Duffel API error', undefined, {
          status: response.status,
          endpoint,
          error: errorData,
          duration
        })

        throw new Error(`Duffel API error: ${response.status} ${response.statusText}`)
      }

      const responseData = await response.json()

      monitoring.info('Duffel API request successful', {
        endpoint,
        method,
        status: response.status,
        duration,
        rate_limit_remaining: this.rateLimitRemaining
      })

      return responseData
    } catch (error) {
      const duration = Date.now() - startTime
      
      monitoring.error('Duffel API request failed', error as Error, {
        endpoint,
        method,
        duration
      })
      
      throw error
    }
  }

  /**
   * Search for flights
   */
  async searchFlights(searchRequest: FlightSearchRequest): Promise<DuffelOffer[]> {
    monitoring.info('Searching flights with Duffel', {
      origin: searchRequest.origin,
      destination: searchRequest.destination,
      departure_date: searchRequest.departureDate,
      passengers: searchRequest.passengers
    })

    // Create offer request
    const offerRequestData = {
      slices: [
        {
          origin: searchRequest.origin,
          destination: searchRequest.destination,
          departure_date: searchRequest.departureDate
        }
      ],
      passengers: [
        ...Array(searchRequest.passengers.adults).fill({ type: 'adult' }),
        ...Array(searchRequest.passengers.children || 0).fill({ type: 'child' }),
        ...Array(searchRequest.passengers.infants || 0).fill({ type: 'infant_without_seat' })
      ],
      cabin_class: searchRequest.cabinClass || 'economy',
      return_offers: !!searchRequest.returnDate
    }

    // Add return slice if needed
    if (searchRequest.returnDate) {
      offerRequestData.slices.push({
        origin: searchRequest.destination,
        destination: searchRequest.origin,
        departure_date: searchRequest.returnDate
      })
    }

    try {
      // Step 1: Create offer request
      const offerRequest = await this.makeRequest<{ data: { id: string } }>(
        'POST',
        'air/offer_requests',
        offerRequestData
      )

      // Step 2: Get offers
      const offersResponse = await this.makeRequest<DuffelSearchResponse>(
        'GET',
        `air/offers?offer_request_id=${offerRequest.data.id}`
      )

      monitoring.info('Flight search completed', {
        offers_found: offersResponse.data.length,
        offer_request_id: offerRequest.data.id
      })

      return offersResponse.data
    } catch (error) {
      monitoring.error('Flight search failed', error as Error)
      throw error
    }
  }

  /**
   * Get cheapest flights for inspiration
   */
  async getInspirationOffers(origin: string, maxPrice?: number): Promise<DuffelOffer[]> {
    // For inspiration, we'll search popular destinations from the origin
    const popularDestinations = ['LON', 'PAR', 'NYC', 'TOK', 'SIN', 'DXB', 'LAX', 'MIA']
    const departureDate = new Date()
    departureDate.setDate(departureDate.getDate() + 30) // 30 days from now

    const inspirationOffers: DuffelOffer[] = []

    // Search a few destinations and get the cheapest
    for (const destination of popularDestinations.slice(0, 3)) {
      if (destination === origin) continue

      try {
        const offers = await this.searchFlights({
          origin,
          destination,
          departureDate: departureDate.toISOString().split('T')[0],
          passengers: { adults: 1 },
          cabinClass: 'economy'
        })

        // Get the cheapest offer
        const cheapest = offers
          .filter(offer => !maxPrice || parseFloat(offer.total_amount) <= maxPrice)
          .sort((a, b) => parseFloat(a.total_amount) - parseFloat(b.total_amount))
          [0]

        if (cheapest) {
          inspirationOffers.push(cheapest)
        }
      } catch (error) {
        monitoring.warn('Failed to get inspiration offers for destination', {
          origin,
          destination,
          error: (error as Error).message
        })
      }
    }

    return inspirationOffers.sort((a, b) => parseFloat(a.total_amount) - parseFloat(b.total_amount))
  }

  /**
   * Create booking
   */
  async createBooking(bookingRequest: DuffelBookingRequest): Promise<DuffelBookingResponse> {
    monitoring.info('Creating Duffel booking', {
      offers_count: bookingRequest.selected_offers.length,
      passengers_count: bookingRequest.passengers.length
    })

    try {
      const bookingResponse = await this.makeRequest<DuffelBookingResponse>(
        'POST',
        'air/orders',
        bookingRequest
      )

      monitoring.info('Booking created successfully', {
        booking_id: bookingResponse.data.id,
        reference: bookingResponse.data.reference,
        total_amount: bookingResponse.data.total_amount,
        total_currency: bookingResponse.data.total_currency
      })

      return bookingResponse
    } catch (error) {
      monitoring.error('Booking creation failed', error as Error)
      throw error
    }
  }

  /**
   * Get booking by ID
   */
  async getBooking(bookingId: string): Promise<DuffelBookingResponse> {
    return this.makeRequest<DuffelBookingResponse>('GET', `air/orders/${bookingId}`)
  }

  /**
   * Cancel booking
   */
  async cancelBooking(bookingId: string): Promise<void> {
    await this.makeRequest('POST', `air/orders/${bookingId}/actions/cancel`, {})
    
    monitoring.info('Booking cancelled', { booking_id: bookingId })
  }

  /**
   * Health check - verify Duffel API connectivity
   */
  async healthCheck(): Promise<boolean> {
    try {
      // Try to access the airlines endpoint as a connectivity test
      await this.makeRequest('GET', 'air/airlines?limit=1')
      return true
    } catch (error) {
      monitoring.error('Duffel health check failed', error as Error)
      return false
    }
  }

  /**
   * Get account info and remaining balance
   */
  async getAccountInfo(): Promise<{ balance?: number, currency?: string, environment: string }> {
    try {
      // This would require a specific account endpoint if available
      // For now, return basic info
      return {
        environment: this.config.environment,
        balance: undefined, // Would need specific endpoint
        currency: undefined
      }
    } catch (error) {
      monitoring.warn('Could not fetch account info', { error: (error as Error).message })
      return {
        environment: this.config.environment
      }
    }
  }
}

// Singleton instance
export const duffelClient = new DuffelClient()

export default duffelClient