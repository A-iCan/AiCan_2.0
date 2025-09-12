import { FlightSearchProvider } from './types.js';
import { MockProvider } from './mock.js';

export function getProvider(): FlightSearchProvider { 
  const provider = (process.env.FLIGHT_PROVIDER || 'mock').toLowerCase(); 
  
  if (provider === 'amadeus') {
    // TODO: Import AmadeusProvider when implemented
    console.warn('Amadeus provider not yet implemented, falling back to mock');
    return MockProvider;
  }
  
  return MockProvider; 
}