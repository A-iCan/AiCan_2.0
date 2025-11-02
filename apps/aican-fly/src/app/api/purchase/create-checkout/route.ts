export const runtime = 'nodejs';

import { NextRequest, NextResponse } from 'next/server'
import Stripe from 'stripe'

const stripe = new Stripe(process.env.STRIPE_SECRET_KEY || 'sk_test_demo_key', {
  apiVersion: '2025-08-27.basil',
})

// Price mapping for different plans
const PRICE_MAP = {
  starter: {
    amount: 2900, // $29.00 in cents
    name: 'Starter Sprint',
    description: '1 AI App Generation with 24-Hour Sprint Support'
  },
  professional: {
    amount: 9900, // $99.00 in cents
    name: 'Professional',
    description: '5 AI App Generations with Priority Support'
  },
  enterprise: {
    amount: 29900, // $299.00 in cents
    name: 'Enterprise',
    description: 'Unlimited AI Apps with Dedicated Support'
  }
}

export async function POST(request: NextRequest) {
  try {
    const body = await request.json()
    const { plan } = body

    // Validate plan
    if (!plan || !PRICE_MAP[plan as keyof typeof PRICE_MAP]) {
      return NextResponse.json(
        { error: 'Invalid plan selected' },
        { status: 400 }
      )
    }

    const selectedPlan = PRICE_MAP[plan as keyof typeof PRICE_MAP]

    // Create Stripe checkout session
    const session = await stripe.checkout.sessions.create({
      payment_method_types: ['card'],
      line_items: [
        {
          price_data: {
            currency: 'usd',
            product_data: {
              name: selectedPlan.name,
              description: selectedPlan.description,
              images: ['https://aican-fly.vercel.app/icons/icon-512x512.png'],
            },
            unit_amount: selectedPlan.amount,
          },
          quantity: 1,
        },
      ],
      mode: 'payment',
      success_url: `${request.headers.get('origin')}/purchase/success?session_id={CHECKOUT_SESSION_ID}&plan=${plan}`,
      cancel_url: `${request.headers.get('origin')}/purchase/cancel`,
      metadata: {
        plan: plan,
        user_agent: request.headers.get('user-agent') || '',
        timestamp: new Date().toISOString(),
      },
      customer_creation: 'always',
      invoice_creation: {
        enabled: true,
        invoice_data: {
          description: `AiCan Fly ${selectedPlan.name} Sprint`,
          metadata: {
            plan: plan,
          },
        },
      },
      automatic_tax: {
        enabled: true,
      },
      shipping_address_collection: {
        allowed_countries: ['US', 'CA', 'GB', 'AU', 'DE', 'FR', 'IT', 'ES', 'NL', 'BE'],
      },
      billing_address_collection: 'required',
      phone_number_collection: {
        enabled: true,
      },
    })

    return NextResponse.json({
      checkoutUrl: session.url,
      sessionId: session.id,
    })

  } catch (error) {
    console.error('Stripe checkout error:', error)
    
    return NextResponse.json(
      { 
        error: 'Failed to create checkout session',
        details: process.env.NODE_ENV === 'development' ? (error instanceof Error ? error.message : String(error)) : undefined
      },
      { status: 500 }
    )
  }
}

export async function GET() {
  return NextResponse.json({ 
    message: 'AiCan Fly Purchase API',
    status: 'active',
    timestamp: new Date().toISOString()
  })
}