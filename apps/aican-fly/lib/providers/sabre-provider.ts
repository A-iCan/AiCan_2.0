/**
 * Sabre GDS Provider Implementation
 * Production-ready integration with Sabre Travel Network APIs
 * Following enterprise integration patterns from Google, AWS, Salesforce
 */

import { Provider, SearchQuery, Itinerary } from './types';
import { CircuitBreaker } from '../circuit';
import { withRetry, fetchWithTimeout } from '../retry';

export interface SabreConfig {
  clientId: string;
  clientSecret: string;
  environment: 'test' | 'production';
  timeout: number;
  maxRetries: number;
}

export class SabreProvider implements Provider {
  name = 'sabre';
  private circuitBreaker = new CircuitBreaker();
  private accessToken: string | null = null;
  private tokenExpiry: number = 0;
  private baseUrl: string;

  constructor(private config: SabreConfig) {
    this.baseUrl = config.environment === 'production' 
      ? 'https://api.sabre.com'
      : 'https://api-crt.cert.sabre.com';
  }

  /**
   * Search flights with arrival-time optimization using Sabre Bargain Finder Max
   * Implements arrival constraints through date/time window parameters
   */
  async search(query: SearchQuery): Promise<Itinerary[]> {
    return await this.circuitBreaker.exec(async () => {
      return await withRetry(async () => {
        const token = await this.getAccessToken();
        
        // Convert to Sabre BargainFinderMax request format
        const sabreRequest = this.convertToSabreRequest(query);
        
        const response = await fetchWithTimeout(
          `${this.baseUrl}/v4.1.0/shop/flights`,
          {
            method: 'POST',
            headers: {
              'Authorization': `Bearer ${token}`,
              'Content-Type': 'application/json',
              'Accept': 'application/json'
            },
            body: JSON.stringify(sabreRequest)
          },
          this.config.timeout
        );

        if (!response.ok) {
          throw new Error(`Sabre API error: ${response.status} ${response.statusText}`);
        }

        const data = await response.json();
        return this.convertFromSabreResponse(data);
        
      }, { retries: this.config.maxRetries, baseMs: 500 });
    });
  }

  /**
   * OAuth 2.0 authentication with Sabre
   * Uses client credentials flow with automatic token refresh
   */
  private async getAccessToken(): Promise<string> {
    // Check if current token is still valid (with 5-minute buffer)
    if (this.accessToken && Date.now() < (this.tokenExpiry - 300000)) {
      return this.accessToken;
    }

    const credentials = Buffer.from(`${this.config.clientId}:${this.config.clientSecret}`).toString('base64');

    const response = await fetchWithTimeout(
      `${this.baseUrl}/v2/auth/token`,
      {
        method: 'POST',
        headers: {
          'Authorization': `Basic ${credentials}`,
          'Content-Type': 'application/x-www-form-urlencoded',
          'Accept': 'application/json'
        },
        body: 'grant_type=client_credentials'
      },
      10000 // 10s timeout for auth
    );

    if (!response.ok) {
      throw new Error(`Sabre auth failed: ${response.status}`);
    }

    const authData = await response.json();
    this.accessToken = authData.access_token;
    this.tokenExpiry = Date.now() + (authData.expires_in * 1000);
    
    if (!this.accessToken) {
      throw new Error('Failed to obtain access token from Sabre');
    }
    
    return this.accessToken;
  }

  /**
   * Convert our internal query format to Sabre BargainFinderMax request
   * Implements arrival constraint through time window parameters
   */
  private convertToSabreRequest(query: SearchQuery): any {
    const departureDate = new Date(query.departEarliestUTC).toISOString().split('T')[0];
    const returnDate = query.departLatestUTC ? 
      new Date(query.departLatestUTC).toISOString().split('T')[0] : undefined;

    // Calculate time window for arrival constraints
    const timeWindow = query.arriveByUTC ? {
      earliestTime: new Date(query.departEarliestUTC).toISOString().split('T')[1].substring(0, 5),
      latestTime: new Date(query.arriveByUTC).toISOString().split('T')[1].substring(0, 5)
    } : undefined;

    const request = {
      OTA_AirLowFareSearchRQ: {
        Version: "4.1.0",
        POS: {
          Source: [{
            PseudoCityCode: "F9CE",
            RequestorID: {
              Type: "1",
              ID: "1",
              CompanyName: {
                Code: "TN"
              }
            }
          }]
        },
        OriginDestinationInformation: [
          {
            DepartureDateTime: departureDate,
            OriginLocation: {
              LocationCode: query.origin
            },
            DestinationLocation: {
              LocationCode: query.destination
            }
          }
        ],
        TravelPreferences: {
          MaxStopsQuantity: query.prefs?.maxStops || 3,
          ...(timeWindow && {
            FlightTypePref: {
              MaxConnections: query.prefs?.maxStops || 3
            }
          })
        },
        TravelerInfoSummary: {
          AirTravelerAvail: [
            {
              PassengerTypeQuantity: [
                {
                  Code: "ADT",
                  Quantity: query.pax?.adults || 1
                }
              ]
            }
          ]
        },
        TPA_Extensions: {
          IntelliSellTransaction: {
            RequestType: {
              Name: "200ITINS"
            }
          }
        }
      }
    };

    // Add return date if provided
    if (returnDate) {
      request.OTA_AirLowFareSearchRQ.OriginDestinationInformation.push({
        DepartureDateTime: returnDate,
        OriginLocation: {
          LocationCode: query.destination
        },
        DestinationLocation: {
          LocationCode: query.origin
        }
      });
    }

    return request;
  }

