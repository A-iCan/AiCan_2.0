import { NextResponse } from 'next/server';
import { getStripeServer } from '@/lib/integrations/stripe';
import { z } from 'zod';

// Define schema
const CreateIntentSchema = z.object({
  validatedOffer: z.object({
    id: z.string(),
    price: z.object({ total: z.string(), currency: z.string() }),
  }).passthrough(),
});

export async function POST(request: Request) {
  // TODO: Implement Authentication
  try {
    const body = await request.json();
    const { validatedOffer } = CreateIntentSchema.parse(body);

    const stripe = getStripeServer();
    const amountInCents = Math.round(parseFloat(validatedOffer.price.total) * 100);

    const paymentIntent = await stripe.paymentIntents.create({
      amount: amountInCents,
      currency: validatedOffer.price.currency.toLowerCase(),
      automatic_payment_methods: { enabled: true },
      metadata: { offerId: validatedOffer.id },
    });

    if (!paymentIntent.client_secret) throw new Error("Stripe failed to return client_secret.");

    return NextResponse.json({
      clientSecret: paymentIntent.client_secret,
      paymentIntentId: paymentIntent.id,
    });

  } catch (error) {
    if (error instanceof z.ZodError) {
      return NextResponse.json({ error: 'Invalid input', details: error.errors }, { status: 400 });
    }
    return NextResponse.json({ error: 'Failed to create payment intent' }, { status: 500 });
  }
}