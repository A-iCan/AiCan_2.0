#!/bin/bash
# AiCan Fly - Stripe Configuration Setup Script

set -e

echo "🎯 AiCan Fly - Stripe Payment Configuration Setup"
echo "================================================"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to prompt for input
prompt_input() {
    local prompt="$1"
    local var_name="$2"
    local is_secret="$3"

    echo -e "${BLUE}${prompt}${NC}"
    if [[ "$is_secret" == "true" ]]; then
        read -s input
        echo
    else
        read input
    fi

    if [[ -z "$input" ]]; then
        echo -e "${RED}❌ Input cannot be empty${NC}"
        exit 1
    fi

    eval "$var_name='$input'"
}

# Check if we're in the right directory
if [[ ! -f "package.json" ]] || [[ ! -d "app" ]]; then
    echo -e "${RED}❌ Please run this script from the aican-fly root directory${NC}"
    exit 1
fi

echo -e "${YELLOW}📋 Step 1: Stripe Account Setup${NC}"
echo "Before continuing, make sure you have:"
echo "  ✅ Created a Stripe account at https://stripe.com"
echo "  ✅ Completed business verification (for live payments)"
echo "  ✅ Obtained your API keys from dashboard.stripe.com"
echo ""

read -p "Press Enter to continue..."

echo -e "${YELLOW}🔑 Step 2: API Keys Configuration${NC}"

# Get test keys
prompt_input "Enter your Stripe TEST Secret Key (sk_test_...):" STRIPE_TEST_SECRET true
prompt_input "Enter your Stripe TEST Publishable Key (pk_test_...):" STRIPE_TEST_PUBLISHABLE false

# Get live keys (optional)
echo -e "${BLUE}Do you want to configure LIVE keys now? (y/n) [Optional - can be done later]${NC}"
read -r configure_live

if [[ "$configure_live" =~ ^[Yy]$ ]]; then
    prompt_input "Enter your Stripe LIVE Secret Key (sk_live_...):" STRIPE_LIVE_SECRET true
    prompt_input "Enter your Stripe LIVE Publishable Key (pk_live_...):" STRIPE_LIVE_PUBLISHABLE false
fi

echo -e "${YELLOW}📁 Step 3: Environment File Updates${NC}"

# Backup existing files
if [[ -f ".env.local" ]]; then
    cp .env.local .env.local.backup
    echo "✅ Backed up existing .env.local"
fi

# Update .env.local with test keys
echo "" >> .env.local
echo "# Stripe Payment Configuration (Test Mode)" >> .env.local
echo "STRIPE_SECRET_KEY=$STRIPE_TEST_SECRET" >> .env.local
echo "STRIPE_PUBLISHABLE_KEY=$STRIPE_TEST_PUBLISHABLE" >> .env.local
echo "STRIPE_CURRENCY=USD" >> .env.local

echo "✅ Updated .env.local with test keys"

# Update .env.production with live keys (if provided)
if [[ -n "$STRIPE_LIVE_SECRET" ]]; then
    if [[ -f ".env.production" ]]; then
        # Remove existing Stripe config
        sed -i '' '/^STRIPE_/d' .env.production
    fi

    echo "" >> .env.production
    echo "# Stripe Payment Configuration (Live Mode)" >> .env.production
    echo "STRIPE_SECRET_KEY=$STRIPE_LIVE_SECRET" >> .env.production
    echo "STRIPE_PUBLISHABLE_KEY=$STRIPE_LIVE_PUBLISHABLE" >> .env.production
    echo "STRIPE_CURRENCY=USD" >> .env.production

    echo "✅ Updated .env.production with live keys"
fi

echo -e "${YELLOW}📦 Step 4: Dependencies Installation${NC}"

if command -v npm &> /dev/null; then
    echo "Installing Stripe SDK..."
    npm install stripe @stripe/stripe-js

    echo "Installing TypeScript types..."
    npm install --save-dev @types/stripe

    echo "✅ Stripe dependencies installed"
else
    echo -e "${RED}❌ npm not found. Please install Node.js and npm first${NC}"
    exit 1
fi

echo -e "${YELLOW}🔧 Step 5: Payment API Enhancement${NC}"

# Create enhanced payment processing route
mkdir -p app/api/stripe
cat > app/api/stripe/create-payment-intent/route.ts << 'EOF'
import { NextRequest, NextResponse } from 'next/server'
import Stripe from 'stripe'

const stripe = new Stripe(process.env.STRIPE_SECRET_KEY!, {
  apiVersion: '2023-10-16',
})

