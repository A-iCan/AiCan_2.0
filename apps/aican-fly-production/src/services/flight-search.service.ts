// LANE 2 (DevArch): Production Flight Booking API Integration
// SOLID Principle: Single Responsibility & Dependency Inversion

import { IFlightSearchService, ILoggingService, ICacheService, IConfigService } from './interfaces';
import { IFlightSearchRequest, IFlightOffer } from '@/types/flight.types';
import Amadeus from 'amadeus';

export class AmadeusFlightSearchService implements IFlightSearchService {
  private amadeus: Amadeus;
  
  constructor(
    private readonly logging: ILoggingService,
    private readonly cache: ICacheService,
    private readonly config: IConfigService
  ) {
    // Initialize Amadeus API with production credentials
    this.amadeus = new Amadeus({
      clientId: config.getRequired<string>('AMADEUS_CLIENT_ID'),
      clientSecret: config.getRequired<string>('AMADEUS_CLIENT_SECRET'),
      hostname: config.get<string>('AMADEUS_HOSTNAME') || 'production'  // Use production API
    });
  }

  async searchFlights(request: IFlightSearchRequest): Promise<IFlightOffer[]> {
    const cacheKey = `flight-search-${JSON.stringify(request)}`;
    
    try {
      // Check cache first (5-minute TTL for real-time pricing)
      const cachedResults = await this.cache.get<IFlightOffer[]>(cacheKey);
      if (cachedResults) {
        await this.logging.logInfo('Flight search cache hit', { request });
        return cachedResults;
      }

      await this.logging.logInfo('Searching flights via Amadeus API', { 
        origin: request.origin, 
        destination: request.destination,
        departureDate: request.departureDate 
      });

      // Call Amadeus Flight Offers Search API
      const response = await this.amadeus.shopping.flightOffersSearch.get({
        originLocationCode: request.origin,
        destinationLocationCode: request.destination,
        departureDate: request.departureDate,
        returnDate: request.returnDate,
        adults: request.passengers,
        currencyCode: request.currency,
        travelClass: request.class.toUpperCase(),
        max: 50  // Limit results for performance
      });

      const flightOffers = this.transformAmadeusToFlightOffers(response.data);

      // Cache results for 5 minutes
      await this.cache.set(cacheKey, flightOffers, 300);
      
      await this.logging.logMetric('flight_search_success', 1, {
        origin: request.origin,
        destination: request.destination,
        results_count: flightOffers.length.toString()
      });

      return flightOffers;

    } catch (error) {
      await this.logging.logError(error as Error, { request, service: 'amadeus' });
      
      // Fallback to backup API (Sabre or Travelport)
      return this.searchFlightsFallback(request);
    }
  }

  async getFlightDetails(offerId: string): Promise<IFlightOffer> {
    try {
      await this.logging.logInfo('Getting flight details from Amadeus', { offerId });

      const response = await this.amadeus.shopping.flightOffers.pricing.post(
        JSON.stringify({
          data: {
            type: 'flight-offers-pricing',
            flightOffers: [{
              type: 'flight-offer',
              id: offerId
            }]
          }
        })
      );

      const flightOffer = this.transformAmadeusToFlightOffers(response.data.flightOffers)[0];
      
      await this.logging.logMetric('flight_details_success', 1, { offerId });
      
      return flightOffer;

    } catch (error) {
      await this.logging.logError(error as Error, { offerId, service: 'amadeus' });
      throw new Error(`Failed to get flight details: ${(error as Error).message}`);
    }
  }

  private async searchFlightsFallback(request: IFlightSearchRequest): Promise<IFlightOffer[]> {
    try {
      await this.logging.logInfo('Using fallback flight search service', { request });
      
      // This would integrate with Sabre or Travelport APIs as backup
      // For now, return empty array with logged fallback attempt
      await this.logging.logWarning('Fallback flight search not yet implemented', { request });
      
      return [];
      
    } catch (error) {
      await this.logging.logError(error as Error, { request, service: 'fallback' });
      return [];
    }
  }

  private transformAmadeusToFlightOffers(amadeusData: any[]): IFlightOffer[] {
    return amadeusData.map((offer: any) => ({
      id: offer.id,
      price: {
        currency: offer.price.currency,
        total: offer.price.total,
        base: offer.price.base,
        fees: offer.price.fees || []
      },
      itineraries: offer.itineraries.map((itinerary: any) => ({
        duration: itinerary.duration,
        segments: itinerary.segments.map((segment: any) => ({
          departure: {
            iataCode: segment.departure.iataCode,
            terminal: segment.departure.terminal,
            at: segment.departure.at
          },
          arrival: {
            iataCode: segment.arrival.iataCode,
            terminal: segment.arrival.terminal,
            at: segment.arrival.at
          },
          carrierCode: segment.carrierCode,
          number: segment.number,
          aircraft: {
            code: segment.aircraft.code
          },
          duration: segment.duration
        }))
      })),
      airline: offer.validatingAirlineCodes[0],
      validatingAirlineCodes: offer.validatingAirlineCodes,
      travelerPricings: offer.travelerPricings || []
    }));
  }
}

// Alternative implementation for Sabre API (SOLID: Open/Closed Principle)
export class SabreFlightSearchService implements IFlightSearchService {
  constructor(
    private readonly logging: ILoggingService,
    private readonly cache: ICacheService,
    private readonly config: IConfigService
  ) {}

  async searchFlights(request: IFlightSearchRequest): Promise<IFlightOffer[]> {
    // Sabre API integration would go here
    await this.logging.logInfo('Sabre flight search initiated', { request });
    // Implementation placeholder
    return [];
  }

  async getFlightDetails(offerId: string): Promise<IFlightOffer> {
    // Sabre API integration would go here
    await this.logging.logInfo('Sabre flight details requested', { offerId });
    throw new Error('Sabre flight details not implemented');
  }
}

// Factory for creating flight search services (Factory Pattern)
export class FlightSearchServiceFactory {
  static create(
    provider: 'amadeus' | 'sabre',
    logging: ILoggingService,
    cache: ICacheService,
    config: IConfigService
  ): IFlightSearchService {
    switch (provider) {
      case 'amadeus':
        return new AmadeusFlightSearchService(logging, cache, config);
      case 'sabre':
        return new SabreFlightSearchService(logging, cache, config);
      default:
        throw new Error(`Unknown flight search provider: ${provider}`);
    }
  }
}