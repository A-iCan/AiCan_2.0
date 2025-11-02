// The 'amadeus' SDK sometimes requires specific handling in TypeScript/ESM projects.
import Amadeus from 'amadeus';

// Server-side Amadeus client initialization
export const getAmadeusServer = () => {
  if (!process.env.AMADEUS_CLIENT_ID || !process.env.AMADEUS_CLIENT_SECRET) {
    console.error("FATAL: Amadeus credentials (CLIENT_ID or CLIENT_SECRET) are not set.");
    throw new Error("Amadeus configuration error.");
  }

  const hostname = process.env.AMADEUS_ENVIRONMENT === 'production' ? 'production' : 'test';

  // Initialize the SDK. Type assertion (as any) might be necessary due to module structure.
  const ClientConstructor = (Amadeus as any).default || Amadeus;

  return new ClientConstructor({
    clientId: process.env.AMADEUS_CLIENT_ID,
    clientSecret: process.env.AMADEUS_CLIENT_SECRET,
    hostname: hostname,
  });
};