export async function POST(request: NextRequest) {
  try {
    const { amount, currency, flight_id, passenger_email, passenger_name } = await request.json()

    if (!amount || !flight_id || !passenger_email) {
      return NextResponse.json(
        { error: 'Missing required fields' },
        { status: 400 }
      )
    }

    const paymentIntent = await stripe.paymentIntents.create({
      amount: Math.round(amount * 100), // Convert to cents
      currency: currency || 'usd',
      metadata: {
        flight_id,
        passenger_email,
        passenger_name: passenger_name || 'Unknown',
        service: 'aican-fly-booking',
        timestamp: new Date().toISOString()
      },
      description: `Flight booking: ${flight_id} for ${passenger_name || passenger_email}`,
      receipt_email: passenger_email
    })

    return NextResponse.json({
      client_secret: paymentIntent.client_secret,
      payment_intent_id: paymentIntent.id,
      amount: paymentIntent.amount,
      currency: paymentIntent.currency,
      status: paymentIntent.status
    })

  } catch (error: any) {
    console.error('Stripe payment intent creation error:', error)

    return NextResponse.json(
      {
        error: 'Payment processing failed',
        message: error.message,
        type: error.type || 'unknown_error'
      },
      { status: 500 }
    )
  }
}
EOF

echo "✅ Created enhanced payment intent API"

# Create webhook handler
cat > app/api/stripe/webhook/route.ts << 'EOF'
import { NextRequest, NextResponse } from 'next/server'
import Stripe from 'stripe'

const stripe = new Stripe(process.env.STRIPE_SECRET_KEY!)
const webhookSecret = process.env.STRIPE_WEBHOOK_SECRET!

export async function POST(request: NextRequest) {
  const body = await request.text()
  const signature = request.headers.get('stripe-signature')!

  let event: Stripe.Event

  try {
    if (webhookSecret) {
      event = stripe.webhooks.constructEvent(body, signature, webhookSecret)
    } else {
      event = JSON.parse(body)
    }
  } catch (error: any) {
    console.error('Webhook signature verification failed:', error.message)
    return NextResponse.json({ error: 'Invalid signature' }, { status: 400 })
  }

  // Handle the event
  switch (event.type) {
    case 'payment_intent.succeeded':
      const paymentIntent = event.data.object as Stripe.PaymentIntent
      console.log('✅ Payment succeeded:', paymentIntent.id)

      // TODO: Update booking status, send confirmation email
      await handleSuccessfulPayment(paymentIntent)
      break

    case 'payment_intent.payment_failed':
      const failedPayment = event.data.object as Stripe.PaymentIntent
      console.log('❌ Payment failed:', failedPayment.id)

      // TODO: Handle failed payment, notify user
      await handleFailedPayment(failedPayment)
      break

    default:
      console.log(`Unhandled event type: ${event.type}`)
  }

  return NextResponse.json({ received: true })
}

async function handleSuccessfulPayment(paymentIntent: Stripe.PaymentIntent) {
  // Implementation for successful payment processing
  console.log('Processing successful payment for flight:', paymentIntent.metadata.flight_id)
}

async function handleFailedPayment(paymentIntent: Stripe.PaymentIntent) {
  // Implementation for failed payment handling
  console.log('Handling failed payment for flight:', paymentIntent.metadata.flight_id)
}
EOF

echo "✅ Created webhook handler"

echo -e "${YELLOW}🧪 Step 6: Test Configuration${NC}"

# Create test script
cat > test-stripe-integration.js << 'EOF'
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
EOF

echo "✅ Created integration test script"

echo -e "${YELLOW}🔒 Step 7: Security Setup${NC}"

# Set secure permissions
chmod 600 .env.local .env.production 2>/dev/null || true

# Update .gitignore
if ! grep -q ".env" .gitignore 2>/dev/null; then
    echo "" >> .gitignore
    echo "# Environment files" >> .gitignore
    echo ".env*" >> .gitignore
    echo "!.env.example" >> .gitignore
fi

echo "✅ Security permissions set"

echo -e "${GREEN}🎉 Stripe Configuration Complete!${NC}"
echo ""
echo -e "${YELLOW}📋 Next Steps:${NC}"
echo "1. Test the configuration:"
echo "   ${BLUE}node test-stripe-integration.js${NC}"
echo ""
echo "2. Start the development server:"
echo "   ${BLUE}npm run dev${NC}"
echo ""
echo "3. Test payment processing:"
echo "   ${BLUE}curl -X POST http://localhost:3007/api/stripe/create-payment-intent \\${NC}"
echo "   ${BLUE}  -H 'Content-Type: application/json' \\${NC}"
echo "   ${BLUE}  -d '{\"amount\":20,\"flight_id\":\"test-123\",\"passenger_email\":\"test@example.com\"}'${NC}"
echo ""
echo "4. Set up webhooks in Stripe Dashboard:"
echo "   ${BLUE}https://dashboard.stripe.com/webhooks${NC}"
echo "   Endpoint: ${BLUE}https://your-domain.com/api/stripe/webhook${NC}"
echo ""
echo "5. For production, update environment variables with live keys"
echo ""
echo -e "${GREEN}✈️ Ready to process real flight payments! 🎫${NC}"