// Enhanced Flight Search Service with Arrival-By Search
// SOLID Principles: Single Responsibility + Dependency Inversion + Interface Segregation

import {
  IFlightSearchService,
  IFlightDataProvider,
  SearchCriteria,
  Flight,
  FlightDetails
} from '../architecture/interfaces';

// Enhanced search criteria with arrival time support
export interface EnhancedSearchCriteria extends SearchCriteria {
  arrivalBy?: string; // ISO date string for "arrive by" time
  searchMode?: 'departure' | 'arrival'; // Default is 'departure'
  maxStops?: number;
  preferredAirlines?: string[];
  priceRange?: {
    min: number;
    max: number;
  };
}

// Interface for enhanced search service
export interface IEnhancedFlightSearchService extends IFlightSearchService {
  searchByArrival(criteria: EnhancedSearchCriteria): Promise<Flight[]>;
  searchWithFilters(criteria: EnhancedSearchCriteria): Promise<Flight[]>;
  getOptimalFlightsForArrival(destination: string, arrivalBy: string): Promise<Flight[]>;
}

// Interface for arrival time calculator
interface IArrivalTimeCalculator {
  calculateLatestDeparture(arrivalBy: Date, flightDuration: number): Date;
  estimateFlightDuration(origin: string, destination: string): number;
}

// Interface for flight ranker
interface IFlightRanker {
  rankByArrivalProximity(flights: Flight[], targetArrival: Date): Flight[];
  rankByPrice(flights: Flight[]): Flight[];
  rankByCombinedScore(flights: Flight[], weights: RankingWeights): Flight[];
}

interface RankingWeights {
  price: number;
  arrivalTime: number;
  airline: number;
  duration: number;
}

// Enhanced Flight with additional metadata
interface EnhancedFlight extends Flight {
  duration: number; // in minutes
  stops: number;
  arrivalScore?: number; // Score based on arrival time preference
  priceScore?: number;
  overallScore?: number;
}

export class EnhancedFlightSearchService implements IEnhancedFlightSearchService {
  private dataProvider: IFlightDataProvider;
  private cacheService: ICacheService;
  private logger: ILogger;
  private arrivalCalculator: IArrivalTimeCalculator;
  private flightRanker: IFlightRanker;

  constructor(
    dataProvider: IFlightDataProvider,
    cacheService: ICacheService,
    logger: ILogger,
    arrivalCalculator: IArrivalTimeCalculator,
    flightRanker: IFlightRanker
  ) {
    // Dependency Inversion: Depend on abstractions
    this.dataProvider = dataProvider;
    this.cacheService = cacheService;
    this.logger = logger;
    this.arrivalCalculator = arrivalCalculator;
    this.flightRanker = flightRanker;
  }

  // Standard search by departure time (backward compatible)
  async searchFlights(criteria: SearchCriteria): Promise<Flight[]> {
    return this.searchWithFilters({ ...criteria, searchMode: 'departure' });
  }

  // Enhanced search by arrival time
  async searchByArrival(criteria: EnhancedSearchCriteria): Promise<Flight[]> {
    try {
      this.logger.info('Starting arrival-based flight search', { criteria });

      if (!criteria.arrivalBy) {
        throw new Error('arrivalBy time is required for arrival-based search');
      }

      const arrivalTarget = new Date(criteria.arrivalBy);
      const estimatedDuration = this.arrivalCalculator.estimateFlightDuration(
        criteria.origin,
        criteria.destination
      );

      // Calculate latest acceptable departure time
      const latestDeparture = this.arrivalCalculator.calculateLatestDeparture(
        arrivalTarget,
        estimatedDuration
      );

      // Search for flights departing before the calculated time
      const searchWindow = this.createArrivalSearchWindow(latestDeparture, criteria);
      const flights = await this.fetchFlightsInWindow(searchWindow);

      // Filter flights that arrive before target time
      const eligibleFlights = this.filterByArrivalTime(flights, arrivalTarget);

      // Rank flights by arrival proximity and other factors
      const rankedFlights = this.rankFlightsByArrival(eligibleFlights, arrivalTarget, criteria);

      this.logger.info('Arrival-based search completed', {
        targetArrival: criteria.arrivalBy,
        resultsCount: rankedFlights.length
      });

      return rankedFlights;
    } catch (error) {
      this.logger.error('Arrival-based search failed', { error, criteria });
      throw new FlightSearchError('Arrival search operation failed', error);
    }
  }

