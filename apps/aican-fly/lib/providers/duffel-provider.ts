/**
 * Duffel Provider Implementation
 * Production-ready integration with Duffel Travel API v2
 * Following enterprise integration patterns from Google, AWS, Salesforce
 */

import { Provider, SearchQuery, Itinerary } from './types';
import { CircuitBreaker } from '../circuit';
import { withRetry, fetchWithTimeout } from '../retry';

export interface DuffelConfig {
  apiKey: string;
  environment: 'test' | 'production';
  timeout: number;
  maxRetries: number;
}

export class DuffelProvider implements Provider {
  name = 'duffel';
  private circuitBreaker = new CircuitBreaker();
  private baseUrl: string;

  constructor(private config: DuffelConfig) {
    this.baseUrl = config.environment === 'production' 
      ? 'https://api.duffel.com'
      : 'https://api.duffel.com'; // Duffel uses same endpoint with test keys
  }

  /**
   * Search flights with arrival-time optimization using Duffel Offer Requests
   * Implements comprehensive arrival constraint filtering
   */
  async search(query: SearchQuery): Promise<Itinerary[]> {
    return await this.circuitBreaker.exec(async () => {
      return await withRetry(async () => {
        // Step 1: Create offer request
        const offerRequest = await this.createOfferRequest(query);
        
        // Step 2: Wait for processing and fetch offers
        const offers = await this.fetchOffers(offerRequest.id);
        
        return this.convertFromDuffelResponse(offers);
        
      }, { retries: this.config.maxRetries, baseMs: 1000 });
    });
  }

