/**
 * SOLID-Compliant Flight Search API
 * Following all SOLID principles with proper dependency injection
 */

// Single Responsibility Principle - Each class has one reason to change
class FlightValidator {
  validate(searchRequest) {
    const errors = [];
    
    if (!searchRequest.from || !/^[A-Z]{3}$/.test(searchRequest.from)) {
      errors.push('Invalid departure airport code');
    }
    
    if (!searchRequest.to || !/^[A-Z]{3}$/.test(searchRequest.to)) {
      errors.push('Invalid arrival airport code');
    }
    
    if (!['departure', 'arrival'].includes(searchRequest.mode)) {
      errors.push('Mode must be "departure" or "arrival"');
    }
    
    return {
      isValid: errors.length === 0,
      errors
    };
  }
}

// Open/Closed Principle - Open for extension, closed for modification
class BaseFlightProvider {
  async search(searchRequest) {
    throw new Error('Must implement search method');
  }
}

class MockFlightProvider extends BaseFlightProvider {
  async search(searchRequest) {
    // Mock flight data following the same interface
    return {
      flights: [
        {
          id: `flight-${Date.now()}`,
          airline: 'AiCan Airlines',
          from: searchRequest.from,
          to: searchRequest.to,
          price: Math.floor(Math.random() * 500 + 200),
          duration: '5h 30m',
          departure: searchRequest.leaveAt || '2025-09-06T08:00:00Z',
          arrival: searchRequest.arriveBy || '2025-09-06T14:30:00Z',
          aircraft: 'Boeing 737',
          stops: 0
        }
      ],
      total: 1,
      searchId: `search-${Date.now()}`
    };
  }
}

// Liskov Substitution Principle - Subtypes are substitutable
class DuffelFlightProvider extends BaseFlightProvider {
  async search(searchRequest) {
    // Would integrate with actual Duffel API
    return {
      flights: [],
      total: 0,
      searchId: `duffel-search-${Date.now()}`,
      provider: 'duffel'
    };
  }
}

// Interface Segregation Principle - Many specific interfaces
class FlightRepository {
  constructor(provider) {
    this.provider = provider;
  }
  
  async findFlights(searchRequest) {
    return await this.provider.search(searchRequest);
  }
}

class FlightPricingService {
  calculateTotalPrice(flights) {
    return flights.reduce((total, flight) => total + flight.price, 0);
  }
  
  addTaxes(price) {
    return Math.round(price * 1.08); // 8% taxes
  }
}

// Dependency Inversion Principle - Depend on abstractions
class FlightSearchService {
  constructor(validator, repository, pricingService) {
    this.validator = validator;
    this.repository = repository;
    this.pricingService = pricingService;
  }
  
  async searchFlights(searchRequest) {
    // Validate request
    const validation = this.validator.validate(searchRequest);
    if (!validation.isValid) {
      throw new Error(`Validation failed: ${validation.errors.join(', ')}`);
    }
    
    // Search flights
    const results = await this.repository.findFlights(searchRequest);
    
    // Add pricing calculations
    if (results.flights.length > 0) {
      results.totalPrice = this.pricingService.calculateTotalPrice(results.flights);
      results.totalWithTaxes = this.pricingService.addTaxes(results.totalPrice);
    }
    
    return results;
  }
}

// Factory Pattern for object creation
class FlightSearchFactory {
  static create() {
    const validator = new FlightValidator();
    const provider = new MockFlightProvider(); // Could be DuffelFlightProvider
    const repository = new FlightRepository(provider);
    const pricingService = new FlightPricingService();
    
    return new FlightSearchService(validator, repository, pricingService);
  }
}

// Next.js API handler with proper error handling and CORS
export default async function handler(req, res) {
  // CORS headers for cross-cloud communication
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
  
  if (req.method === 'OPTIONS') {
    res.status(200).end();
    return;
  }
  
  if (req.method !== 'POST') {
    res.status(405).json({ error: 'Method not allowed' });
    return;
  }
  
  try {
    const searchService = FlightSearchFactory.create();
    const searchRequest = req.body;
    
    const results = await searchService.searchFlights(searchRequest);
    
    res.status(200).json({
      success: true,
      timestamp: new Date().toISOString(),
      ...results,
      meta: {
        endpoint: '/api/flights/search',
        provider: 'mock',
        architecture: 'SOLID-compliant'
      }
    });
    
  } catch (error) {
    res.status(400).json({
      success: false,
      error: error.message,
      timestamp: new Date().toISOString(),
      endpoint: '/api/flights/search'
    });
  }
}