// K6 Load Testing Script for AiCan Fly
import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate } from 'k6/metrics';

export let errorRate = new Rate('errors');

export let options = {
  stages: [
    { duration: '2m', target: 100 },   // Ramp up to 100 users
    { duration: '5m', target: 100 },   // Stay at 100 users
    { duration: '2m', target: 200 },   // Ramp up to 200 users
    { duration: '5m', target: 200 },   // Stay at 200 users
    { duration: '2m', target: 0 },     // Ramp down to 0 users
  ],
  thresholds: {
    http_req_duration: ['p(95)<500'],  // 95% of requests must complete below 500ms
    http_req_failed: ['rate<0.01'],    // Error rate must be below 1%
    errors: ['rate<0.01'],             // Custom error rate
  },
};

export default function() {
  // Test flight search endpoint
  let searchResponse = http.post('http://localhost:3000/api/search/flights', {
    from: 'SFO',
    to: 'LAX',
    date: '2025-12-01',
    mode: 'departure'
  });

  check(searchResponse, {
    'flight search status is 200': (r) => r.status === 200,
    'flight search response time < 500ms': (r) => r.timings.duration < 500,
  }) || errorRate.add(1);

  sleep(1);

  // Test booking endpoint
  let bookingResponse = http.post('http://localhost:3000/api/booking/reserve', {
    flightId: 'FL123',
    passengerName: 'Test User',
    email: 'test@example.com'
  });

  check(bookingResponse, {
    'booking status is 200': (r) => r.status === 200,
    'booking response time < 1000ms': (r) => r.timings.duration < 1000,
  }) || errorRate.add(1);

  sleep(2);
}
