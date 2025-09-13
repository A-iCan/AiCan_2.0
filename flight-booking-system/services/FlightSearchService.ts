// T3 DevAge Implementation - Flight Search Service
// SOLID Principles: Single Responsibility + Dependency Inversion

import { 
  IFlightSearchService, 
  IFlightDataProvider, 
  SearchCriteria, 
  Flight, 
  FlightDetails 
} from '../architecture/interfaces';

export class FlightSearchService implements IFlightSearchService {
  private dataProvider: IFlightDataProvider;
  private cacheService: ICacheService;
  private logger: ILogger;

  constructor(
    dataProvider: IFlightDataProvider,
    cacheService: ICacheService,
    logger: ILogger
  ) {
    // Dependency Inversion: Depend on abstractions
    this.dataProvider = dataProvider;
    this.cacheService = cacheService;
    this.logger = logger;
  }

  // Single Responsibility: Only handles flight search logic
  async searchFlights(criteria: SearchCriteria): Promise<Flight[]> {
    try {
      this.logger.info('Starting flight search', { criteria });

      // Check cache first (performance optimization)
      const cacheKey = this.generateCacheKey(criteria);
      const cachedResults = await this.cacheService.get(cacheKey);
      
      if (cachedResults) {
        this.logger.info('Returning cached results');
        return cachedResults;
      }

      // Fetch from data provider
      const searchParams = this.mapCriteriaToParams(criteria);
      const rawFlights = await this.dataProvider.fetchFlights(searchParams);
      
      // Transform and filter results
      const flights = this.transformRawFlights(rawFlights);
      const filteredFlights = this.applyFilters(flights, criteria);
      const sortedFlights = this.sortByPrice(filteredFlights);

      // Cache results for 5 minutes
      await this.cacheService.set(cacheKey, sortedFlights, 300);

      this.logger.info('Flight search completed', { 
        resultsCount: sortedFlights.length 
      });

      return sortedFlights;
    } catch (error) {
      this.logger.error('Flight search failed', { error, criteria });
      throw new FlightSearchError('Search operation failed', error);
    }
  }

  async getFlightDetails(flightId: string): Promise<FlightDetails> {
    try {
      this.logger.info('Fetching flight details', { flightId });

      // Validate flight availability first
      const isAvailable = await this.dataProvider.validateFlightAvailability(flightId);
      if (!isAvailable) {
        throw new FlightNotFoundError(`Flight ${flightId} not available`);
      }

      // Get detailed flight information
      const flightDetails = await this.dataProvider.fetchFlightDetails(flightId);
      
      this.logger.info('Flight details retrieved', { flightId });
      return flightDetails;
    } catch (error) {
      this.logger.error('Failed to get flight details', { error, flightId });
      throw error;
    }
  }

  // Private helper methods (Single Responsibility)
  private generateCacheKey(criteria: SearchCriteria): string {
    return `flights:${criteria.origin}:${criteria.destination}:${criteria.departureDate}:${criteria.passengers}`;
  }

  private mapCriteriaToParams(criteria: SearchCriteria): FlightSearchParams {
    return {
      origin: criteria.origin,
      destination: criteria.destination,
      departureDate: criteria.departureDate,
      returnDate: criteria.returnDate,
      passengers: criteria.passengers,
      cabinClass: criteria.class
    };
  }

  private transformRawFlights(rawFlights: RawFlightData[]): Flight[] {
    return rawFlights.map(raw => ({
      id: raw.flightId,
      airline: raw.carrierName,
      flightNumber: raw.flightNum,
      origin: {
        code: raw.originCode,
        name: raw.originName,
        city: raw.originCity
      },
      destination: {
        code: raw.destCode,
        name: raw.destName,
        city: raw.destCity
      },
      departure: new Date(raw.departureTime),
      arrival: new Date(raw.arrivalTime),
      price: raw.totalPrice,
      availableSeats: raw.seatsAvailable,
      aircraft: raw.aircraftType
    }));
  }

  private applyFilters(flights: Flight[], criteria: SearchCriteria): Flight[] {
    return flights.filter(flight => 
      flight.availableSeats >= criteria.passengers &&
      flight.price > 0
    );
  }

  private sortByPrice(flights: Flight[]): Flight[] {
    return flights.sort((a, b) => a.price - b.price);
  }
}

// Custom error classes (Single Responsibility)
export class FlightSearchError extends Error {
  constructor(message: string, public originalError?: Error) {
    super(message);
    this.name = 'FlightSearchError';
  }
}

export class FlightNotFoundError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'FlightNotFoundError';
  }
}

// Supporting interfaces
interface ICacheService {
  get(key: string): Promise<any>;
  set(key: string, value: any, ttl: number): Promise<void>;
}

interface ILogger {
  info(message: string, meta?: any): void;
  error(message: string, meta?: any): void;
}

interface FlightSearchParams {
  origin: string;
  destination: string;
  departureDate: string;
  returnDate?: string;
  passengers: number;
  cabinClass: string;
}

interface RawFlightData {
  flightId: string;
  carrierName: string;
  flightNum: string;
  originCode: string;
  originName: string;
  originCity: string;
  destCode: string;
  destName: string;
  destCity: string;
  departureTime: string;
  arrivalTime: string;
  totalPrice: number;
  seatsAvailable: number;
  aircraftType: string;
}