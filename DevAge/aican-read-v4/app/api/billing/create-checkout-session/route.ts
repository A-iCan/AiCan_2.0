/**
 * Stripe Checkout Session Creation Endpoint
 * Part of H1/E1 Auth/Billing scaffolding
 */

import { NextRequest, NextResponse } from "next/server";
import Stripe from "stripe";

const stripe = new Stripe(process.env.STRIPE_SECRET_KEY || "", {
  apiVersion: "2024-11-20.acacia",
});

const PRICING_TIERS = {
  creator: {
    priceId: process.env.STRIPE_PRICE_ID_CREATOR || "price_creator_monthly",
    amount: 1900, // $19.00 in cents
  },
  pro: {
    priceId: process.env.STRIPE_PRICE_ID_PRO || "price_pro_monthly",
    amount: 9900, // $99.00 in cents
  },
  enterprise: {
    priceId: process.env.STRIPE_PRICE_ID_ENTERPRISE || "price_enterprise_monthly",
    amount: 49900, // $499.00 in cents
  },
};

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const { tier, userId, successUrl, cancelUrl } = body;

    if (!tier || !["creator", "pro", "enterprise"].includes(tier)) {
      return NextResponse.json(
        { error: "Invalid tier. Must be creator, pro, or enterprise." },
        { status: 400 }
      );
    }

    const pricing = PRICING_TIERS[tier as keyof typeof PRICING_TIERS];
    if (!pricing) {
      return NextResponse.json({ error: "Pricing tier not found." }, { status: 404 });
    }

    // Create Stripe Checkout Session
    const session = await stripe.checkout.sessions.create({
      mode: "subscription",
      payment_method_types: ["card"],
      line_items: [
        {
          price: pricing.priceId,
          quantity: 1,
        },
      ],
      customer_email: body.email, // From Clerk user
      client_reference_id: userId,
      metadata: {
        tier,
        user_id: userId,
      },
      success_url: successUrl || `${request.nextUrl.origin}/billing/success?session_id={CHECKOUT_SESSION_ID}`,
      cancel_url: cancelUrl || `${request.nextUrl.origin}/billing/cancel`,
    });

    return NextResponse.json({
      sessionId: session.id,
      url: session.url,
    });
  } catch (error) {
    console.error("Stripe checkout session creation failed:", error);
    return NextResponse.json(
      { error: "Failed to create checkout session." },
      { status: 500 }
    );
  }
}

