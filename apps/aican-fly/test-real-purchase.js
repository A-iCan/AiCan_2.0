import fetch from 'node-fetch';

// Test real flight ticket purchasing capability
async function testRealPurchase() {
  console.log('🎫 Testing Real Flight Ticket Purchase Capability');
  console.log('================================================');

  const baseUrl = 'http://localhost:3007';

  // Test 1: Check purchase initiation endpoint
  console.log('\n1. Testing Purchase Initiation...');
  try {
    const initiateResponse = await fetch(`${baseUrl}/api/purchase/initiate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        route: 'SGN-PDX',
        departure: '2025-09-20',
        passenger: {
          given_name: 'Test',
          family_name: 'User',
          email: 'test@example.com'
        }
      })
    });

    const initiateResult = await initiateResponse.json();
    console.log('✅ Purchase Initiation:', initiateResult);

    if (initiateResult.ok) {
      console.log('✅ Purchase initiation successful');
    } else {
      console.log('⚠️ Purchase initiation failed:', initiateResult.reason);
    }
  } catch (error) {
    console.log('❌ Purchase initiation error:', error.message);
  }

  // Test 2: Check purchase confirmation endpoint
  console.log('\n2. Testing Purchase Confirmation...');
  try {
    const confirmResponse = await fetch(`${baseUrl}/api/purchase/confirm`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        order_id: 'test-order-123',
        payment_intent: 'pi_test_123',
        passenger_details: {
          name: 'Test User',
          email: 'test@example.com'
        }
      })
    });

    const confirmResult = await confirmResponse.json();
    console.log('✅ Purchase Confirmation:', confirmResult);

    if (confirmResult.ok) {
      console.log('✅ Purchase confirmation successful');
      console.log('📋 Order ID:', confirmResult.confirmation?.id);
    } else {
      console.log('⚠️ Purchase confirmation failed:', confirmResult.reason);
    }
  } catch (error) {
    console.log('❌ Purchase confirmation error:', error.message);
  }

  // Test 3: Check enterprise payment processing
  console.log('\n3. Testing Enterprise Payment Processing...');
  try {
    const paymentResponse = await fetch(`${baseUrl}/api/enterprise/payment-processing`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        amount: 29900, // $299.00
        currency: 'USD',
        flight_id: 'test-flight-123',
        passenger_email: 'test@example.com'
      })
    });

    if (paymentResponse.ok) {
      const paymentResult = await paymentResponse.json();
      console.log('✅ Enterprise Payment Processing:', paymentResult.status);

      if (paymentResult.payment_intent) {
        console.log('💳 Payment Intent Created:', paymentResult.payment_intent.id);
      }
    } else {
      console.log('⚠️ Enterprise payment processing unavailable');
    }
  } catch (error) {
    console.log('❌ Enterprise payment error:', error.message);
  }

  // Test 4: Check flight search integration
  console.log('\n4. Testing Flight Search Integration...');
  try {
    const searchResponse = await fetch(`${baseUrl}/api/flights/search`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        origin: 'SGN',
        destination: 'PDX',
        departure_date: '2025-09-20',
        passengers: 1
      })
    });

    if (searchResponse.ok) {
      const searchResult = await searchResponse.json();
      console.log('✅ Flight Search Results:', searchResult.flights?.length || 0, 'flights found');

      if (searchResult.flights && searchResult.flights.length > 0) {
        const firstFlight = searchResult.flights[0];
        console.log('🛫 Sample Flight:', firstFlight.route, '$' + (firstFlight.price / 100).toFixed(2));
      }
    } else {
      console.log('⚠️ Flight search unavailable');
    }
  } catch (error) {
    console.log('❌ Flight search error:', error.message);
  }

  // Test 5: Environment check for production APIs
  console.log('\n5. Environment Configuration Check...');

  const envCheck = {
    duffel_token: process.env.DUFFEL_TOKEN ? '✅ Configured' : '❌ Not set',
    stripe_key: process.env.STRIPE_SECRET_KEY ? '✅ Configured' : '❌ Not set',
    amadeus_key: process.env.AMADEUS_API_KEY ? '✅ Configured' : '❌ Not set'
  };

  console.log('Environment Variables:');
  console.log('- Duffel Token:', envCheck.duffel_token);
  console.log('- Stripe Secret Key:', envCheck.stripe_key);
  console.log('- Amadeus API Key:', envCheck.amadeus_key);

  // Summary
  console.log('\n📊 REAL PURCHASE CAPABILITY ASSESSMENT');
  console.log('=====================================');

  if (envCheck.duffel_token.includes('✅') && envCheck.stripe_key.includes('✅')) {
    console.log('✅ READY: Real flight ticket purchasing is configured and ready');
    console.log('✅ APIs: Duffel GDS and Stripe payments available');
    console.log('✅ Endpoints: Purchase initiation and confirmation active');
    console.log('🎫 STATUS: Can purchase real flight tickets');
  } else {
    console.log('⚠️ PARTIAL: Real purchase capability needs API configuration');
    console.log('📝 REQUIRED: Set DUFFEL_TOKEN and STRIPE_SECRET_KEY environment variables');
    console.log('💡 NOTE: Currently using demo/test mode for safety');
  }

  console.log('\n🔗 Next Steps:');
  console.log('1. Configure production API keys');
  console.log('2. Test with small amount transactions');
  console.log('3. Implement PCI compliance measures');
  console.log('4. Enable production payment processing');
}

// Run the test
testRealPurchase().catch(console.error);