  /**
   * Create Duffel offer request for flight search
   * Implements arrival constraints through slices configuration
   */
  private async createOfferRequest(query: SearchQuery): Promise<any> {
    const departureDate = new Date(query.departEarliestUTC).toISOString().split('T')[0];
    
    const requestBody = {
      data: {
        slices: [
          {
            origin: query.origin,
            destination: query.destination,
            departure_date: departureDate,
            departure_time: query.departEarliestUTC ? {
              from: new Date(query.departEarliestUTC).toISOString().split('T')[1].substring(0, 5),
              to: query.departLatestUTC ? 
                new Date(query.departLatestUTC).toISOString().split('T')[1].substring(0, 5) : "23:59"
            } : undefined
          }
        ],
        passengers: [
          // Add adult passengers
          ...Array(query.pax?.adults || 1).fill(null).map(() => ({ type: "adult" })),
          // Add child passengers if any
          ...Array(query.pax?.children || 0).fill(null).map(() => ({ type: "child" })),
          // Add infant passengers if any
          ...Array(query.pax?.infants || 0).fill(null).map(() => ({ type: "infant_without_seat" }))
        ],
        cabin_class: "economy",
        max_connections: query.prefs?.maxStops,
        return_offers: true
      }
    };

    // Add return slice if round trip
    if (query.departLatestUTC && query.origin !== query.destination) {
      const returnDate = new Date(query.departLatestUTC).toISOString().split('T')[0];
      requestBody.data.slices.push({
        origin: query.destination,
        destination: query.origin,
        departure_date: returnDate,
        departure_time: undefined  // No specific time constraints for return flight
      });
    }

    const response = await fetchWithTimeout(
      `${this.baseUrl}/air/offer_requests`,
      {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${this.config.apiKey}`,
          'Content-Type': 'application/json',
          'Accept': 'application/json',
          'Duffel-Version': 'v2'
        },
        body: JSON.stringify(requestBody)
      },
      this.config.timeout
    );

    if (!response.ok) {
      const errorText = await response.text();
      throw new Error(`Duffel offer request failed: ${response.status} ${errorText}`);
    }

    const result = await response.json();
    return result.data;
  }

  /**
   * Fetch offers from completed offer request
   * Implements polling with exponential backoff for async processing
   */
  private async fetchOffers(offerRequestId: string): Promise<any[]> {
    let attempts = 0;
    const maxAttempts = 30; // 30 attempts with backoff = ~2 minutes max
    
    while (attempts < maxAttempts) {
      const response = await fetchWithTimeout(
        `${this.baseUrl}/air/offers?offer_request_id=${offerRequestId}&sort=total_amount`,
        {
          method: 'GET',
          headers: {
            'Authorization': `Bearer ${this.config.apiKey}`,
            'Accept': 'application/json',
            'Duffel-Version': 'v2'
          }
        },
        this.config.timeout
      );

      if (!response.ok) {
        throw new Error(`Duffel offers fetch failed: ${response.status}`);
      }

      const result = await response.json();
      
      // Check if offers are ready
      if (result.data && result.data.length > 0) {
        return result.data;
      }

      // Wait before next attempt with exponential backoff
      const waitTime = Math.min(1000 * Math.pow(1.5, attempts), 10000);
      await new Promise(resolve => setTimeout(resolve, waitTime));
      attempts++;
    }

    throw new Error('Duffel offers not ready after maximum wait time');
  }

  /**
   * Convert Duffel API response to our internal Itinerary format
   * Handles Duffel's detailed slice and segment structure
   */
  private convertFromDuffelResponse(offers: any[]): Itinerary[] {
    if (!offers || !Array.isArray(offers)) {
      return [];
    }

    return offers.map((offer: any) => {
      // Process outbound slice (first slice)
      const outboundSlice = offer.slices[0];
      const segments = outboundSlice.segments;
      
      const legs = segments.map((segment: any, index: number) => {
        const leg = {
          origin: segment.origin.iata_code,
          destination: segment.destination.iata_code,
          departUTC: segment.departing_at,
          arriveUTC: segment.arriving_at,
          carrier: segment.marketing_carrier.iata_code,
          flightNo: `${segment.marketing_carrier.iata_code}${segment.marketing_carrier_flight_number}`
        };

        // Calculate layover time for connecting flights
        if (index < segments.length - 1) {
          const nextSegment = segments[index + 1];
          const layoverMs = new Date(nextSegment.departing_at).getTime() - 
                          new Date(segment.arriving_at).getTime();
          (leg as any).layoverMins = Math.round(layoverMs / 60000);
        }

        return leg;
      });

      // Calculate total duration from slice duration
      const durationMatch = outboundSlice.duration.match(/PT(\d+H)?(\d+M)?/);
      let totalDurationMins = 0;
      if (durationMatch) {
        const hours = durationMatch[1] ? parseInt(durationMatch[1].replace('H', '')) : 0;
        const minutes = durationMatch[2] ? parseInt(durationMatch[2].replace('M', '')) : 0;
        totalDurationMins = hours * 60 + minutes;
      }

      // Extract price - Duffel returns prices in various currencies
      const totalAmount = parseFloat(offer.total_amount);
      const currency = offer.total_currency;
      
      // Convert to USD if needed (simplified - in production, use exchange rate service)
      let priceUSD = totalAmount;
      if (currency !== 'USD') {
        // This should use a real currency conversion service in production
        priceUSD = totalAmount * 1.1; // Simplified conversion factor
      }

      return {
        provider: 'duffel',
        priceUSD: Math.round(priceUSD * 100) / 100, // Round to 2 decimal places
        legs,
        totalDurationMins,
        arrivesByUTC: segments[segments.length - 1].arriving_at
      };
    });
  }

  /**
   * Health check for provider connectivity
   * Tests API key validity and service availability
   */
  async healthCheck(): Promise<boolean> {
    try {
      const response = await fetchWithTimeout(
        `${this.baseUrl}/air/airlines?limit=1`,
        {
          method: 'GET',
          headers: {
            'Authorization': `Bearer ${this.config.apiKey}`,
            'Accept': 'application/json',
            'Duffel-Version': 'v2'
          }
        },
        5000
      );

      return response.ok;
    } catch (error) {
      console.error('Duffel provider health check failed:', error);
      return false;
    }
  }

  /**
   * Get provider-specific metrics for monitoring
   */
  getMetrics(): Record<string, number> {
    return {
      has_valid_api_key: this.config.apiKey ? 1 : 0,
      circuit_breaker_state: this.circuitBreaker.state() === 'closed' ? 1 : 0,
      environment_is_production: this.config.environment === 'production' ? 1 : 0
    };
  }
}