#!/usr/bin/env tsx
/**
 * Simple smoke test for the BSX API endpoint
 * 
 * This script tests the route.ts handler directly without requiring a server
 */

import handler from '../api/bsx/route';

// Mock request/response objects
function createMockRequest(method: string, body: any) {
  return {
    method,
    body,
    headers: {},
  };
}

function createMockResponse() {
  let statusCode = 200;
  let responseData: any = null;

  return {
    status(code: number) {
      statusCode = code;
      return this;
    },
    json(data: any) {
      responseData = data;
      return this;
    },
    getStatus() {
      return statusCode;
    },
    getData() {
      return responseData;
    },
  };
}

async function testEndpoint() {
  console.log('🧪 Testing BSX API Endpoint\n');

  // Test 1: Valid 13-card hand
  console.log('Test 1: Valid 13-card hand');
  const mockReq1 = createMockRequest('POST', {
    cards: ['AS', 'KS', 'QS', 'JS', 'TS', '9S', '8S', '7S', '6S', '5S', '4S', '3S', '2S'],
    variant: '13',
  });
  const mockRes1 = createMockResponse();
  await handler(mockReq1, mockRes1);
  
  console.log(`  Status: ${mockRes1.getStatus()}`);
  console.log(`  Response:`, JSON.stringify(mockRes1.getData(), null, 2));
  console.log(`  ✅ ${mockRes1.getStatus() === 200 ? 'PASS' : 'FAIL'}\n`);

  // Test 2: Invalid request (too few cards)
  console.log('Test 2: Invalid request (too few cards)');
  const mockReq2 = createMockRequest('POST', {
    cards: ['AS', 'KS'],
    variant: '13',
  });
  const mockRes2 = createMockResponse();
  await handler(mockReq2, mockRes2);
  
  console.log(`  Status: ${mockRes2.getStatus()}`);
  console.log(`  Response:`, JSON.stringify(mockRes2.getData(), null, 2));
  console.log(`  ✅ ${mockRes2.getStatus() === 400 ? 'PASS' : 'FAIL'}\n`);

  // Test 3: Method not allowed
  console.log('Test 3: Method not allowed (GET)');
  const mockReq3 = createMockRequest('GET', {});
  const mockRes3 = createMockResponse();
  await handler(mockReq3, mockRes3);
  
  console.log(`  Status: ${mockRes3.getStatus()}`);
  console.log(`  Response:`, JSON.stringify(mockRes3.getData(), null, 2));
  console.log(`  ✅ ${mockRes3.getStatus() === 405 ? 'PASS' : 'FAIL'}\n`);

  // Test 4: With manual cards
  console.log('Test 4: With manual cards');
  const mockReq4 = createMockRequest('POST', {
    cards: ['AS', 'KS', 'QS', 'JS', 'TS', '9S', '8S', '7S', '6S', '5S', '4S'],
    manualCards: ['3S', '2S'],
    variant: '13',
  });
  const mockRes4 = createMockResponse();
  await handler(mockReq4, mockRes4);
  
  console.log(`  Status: ${mockRes4.getStatus()}`);
  const data4 = mockRes4.getData();
  console.log(`  Cards in arrangement: ${
    (data4.arrangement?.top?.length || 0) + 
    (data4.arrangement?.middle?.length || 0) + 
    (data4.arrangement?.bottom?.length || 0)
  }`);
  console.log(`  ✅ ${mockRes4.getStatus() === 200 ? 'PASS' : 'FAIL'}\n`);

  // Test 5: 17-card variant
  console.log('Test 5: 17-card variant');
  const mockReq5 = createMockRequest('POST', {
    cards: [
      'AS', 'KS', 'QS', 'JS', 'TS', '9S', '8S', '7S', '6S', '5S', '4S', '3S', '2S',
      'AH', 'KH', 'QH', 'JH'
    ],
    variant: '17',
  });
  const mockRes5 = createMockResponse();
  await handler(mockReq5, mockRes5);
  
  console.log(`  Status: ${mockRes5.getStatus()}`);
  const data5 = mockRes5.getData();
  console.log(`  Has extra cards: ${!!data5.arrangement?.extra}`);
  console.log(`  Extra cards length: ${data5.arrangement?.extra?.length || 0}`);
  console.log(`  ✅ ${mockRes5.getStatus() === 200 && data5.arrangement?.extra ? 'PASS' : 'FAIL'}\n`);

  console.log('🎉 All smoke tests completed!');
}

testEndpoint().catch(console.error);