  // Search with advanced filters
  async searchWithFilters(criteria: EnhancedSearchCriteria): Promise<Flight[]> {
    try {
      this.logger.info('Starting filtered flight search', { criteria });

      // Check cache first
      const cacheKey = this.generateEnhancedCacheKey(criteria);
      const cachedResults = await this.cacheService.get(cacheKey);

      if (cachedResults) {
        this.logger.info('Returning cached filtered results');
        return cachedResults;
      }

      // Determine search mode
      let flights: Flight[];
      if (criteria.searchMode === 'arrival' && criteria.arrivalBy) {
        flights = await this.searchByArrival(criteria);
      } else {
        // Standard departure-based search
        const searchParams = this.mapCriteriaToParams(criteria);
        const rawFlights = await this.dataProvider.fetchFlights(searchParams);
        flights = this.transformRawFlights(rawFlights);
      }

      // Apply additional filters
      let filteredFlights = this.applyEnhancedFilters(flights, criteria);

      // Apply sorting based on criteria
      filteredFlights = this.applySorting(filteredFlights, criteria);

      // Cache results for 5 minutes
      await this.cacheService.set(cacheKey, filteredFlights, 300);

      this.logger.info('Filtered search completed', {
        resultsCount: filteredFlights.length
      });

      return filteredFlights;
    } catch (error) {
      this.logger.error('Filtered search failed', { error, criteria });
      throw error;
    }
  }

  // Get optimal flights for arriving by a specific time
  async getOptimalFlightsForArrival(
    destination: string,
    arrivalBy: string
  ): Promise<Flight[]> {
    try {
      this.logger.info('Finding optimal flights for arrival', {
        destination,
        arrivalBy
      });

      // Get major origin airports (this would normally come from user location/preferences)
      const origins = await this.getCommonOrigins();
      const arrivalTarget = new Date(arrivalBy);
      const allFlights: EnhancedFlight[] = [];

      // Search from multiple origins
      for (const origin of origins) {
        const criteria: EnhancedSearchCriteria = {
          origin,
          destination,
          arrivalBy,
          searchMode: 'arrival',
          departureDate: '', // Will be calculated
          passengers: 1,
          class: 'economy'
        };

        const flights = await this.searchByArrival(criteria);
        allFlights.push(...(flights as EnhancedFlight[]));
      }

      // Rank by combined score (arrival time, price, duration)
      const weights: RankingWeights = {
        arrivalTime: 0.4,
        price: 0.3,
        duration: 0.2,
        airline: 0.1
      };

      const rankedFlights = this.flightRanker.rankByCombinedScore(
        allFlights,
        weights
      );

      // Return top 10 optimal flights
      return rankedFlights.slice(0, 10);
    } catch (error) {
      this.logger.error('Failed to find optimal arrival flights', {
        error,
        destination,
        arrivalBy
      });
      throw error;
    }
  }

  async getFlightDetails(flightId: string): Promise<FlightDetails> {
    try {
      this.logger.info('Fetching flight details', { flightId });

      const isAvailable = await this.dataProvider.validateFlightAvailability(flightId);
      if (!isAvailable) {
        throw new FlightNotFoundError(`Flight ${flightId} not available`);
      }

      const flightDetails = await this.dataProvider.fetchFlightDetails(flightId);

      this.logger.info('Flight details retrieved', { flightId });
      return flightDetails;
    } catch (error) {
      this.logger.error('Failed to get flight details', { error, flightId });
      throw error;
    }
  }