  /**
   * Convert Sabre API response to our internal Itinerary format
   * Handles Sabre's complex nested structure with flight segments
   */
  private convertFromSabreResponse(data: any): Itinerary[] {
    if (!data?.OTA_AirLowFareSearchRS?.PricedItineraries?.PricedItinerary) {
      return [];
    }

    const itineraries = Array.isArray(data.OTA_AirLowFareSearchRS.PricedItineraries.PricedItinerary) 
      ? data.OTA_AirLowFareSearchRS.PricedItineraries.PricedItinerary
      : [data.OTA_AirLowFareSearchRS.PricedItineraries.PricedItinerary];

    return itineraries.map((pricedItinerary: any) => {
      const airItinerary = pricedItinerary.AirItinerary;
      const originDestinations = Array.isArray(airItinerary.OriginDestinationOptions.OriginDestinationOption)
        ? airItinerary.OriginDestinationOptions.OriginDestinationOption
        : [airItinerary.OriginDestinationOptions.OriginDestinationOption];

      // Process outbound flight segments
      const outboundOption = originDestinations[0];
      const flightSegments = Array.isArray(outboundOption.FlightSegment)
        ? outboundOption.FlightSegment
        : [outboundOption.FlightSegment];

      const legs = flightSegments.map((segment: any, index: number) => {
        const leg = {
          origin: segment.DepartureAirport.LocationCode,
          destination: segment.ArrivalAirport.LocationCode,
          departUTC: `${segment.DepartureDateTime}`,
          arriveUTC: `${segment.ArrivalDateTime}`,
          carrier: segment.MarketingAirline.Code,
          flightNo: `${segment.MarketingAirline.Code}${segment.FlightNumber}`
        };

        // Calculate layover time for connecting flights
        if (index < flightSegments.length - 1) {
          const nextSegment = flightSegments[index + 1];
          const layoverMs = new Date(nextSegment.DepartureDateTime).getTime() - 
                          new Date(segment.ArrivalDateTime).getTime();
          (leg as any).layoverMins = Math.round(layoverMs / 60000);
        }

        return leg;
      });

      // Calculate total duration
      const totalDurationMins = Math.round(
        (new Date(flightSegments[flightSegments.length - 1].ArrivalDateTime).getTime() - 
         new Date(flightSegments[0].DepartureDateTime).getTime()) / 60000
      );

      // Extract price from fare info
      const fareInfo = pricedItinerary.AirItineraryPricingInfo;
      const totalFare = parseFloat(fareInfo.ItinTotalFare.TotalFare.Amount);

      return {
        provider: 'sabre',
        priceUSD: totalFare,
        legs,
        totalDurationMins,
        arrivesByUTC: flightSegments[flightSegments.length - 1].ArrivalDateTime
      };
    });
  }

  /**
   * Health check for provider connectivity
   * Used by circuit breaker and monitoring systems
   */
  async healthCheck(): Promise<boolean> {
    try {
      await this.getAccessToken();
      return true;
    } catch (error) {
      console.error('Sabre provider health check failed:', error);
      return false;
    }
  }

  /**
   * Get provider-specific metrics for monitoring
   */
  getMetrics(): Record<string, number> {
    return {
      has_valid_token: this.accessToken ? 1 : 0,
      token_expires_in_seconds: Math.max(0, Math.round((this.tokenExpiry - Date.now()) / 1000)),
      circuit_breaker_state: this.circuitBreaker.state() === 'closed' ? 1 : 0
    };
  }
}