import '@testing-library/jest-dom';
import {beforeAll, afterAll, beforeEach, afterEach, vi} from 'vitest';
import {cleanup} from '@testing-library/react';
import React from 'react';

// Mock Next.js router
vi.mock('next/navigation', () => ({
  useRouter: () => ({
    push: vi.fn(),
    replace: vi.fn(),
    pathname: '/',
    query: {},
    asPath: '/',
    back: vi.fn(),
    forward: vi.fn(),
    refresh: vi.fn(),
  }),
  useSearchParams: () => new URLSearchParams(),
  usePathname: () => '/',
}));

// Mock Next.js image component
vi.mock('next/image', () => ({
  default: ({src, alt, ...props}: any) => {
    // eslint-disable-next-line jsx-a11y/alt-text
    return React.createElement('img', {src, alt, ...props});
  },
}));

// Mock environment variables
vi.mock('process', () => ({
  env: {
    NODE_ENV: 'test',
    JWT_SECRET: 'test-jwt-secret-key-for-testing-purposes',
    DUFFEL_ACCESS_TOKEN: 'duffel_test_token',
    DUFFEL_ENVIRONMENT: 'test',
    NEXT_PUBLIC_APP_URL: 'http://localhost:3007',
  },
}));

// Mock fetch for API calls
global.fetch = vi.fn();

// Mock console methods to reduce noise in tests
const mockConsole = {
  log: vi.fn(),
  info: vi.fn(),
  warn: vi.fn(),
  error: vi.fn(),
};

beforeAll(() => {
  Object.assign(console, mockConsole);
});

beforeEach(() => {
  vi.clearAllMocks();
  // Reset fetch mock
  (fetch as any).mockClear();
});

afterEach(() => {
  cleanup();
});

afterAll(() => {
  vi.restoreAllMocks();
});

// Global test utilities
export const mockSuccessResponse = (data: any) => {
  (fetch as any).mockResolvedValueOnce({
    ok: true,
    status: 200,
    json: async () => data,
  });
};

export const mockErrorResponse = (status = 500, message = 'Internal Server Error') => {
  (fetch as any).mockResolvedValueOnce({
    ok: false,
    status,
    json: async () => ({error: message}),
  });
};

// Test data factories
export const createMockFlight = (overrides = {}) => ({
  id: 'flight-123',
  origin: 'NYC',
  destination: 'LAX',
  departure: '2024-01-01T10:00:00Z',
  arrival: '2024-01-01T14:00:00Z',
  airline: 'Test Airlines',
  price: 299.99,
  currency: 'USD',
  ...overrides,
});

export const createMockUser = (overrides = {}) => ({
  id: 'user-123',
  email: 'test@example.com',
  name: 'Test User',
  ...overrides,
});