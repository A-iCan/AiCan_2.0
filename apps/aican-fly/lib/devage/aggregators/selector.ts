import { FlightSearchProvider } from './types';
import { MockProvider } from './mock';

export function getProvider(): FlightSearchProvider { 
  const provider = (process.env.FLIGHT_PROVIDER || 'mock').toLowerCase(); 
  
  if (provider === 'amadeus') {
    // TODO: Import AmadeusProvider when implemented
    console.warn('Amadeus provider not yet implemented, falling back to mock');
    return MockProvider;
  }
  
  return MockProvider; 
}