# 💳 Stripe Configuration Guide for AiCan Fly
## Complete Setup for Real Flight Ticket Purchases

---

## 🎯 Overview

This guide walks you through configuring Stripe payment processing to enable **real flight ticket purchases** in the AiCan Fly system.

---

## 📋 Prerequisites

- Stripe account (business account recommended for live payments)
- AiCan Fly system running on port 3007
- Duffel GDS tokens (already configured in vault)

---

## 🔧 Step 1: Create Stripe Account

### Business Account Setup
```bash
1. Go to https://stripe.com
2. Click "Start now"
3. Choose "Business account"
4. Complete business verification:
   - Business name: "AiCan Flight Booking"
   - Business type: "Technology/Software"
   - Industry: "Travel/Transportation"
   - Country: Your business location
```

### Required Business Information
- **Tax ID/EIN**: Your business tax identification
- **Bank Account**: For payment settlements
- **Business Address**: Physical business location
- **Authorized Representative**: Business owner details

---

## 🔑 Step 2: Get Stripe API Keys

### Test Environment (Start Here)
```bash
# Navigate to Stripe Dashboard
1. Login to dashboard.stripe.com
2. Click "Developers" → "API keys"
3. Copy these keys:

Test Keys (for development):
- Publishable key: pk_test_51...
- Secret key: sk_test_51...
```

### Live Environment (Production)
```bash
# After business verification
Live Keys (for production):
- Publishable key: pk_live_51...
- Secret key: sk_live_51...
```

**⚠️ Security Note**: Never commit secret keys to git. Always use environment variables.

---

## 📁 Step 3: Configure Environment Files

### Update .env.local (Development)
```bash
# Edit /Users/nguythe/AiCan_2.0/apps/aican-fly/.env.local

# Add Stripe test keys
STRIPE_SECRET_KEY=sk_test_YOUR_TEST_SECRET_KEY_HERE
STRIPE_PUBLISHABLE_KEY=pk_test_YOUR_TEST_PUBLISHABLE_KEY_HERE

# Stripe configuration
STRIPE_WEBHOOK_SECRET=whsec_YOUR_WEBHOOK_SECRET
STRIPE_CURRENCY=USD
```

### Update .env.production (Live)
```bash
# Edit /Users/nguythe/AiCan_2.0/apps/aican-fly/.env.production

# Add Stripe live keys
STRIPE_SECRET_KEY=sk_live_YOUR_LIVE_SECRET_KEY_HERE
STRIPE_PUBLISHABLE_KEY=pk_live_YOUR_LIVE_PUBLISHABLE_KEY_HERE

# Live configuration
STRIPE_WEBHOOK_SECRET=whsec_YOUR_LIVE_WEBHOOK_SECRET
STRIPE_CURRENCY=USD
```

---

## 🔧 Step 4: Install Stripe Dependencies

```bash
cd /Users/nguythe/AiCan_2.0/apps/aican-fly

# Install Stripe Node.js SDK
npm install stripe @stripe/stripe-js

# Install types for TypeScript
npm install --save-dev @types/stripe
```

---

## 🏗️ Step 5: Update Payment API Integration

### Enhanced Payment Processing Route
```typescript
// File: app/api/enterprise/payment-processing/route.ts
import Stripe from 'stripe';

const stripe = new Stripe(process.env.STRIPE_SECRET_KEY!, {
  apiVersion: '2023-10-16',
});

export async function POST(request: Request) {
  try {
    const { amount, currency, flight_id, passenger_email } = await request.json();

    // Create payment intent
    const paymentIntent = await stripe.paymentIntents.create({
      amount: amount, // Amount in cents
      currency: currency || 'usd',
      metadata: {
        flight_id,
        passenger_email,
        service: 'aican-fly-booking'
      },
      description: `Flight booking: ${flight_id}`
    });

    return Response.json({
      status: 'success',
      payment_intent: {
        id: paymentIntent.id,
        client_secret: paymentIntent.client_secret,
        amount: paymentIntent.amount,
        currency: paymentIntent.currency
      }
    });

  } catch (error) {
    console.error('Stripe payment error:', error);
    return Response.json({
      status: 'error',
      message: 'Payment processing failed'
    }, { status: 400 });
  }
}
```

---

## 🌐 Step 6: Configure Webhooks

### Create Webhook Endpoint
```bash
1. In Stripe Dashboard:
   - Go to "Developers" → "Webhooks"
   - Click "Add endpoint"
   - Endpoint URL: https://your-domain.com/api/webhooks/stripe
   - Events to send:
     * payment_intent.succeeded
     * payment_intent.payment_failed
     * charge.dispute.created
```

### Webhook Handler Implementation
```typescript
// File: app/api/webhooks/stripe/route.ts
import Stripe from 'stripe';

const stripe = new Stripe(process.env.STRIPE_SECRET_KEY!);
const webhookSecret = process.env.STRIPE_WEBHOOK_SECRET!;

export async function POST(request: Request) {
  const body = await request.text();
  const signature = request.headers.get('stripe-signature')!;

  try {
    const event = stripe.webhooks.constructEvent(body, signature, webhookSecret);

    switch (event.type) {
      case 'payment_intent.succeeded':
        const paymentIntent = event.data.object;
        // Handle successful payment
        await handleSuccessfulPayment(paymentIntent);
        break;

      case 'payment_intent.payment_failed':
        // Handle failed payment
        await handleFailedPayment(event.data.object);
        break;
    }

    return Response.json({ received: true });
  } catch (error) {
    console.error('Webhook error:', error);
    return Response.json({ error: 'Webhook processing failed' }, { status: 400 });
  }
}
```

