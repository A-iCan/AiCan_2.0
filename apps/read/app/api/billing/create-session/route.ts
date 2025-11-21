/**
 * Billing Session Creation API Route (P1 Scaffold)
 *
 * Creates a Stripe/Gumroad checkout session for AiCan Studio subscription.
 * This is a stub for H1/E1 experiment - actual payment integration pending.
 *
 * Flow:
 * 1. Receive tier selection from frontend
 * 2. Validate tier against PRICING_TIERS.yaml
 * 3. Create checkout session with payment provider
 * 4. Log event to Cost Logger agent
 * 5. Return checkout URL
 *
 * Related: Issue #216 (Team Bus), monetization/PRICING_TIERS.yaml
 * Priority: P1 (Auth/Billing Scaffold)
 */

import { NextRequest, NextResponse } from 'next/server';
import { auth } from '@clerk/nextjs';
import Stripe from 'stripe';

// Initialize Stripe
const stripe = new Stripe(process.env.STRIPE_SECRET_KEY || '', {
  apiVersion: '2024-11-20.acacia',
});

/**
 * Tier pricing from PRICING_TIERS.yaml
 * TODO (P1): Load from actual YAML file or database
 */
const TIER_PRICING = {
  creator: {
    sku: 'AICAN-STUDIO-CREATOR-BETA',
    name: 'AiCan Studio Creator Tier - Paid Beta',
    monthly_price_usd: 19, // P0: Rapid monetization - $19/mo paid beta
    annual_price_usd: 190,
  },
  pro: {
    sku: 'AICAN-TEAM-AUTONOMY',
    name: 'Team Autonomy',
    monthly_price_usd: 99,
    annual_price_usd: 990,
  },
};

interface CreateSessionRequest {
  tier: 'creator' | 'pro';
  billingPeriod: 'monthly' | 'annual';
  userId?: string;
  successUrl?: string;
  cancelUrl?: string;
}

export async function POST(request: NextRequest) {
  try {
    // Verify authentication
    const { userId } = auth();
    if (!userId) {
      return NextResponse.json(
        { error: 'Unauthorized. Please sign in.' },
        { status: 401 }
      );
    }

    const body: CreateSessionRequest = await request.json();
    const { tier, billingPeriod, successUrl, cancelUrl } = body;

    // Validate tier
    if (!tier || !['creator', 'pro'].includes(tier)) {
      return NextResponse.json(
        { error: 'Invalid tier. Must be "creator" or "pro".' },
        { status: 400 }
      );
    }

    // Validate billing period
    if (!billingPeriod || !['monthly', 'annual'].includes(billingPeriod)) {
      return NextResponse.json(
        { error: 'Invalid billing period. Must be "monthly" or "annual".' },
        { status: 400 }
      );
    }

    const pricing = TIER_PRICING[tier];
    const amount = billingPeriod === 'monthly'
      ? pricing.monthly_price_usd
      : pricing.annual_price_usd;

    // Check if Stripe is configured
    if (!process.env.STRIPE_SECRET_KEY) {
      console.warn('STRIPE_SECRET_KEY not configured, returning stub response');
      return NextResponse.json({
        success: true,
        checkoutUrl: `https://checkout.stripe.com/pay/mock-${tier}-${billingPeriod}-${Date.now()}`,
        session: {
          id: `cs_mock_${Date.now()}`,
          tier,
          amount,
          billingPeriod,
          currency: 'usd',
        },
        message: 'STUB: Stripe not configured. Set STRIPE_SECRET_KEY environment variable.',
      });
    }

    // Create Stripe checkout session
    const session = await stripe.checkout.sessions.create({
      payment_method_types: ['card'],
      line_items: [{
        price_data: {
          currency: 'usd',
          product_data: { 
            name: pricing.name,
            description: `AiCan Studio ${pricing.name} - ${billingPeriod} subscription`,
          },
          unit_amount: amount * 100, // Convert to cents
          recurring: { 
            interval: billingPeriod === 'monthly' ? 'month' : 'year' 
          },
        },
        quantity: 1,
      }],
      mode: 'subscription',
      success_url: successUrl || `${process.env.NEXT_PUBLIC_BASE_URL || 'http://localhost:3000'}/success?session_id={CHECKOUT_SESSION_ID}`,
      cancel_url: cancelUrl || `${process.env.NEXT_PUBLIC_BASE_URL || 'http://localhost:3000'}/pricing`,
      client_reference_id: userId,
      metadata: {
        tier,
        billing_period: billingPeriod,
        user_id: userId,
      },
    });

    // TODO (P1): Log to Cost Logger agent
    // await fetch('/api/cost-logger', {
    //   method: 'POST',
    //   body: JSON.stringify({
    //     event_type: 'checkout_initiated',
    //     user_id: userId,
    //     tier,
    //     amount,
    //     billing_period: billingPeriod,
    //     timestamp: new Date().toISOString(),
    //   }),
    // });

    return NextResponse.json({
      success: true,
      checkoutUrl: session.url,
      session: {
        id: session.id,
        tier,
        amount,
        billingPeriod,
        currency: 'usd',
      },
    });

  } catch (error) {
    console.error('Billing session creation failed:', error);
    return NextResponse.json(
      {
        error: 'Failed to create checkout session',
        message: error instanceof Error ? error.message : 'Unknown error',
      },
      { status: 500 }
    );
  }
}

/**
 * Health check endpoint
 */
export async function GET() {
  return NextResponse.json({
    status: 'healthy',
    endpoint: '/api/billing/create-session',
    message: 'Billing API scaffold operational (P1)',
    integration_status: 'stub',
    supported_tiers: ['creator', 'pro'],
    supported_periods: ['monthly', 'annual'],
  });
}
