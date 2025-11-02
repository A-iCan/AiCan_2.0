import Stripe from 'stripe'

const stripe = new Stripe(process.env.STRIPE_SECRET_KEY)

async function testStripeIntegration() {
  console.log('🧪 Testing Stripe Integration...')

  try {
    // Test 1: Account retrieval
    console.log('\n1. Testing account connection...')
    const account = await stripe.accounts.retrieve()
    console.log(`✅ Connected to account: ${account.email || account.id}`)
    console.log(`   Charges enabled: ${account.charges_enabled ? 'Yes' : 'No'}`)

    // Test 2: Create test payment intent
    console.log('\n2. Creating test payment intent...')
    const paymentIntent = await stripe.paymentIntents.create({
      amount: 2000, // $20.00
      currency: 'usd',
      metadata: {
        test: 'aican-fly-integration',
        flight_id: 'test-flight-123'
      },
      description: 'AiCan Fly Integration Test'
    })

    console.log(`✅ Payment intent created: ${paymentIntent.id}`)
    console.log(`   Amount: $${(paymentIntent.amount / 100).toFixed(2)}`)
    console.log(`   Status: ${paymentIntent.status}`)

    // Test 3: List recent charges (if any)
    console.log('\n3. Checking recent activity...')
    const charges = await stripe.charges.list({ limit: 3 })
    console.log(`✅ Found ${charges.data.length} recent charges`)

    console.log('\n🎉 All tests passed! Stripe is configured correctly.')
    return true

  } catch (error) {
    console.error('\n❌ Stripe test failed:', error.message)

    if (error.code === 'invalid_api_key') {
      console.log('💡 Check your STRIPE_SECRET_KEY environment variable')
    } else if (error.code === 'testmode_charges_only') {
      console.log('💡 Account is in test mode (this is normal for testing)')
    }

    return false
  }
}

// Run if called directly
if (import.meta.url === `file://${process.argv[1]}`) {
  testStripeIntegration()
}

export { testStripeIntegration }