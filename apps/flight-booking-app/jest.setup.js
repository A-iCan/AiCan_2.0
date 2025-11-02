// Jest setup for flight booking app
require('dotenv').config();

// Mock environment variables
process.env.STRIPE_SECRET_KEY = 'sk_test_mock_key';
process.env.STRIPE_PUBLISHABLE_KEY = 'pk_test_mock_key';
process.env.STRIPE_WEBHOOK_SECRET = 'whsec_mock_secret';
process.env.AMADEUS_CLIENT_ID = 'mock_amadeus_client_id';
process.env.AMADEUS_CLIENT_SECRET = 'mock_amadeus_client_secret';

// Mock fetch for API calls
global.fetch = require('node-fetch');

// Silence console warnings in tests
const originalWarn = console.warn;
console.warn = (...args) => {
  if (args[0]?.includes?.('React.createFactory')) {
    return;
  }
  originalWarn(...args);
};