  // Private helper methods
  private createArrivalSearchWindow(
    latestDeparture: Date,
    criteria: EnhancedSearchCriteria
  ): EnhancedSearchCriteria {
    const windowStart = new Date(latestDeparture);
    windowStart.setHours(windowStart.getHours() - 24); // Search 24 hours before latest departure

    return {
      ...criteria,
      departureDate: windowStart.toISOString(),
      searchMode: 'departure'
    };
  }

  private async fetchFlightsInWindow(
    searchWindow: EnhancedSearchCriteria
  ): Promise<EnhancedFlight[]> {
    const searchParams = this.mapCriteriaToParams(searchWindow);
    const rawFlights = await this.dataProvider.fetchFlights(searchParams);
    return this.transformToEnhancedFlights(rawFlights);
  }

  private filterByArrivalTime(
    flights: EnhancedFlight[],
    targetArrival: Date
  ): EnhancedFlight[] {
    return flights.filter(flight => {
      const flightArrival = new Date(flight.arrival);
      return flightArrival <= targetArrival;
    });
  }

  private rankFlightsByArrival(
    flights: EnhancedFlight[],
    targetArrival: Date,
    criteria: EnhancedSearchCriteria
  ): Flight[] {
    // Calculate arrival scores
    const scoredFlights = flights.map(flight => {
      const arrivalDiff = Math.abs(
        targetArrival.getTime() - flight.arrival.getTime()
      );
      const arrivalScore = 1 / (1 + arrivalDiff / 3600000); // Normalize by hour

      return {
        ...flight,
        arrivalScore,
        priceScore: 1 / (1 + flight.price / 1000)
      };
    });

    // Sort by combined score
    return scoredFlights.sort((a, b) => {
      const scoreA = (a.arrivalScore || 0) * 0.6 + (a.priceScore || 0) * 0.4;
      const scoreB = (b.arrivalScore || 0) * 0.6 + (b.priceScore || 0) * 0.4;
      return scoreB - scoreA;
    });
  }

  private applyEnhancedFilters(
    flights: Flight[],
    criteria: EnhancedSearchCriteria
  ): Flight[] {
    let filtered = [...flights];

    // Filter by price range
    if (criteria.priceRange) {
      filtered = filtered.filter(
        f => f.price >= criteria.priceRange!.min &&
             f.price <= criteria.priceRange!.max
      );
    }

    // Filter by preferred airlines
    if (criteria.preferredAirlines && criteria.preferredAirlines.length > 0) {
      filtered = filtered.filter(
        f => criteria.preferredAirlines!.includes(f.airline)
      );
    }

    // Filter by max stops
    if (criteria.maxStops !== undefined) {
      filtered = filtered.filter(
        f => (f as any).stops <= criteria.maxStops!
      );
    }

    // Filter by available seats
    filtered = filtered.filter(
      f => f.availableSeats >= criteria.passengers
    );

    return filtered;
  }

  private applySorting(
    flights: Flight[],
    criteria: EnhancedSearchCriteria
  ): Flight[] {
    if (criteria.searchMode === 'arrival') {
      // Already sorted by arrival proximity
      return flights;
    }

    // Default sort by price
    return flights.sort((a, b) => a.price - b.price);
  }

  private generateEnhancedCacheKey(criteria: EnhancedSearchCriteria): string {
    const base = `flights:${criteria.origin}:${criteria.destination}`;
    const mode = criteria.searchMode || 'departure';
    const time = criteria.arrivalBy || criteria.departureDate;
    const filters = JSON.stringify({
      maxStops: criteria.maxStops,
      priceRange: criteria.priceRange,
      airlines: criteria.preferredAirlines
    });

    return `${base}:${mode}:${time}:${criteria.passengers}:${filters}`;
  }