---

## 🧪 Step 7: Test Configuration

### Test Script
```bash
# Create test script
cat > test-stripe-config.js << 'EOF'
import Stripe from 'stripe';

const stripe = new Stripe(process.env.STRIPE_SECRET_KEY);

async function testStripeConfig() {
  console.log('🧪 Testing Stripe Configuration');

  try {
    // Test 1: Create payment intent
    const paymentIntent = await stripe.paymentIntents.create({
      amount: 2000, // $20.00
      currency: 'usd',
      metadata: { test: 'aican-fly-config' }
    });

    console.log('✅ Payment Intent Created:', paymentIntent.id);

    // Test 2: Retrieve account info
    const account = await stripe.accounts.retrieve();
    console.log('✅ Account Status:', account.charges_enabled ? 'Active' : 'Pending');

    return true;
  } catch (error) {
    console.error('❌ Stripe Test Failed:', error.message);
    return false;
  }
}

testStripeConfig();
EOF

# Run test
node test-stripe-config.js
```

---

## 🔐 Step 8: Security Configuration

### Environment Variable Security
```bash
# Set secure permissions on env files
chmod 600 .env.local .env.production

# Never commit these files
echo ".env*" >> .gitignore
```

### API Key Validation
```bash
# Test key format validation
if [[ $STRIPE_SECRET_KEY =~ ^sk_(test|live)_[a-zA-Z0-9]{48}$ ]]; then
  echo "✅ Valid Stripe secret key format"
else
  echo "❌ Invalid Stripe secret key format"
fi
```

---

## 🚀 Step 9: Production Deployment

### Activate Live Mode
```bash
# 1. Complete Stripe business verification
# 2. Update production environment
export STRIPE_SECRET_KEY="sk_live_YOUR_LIVE_KEY"
export STRIPE_PUBLISHABLE_KEY="pk_live_YOUR_LIVE_KEY"

# 3. Test with small amount
curl -X POST http://localhost:3007/api/enterprise/payment-processing \
  -H "Content-Type: application/json" \
  -d '{
    "amount": 100,
    "currency": "usd",
    "flight_id": "test-flight-001",
    "passenger_email": "test@example.com"
  }'
```

### Production Checklist
- [ ] Business verification complete
- [ ] Live API keys configured
- [ ] Webhooks configured and tested
- [ ] SSL certificate installed
- [ ] PCI compliance review
- [ ] Small transaction testing
- [ ] Error handling tested
- [ ] Refund process tested

---

## 📊 Step 10: Monitor and Maintain

### Stripe Dashboard Monitoring
```bash
Key Metrics to Watch:
- Payment success rate (aim for >95%)
- Average processing time
- Dispute rate (keep <1%)
- Failed payment reasons
```

### Error Handling
```typescript
// Comprehensive error handling
try {
  const paymentIntent = await stripe.paymentIntents.create(params);
} catch (error) {
  if (error.type === 'StripeCardError') {
    // Card declined
    return { error: 'payment_declined', message: error.message };
  } else if (error.type === 'StripeInvalidRequestError') {
    // Invalid parameters
    return { error: 'invalid_request', message: 'Invalid payment data' };
  } else {
    // Other error
    return { error: 'processing_error', message: 'Payment failed' };
  }
}
```

---

## 🎯 Quick Start Commands

### Development Setup
```bash
# 1. Set test keys
export STRIPE_SECRET_KEY="sk_test_YOUR_KEY"
export STRIPE_PUBLISHABLE_KEY="pk_test_YOUR_KEY"

# 2. Test integration
npm run test:payments

# 3. Start development server
npm run dev
```

### Production Setup
```bash
# 1. Set live keys
export STRIPE_SECRET_KEY="sk_live_YOUR_KEY"
export STRIPE_PUBLISHABLE_KEY="pk_live_YOUR_KEY"

# 2. Build and deploy
npm run build
npm run start

# 3. Test live transaction
./test-live-payment.sh
```

---

## 🔗 Resources

- **Stripe Dashboard**: https://dashboard.stripe.com
- **API Documentation**: https://stripe.com/docs/api
- **Testing Guide**: https://stripe.com/docs/testing
- **Webhooks Guide**: https://stripe.com/docs/webhooks
- **Security Best Practices**: https://stripe.com/docs/security

---

## ✅ Completion Checklist

- [ ] Stripe account created and verified
- [ ] API keys obtained (test and live)
- [ ] Environment variables configured
- [ ] Payment processing API updated
- [ ] Webhooks configured
- [ ] Security measures implemented
- [ ] Testing completed
- [ ] Production deployment ready
- [ ] Monitoring setup

**Next**: Test your first real flight ticket purchase! 🎫✈️