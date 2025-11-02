import { NextRequest, NextResponse } from 'next/server'
import Stripe from 'stripe'

// Validate Stripe configuration
const validateStripeConfig = () => {
  const secretKey = process.env.STRIPE_SECRET_KEY
  
  if (!secretKey) {
    throw new Error('STRIPE_SECRET_KEY environment variable is required')
  }
  
  if (!secretKey.startsWith('sk_test_') && !secretKey.startsWith('sk_live_')) {
    throw new Error('Invalid Stripe secret key format')
  }
  
  return secretKey
}

// Initialize Stripe with validation
const initializeStripe = () => {
  try {
    const secretKey = validateStripeConfig()
    return new Stripe(secretKey, {
      apiVersion: '2023-10-16',
      typescript: true,
    })
  } catch (error) {
    console.error('Stripe initialization error:', error)
    return null
  }
}

const stripe = initializeStripe()

export async function POST(request: NextRequest) {
  try {
    // Check if Stripe is properly initialized
    if (!stripe) {
      return NextResponse.json(
        { 
          error: 'Payment service unavailable', 
          message: 'Stripe configuration invalid',
          code: 'STRIPE_CONFIG_ERROR'
        },
        { status: 503 }
      )
    }

    const { amount, currency, flight_id, passenger_email, passenger_name } = await request.json()

    // Input validation
    if (!amount || !flight_id || !passenger_email) {
      return NextResponse.json(
        { error: 'Missing required fields: amount, flight_id, passenger_email' },
        { status: 400 }
      )
    }

    if (typeof amount !== 'number' || amount <= 0) {
      return NextResponse.json(
        { error: 'Invalid amount: must be a positive number' },
        { status: 400 }
      )
    }

    // Create payment intent with comprehensive error handling
    const paymentIntent = await stripe.paymentIntents.create({
      amount: Math.round(amount * 100), // Convert to cents
      currency: currency || 'usd',
      metadata: {
        flight_id,
        passenger_email,
        passenger_name: passenger_name || 'Unknown',
        service: 'aican-fly-booking',
        timestamp: new Date().toISOString(),
        environment: process.env.NODE_ENV || 'development'
      },
      description: `Flight booking: ${flight_id} for ${passenger_name || passenger_email}`,
      receipt_email: passenger_email,
      automatic_payment_methods: {
        enabled: true,
      },
    })

    return NextResponse.json({
      success: true,
      client_secret: paymentIntent.client_secret,
      payment_intent_id: paymentIntent.id,
      amount: paymentIntent.amount,
      currency: paymentIntent.currency,
      status: paymentIntent.status
    })

  } catch (error: any) {
    console.error('Stripe payment intent creation error:', {
      message: error.message,
      type: error.type,
      code: error.code,
      param: error.param,
      stack: error.stack
    })

    // Handle specific Stripe errors
    if (error.type === 'StripeAuthenticationError') {
      return NextResponse.json(
        {
          error: 'Authentication failed',
          message: 'Invalid Stripe API credentials',
          type: 'authentication_error',
          code: 'STRIPE_AUTH_ERROR'
        },
        { status: 401 }
      )
    }

    if (error.type === 'StripeCardError') {
      return NextResponse.json(
        {
          error: 'Card error',
          message: error.message,
          type: 'card_error',
          code: error.code
        },
        { status: 400 }
      )
    }

    if (error.type === 'StripeRateLimitError') {
      return NextResponse.json(
        {
          error: 'Too many requests',
          message: 'Rate limit exceeded',
          type: 'rate_limit_error'
        },
        { status: 429 }
      )
    }

    // Generic error response
    return NextResponse.json(
      {
        error: 'Payment processing failed',
        message: error.message || 'Unknown error occurred',
        type: error.type || 'unknown_error',
        code: 'PAYMENT_PROCESSING_ERROR'
      },
      { status: 500 }
    )
  }
}