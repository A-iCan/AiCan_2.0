import Amadeus from 'amadeus';
import { logger } from '../utils/logger';
import { redisClient } from '../cache/redis';

const amadeus = new Amadeus({
  clientId: process.env.AMADEUS_API_KEY!,
  clientSecret: process.env.AMADEUS_API_SECRET!,
  hostname: process.env.NODE_ENV === 'production' ? 'production' : 'test'
});

export interface FlightSearchParams {
  origin: string;
  destination: string;
  departureDate: string;
  returnDate?: string;
  adults: number;
  children?: number;
  travelClass?: 'ECONOMY' | 'PREMIUM_ECONOMY' | 'BUSINESS' | 'FIRST';
  nonStop?: boolean;
  maxPrice?: number;
}

export interface Flight {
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
  availableSeats: number;
  travelClass: string;
  stops: number;
}

export class FlightSearchService {
  async searchFlights(params: FlightSearchParams): Promise<Flight[]> {
    const cacheKey = `flights:${JSON.stringify(params)}`;

    // Check cache first
    const cached = await redisClient.get(cacheKey);
    if (cached) {
      logger.info('Returning cached flight results');
      return JSON.parse(cached);
    }

    try {
      const response = await amadeus.shopping.flightOffersSearch.get({
        originLocationCode: params.origin,
        destinationLocationCode: params.destination,
        departureDate: params.departureDate,
        returnDate: params.returnDate,
        adults: params.adults,
        children: params.children || 0,
        travelClass: params.travelClass || 'ECONOMY',
        nonStop: params.nonStop || false,
        maxPrice: params.maxPrice,
        max: 50
      });

      const flights = this.transformAmadeusResponse(response.data);

      // Cache for 5 minutes
      await redisClient.setex(cacheKey, 300, JSON.stringify(flights));

      logger.info(`Found ${flights.length} flights`);
      return flights;
    } catch (error) {
      logger.error('Flight search failed:', error);
      throw new Error('Failed to search flights');
    }
  }

  async getFlightDetails(flightId: string): Promise<Flight | null> {
    const cacheKey = `flight:${flightId}`;

    const cached = await redisClient.get(cacheKey);
    if (cached) {
      return JSON.parse(cached);
    }

    try {
      const response = await amadeus.shopping.flightOffer(flightId).get();
      const flight = this.transformSingleFlight(response.data);

      // Cache for 10 minutes
      await redisClient.setex(cacheKey, 600, JSON.stringify(flight));

      return flight;
    } catch (error) {
      logger.error('Flight details retrieval failed:', error);
      return null;
    }
  }

  async checkSeatAvailability(flightId: string, seatCount: number): Promise<boolean> {
    try {
      const response = await amadeus.shopping.seatmaps.get({
        'flight-orderId': flightId
      });

      const availableSeats = response.data[0]?.deckConfiguration?.availableSeats || 0;
      return availableSeats >= seatCount;
    } catch (error) {
      logger.error('Seat availability check failed:', error);
      return false;
    }
  }

  private transformAmadeusResponse(data: any[]): Flight[] {
    return data.map(offer => ({
      id: offer.id,
      airline: offer.validatingAirlineCodes[0],
      flightNumber: offer.itineraries[0].segments[0].carrierCode + offer.itineraries[0].segments[0].number,
      origin: offer.itineraries[0].segments[0].departure.iataCode,
      destination: offer.itineraries[0].segments.slice(-1)[0].arrival.iataCode,
      departureTime: offer.itineraries[0].segments[0].departure.at,
      arrivalTime: offer.itineraries[0].segments.slice(-1)[0].arrival.at,
      duration: offer.itineraries[0].duration,
      price: parseFloat(offer.price.total),
      currency: offer.price.currency,
      availableSeats: offer.numberOfBookableSeats || 9,
      travelClass: offer.travelerPricings[0].fareDetailsBySegment[0].cabin,
      stops: offer.itineraries[0].segments.length - 1
    }));
  }

  private transformSingleFlight(data: any): Flight {
    return this.transformAmadeusResponse([data])[0];
  }
}

export const flightSearchService = new FlightSearchService();