  private mapCriteriaToParams(criteria: EnhancedSearchCriteria): FlightSearchParams {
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

  private transformToEnhancedFlights(rawFlights: RawFlightData[]): EnhancedFlight[] {
    return rawFlights.map(raw => {
      const departure = new Date(raw.departureTime);
      const arrival = new Date(raw.arrivalTime);
      const duration = (arrival.getTime() - departure.getTime()) / 60000; // minutes

      return {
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
        departure,
        arrival,
        price: raw.totalPrice,
        availableSeats: raw.seatsAvailable,
        aircraft: raw.aircraftType,
        duration,
        stops: raw.stops || 0
      };
    });
  }

  private async getCommonOrigins(): Promise<string[]> {
    // This would normally be determined by user location or preferences
    return ['JFK', 'LAX', 'ORD', 'ATL', 'DFW'];
  }
}

// Arrival Time Calculator Implementation
export class ArrivalTimeCalculator implements IArrivalTimeCalculator {
  private flightDurations: Map<string, number> = new Map();

  calculateLatestDeparture(arrivalBy: Date, flightDuration: number): Date {
    const latestDeparture = new Date(arrivalBy);
    latestDeparture.setMinutes(
      latestDeparture.getMinutes() - flightDuration - 60 // Add 1 hour buffer
    );
    return latestDeparture;
  }

  estimateFlightDuration(origin: string, destination: string): number {
    const routeKey = `${origin}-${destination}`;

    // Check cached durations
    if (this.flightDurations.has(routeKey)) {
      return this.flightDurations.get(routeKey)!;
    }

    // Estimate based on common routes (in minutes)
    const estimates: { [key: string]: number } = {
      'JFK-LAX': 360,
      'LAX-JFK': 330,
      'ORD-ATL': 150,
      'ATL-ORD': 150,
      'DFW-SEA': 240,
      'SEA-DFW': 240
    };

    const duration = estimates[routeKey] || 180; // Default 3 hours
    this.flightDurations.set(routeKey, duration);

    return duration;
  }
}

// Flight Ranker Implementation
export class FlightRanker implements IFlightRanker {
  rankByArrivalProximity(flights: Flight[], targetArrival: Date): Flight[] {
    return flights.sort((a, b) => {
      const diffA = Math.abs(targetArrival.getTime() - a.arrival.getTime());
      const diffB = Math.abs(targetArrival.getTime() - b.arrival.getTime());
      return diffA - diffB;
    });
  }

  rankByPrice(flights: Flight[]): Flight[] {
    return flights.sort((a, b) => a.price - b.price);
  }

  rankByCombinedScore(
    flights: Flight[],
    weights: RankingWeights
  ): Flight[] {
    const enhancedFlights = flights as EnhancedFlight[];

    // Calculate normalized scores
    const scoredFlights = enhancedFlights.map(flight => {
      const priceScore = 1 / (1 + flight.price / 1000);
      const durationScore = 1 / (1 + flight.duration / 600);
      const arrivalScore = flight.arrivalScore || 0.5;
      const airlineScore = this.getAirlineScore(flight.airline);

      const overallScore =
        priceScore * weights.price +
        arrivalScore * weights.arrivalTime +
        durationScore * weights.duration +
        airlineScore * weights.airline;

      return {
        ...flight,
        overallScore
      };
    });

    return scoredFlights.sort((a, b) =>
      (b.overallScore || 0) - (a.overallScore || 0)
    );
  }

  private getAirlineScore(airline: string): number {
    // Premium airlines get higher scores
    const scores: { [key: string]: number } = {
      'Delta': 0.9,
      'United': 0.85,
      'American': 0.85,
      'JetBlue': 0.8,
      'Southwest': 0.75,
      'Spirit': 0.6,
      'Frontier': 0.6
    };

    return scores[airline] || 0.7;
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
  stops?: number;
}

interface Airport {
  code: string;
  name: string;
  city: string;
}

interface FlightDetails extends Flight {
  amenities: string[];
  baggage: {
    carry: number;
    checked: number;
  };
  meal: string;
  entertainment: boolean;
  wifi: boolean;
}

// Custom error classes
export class FlightSearchError extends Error {
  constructor(message: string, public originalError?: any) {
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