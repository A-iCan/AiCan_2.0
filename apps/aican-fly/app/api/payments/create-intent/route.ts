/**
 * Payment Intent Creation API
 * Creates Stripe payment intents for iRAD Commerce Evolution
 */

import { NextRequest, NextResponse } from 'next/server';
import Stripe from 'stripe';
import { createSpan, correlationUtils, SpanKind } from '../../../../lib/irad/telemetry';
import { v4 as uuidv4 } from 'uuid';

const stripe = new Stripe(process.env.STRIPE_SECRET_KEY!, {
  apiVersion: '2024-09-30.acacia',
});

interface CreatePaymentIntentRequest {
  sessionId: string;
  bookingData: {
    flightId: string;
    passengerCount: number;
    passengers: Array<{
      firstName: string;
      lastName: string;
      email: string;
      dateOfBirth: string;
    }>;
    totalAmount: number;
    currency: string;
  };
}

export async function POST(request: NextRequest) {
  const correlationId = correlationUtils.fromHeaders(Object.fromEntries(request.headers.entries())) || uuidv4();
  const span = createSpan('api.payments.create_intent', correlationId, SpanKind.SERVER);
  
  try {
    const body: CreatePaymentIntentRequest = await request.json();
    const { sessionId, bookingData } = body;

    // Validate request
    if (!sessionId || !bookingData || !bookingData.flightId) {
      throw new Error('Missing required fields');
    }

    span.setAttributes({
      'payment.session_id': sessionId,
      'payment.flight_id': bookingData.flightId,
      'payment.amount': bookingData.totalAmount,
      'payment.currency': bookingData.currency,
      'payment.passenger_count': bookingData.passengerCount,
    });

    // Generate booking reference
    const bookingReference = `FLY-${Date.now()}-${sessionId.substring(0, 8)}`;

    // Create payment intent
    const paymentIntent = await stripe.paymentIntents.create({
      amount: Math.round(bookingData.totalAmount * 100), // Convert to cents
      currency: bookingData.currency.toLowerCase(),
      metadata: {
        sessionId,
        bookingReference,
        flightId: bookingData.flightId,
        passengerCount: bookingData.passengerCount.toString(),
        correlationId,
      },
      automatic_payment_methods: {
        enabled: true,
      },
      receipt_email: bookingData.passengers[0]?.email,
      description: `Flight booking - ${bookingReference}`,
    });

    // Store booking intent in database/cache
    const bookingData_enhanced = {
      ...bookingData,
      bookingReference,
      paymentIntentId: paymentIntent.id,
      status: 'payment_pending',
      createdAt: new Date().toISOString(),
      correlationId,
    };

    // Store in Redis or database
    // await storeBookingIntent(sessionId, bookingData_enhanced);

    span.setAttributes({
      'payment_intent.id': paymentIntent.id,
      'payment_intent.status': paymentIntent.status,
      'payment_intent.client_secret': paymentIntent.client_secret?.substring(0, 20) + '...', // Partial for security
      'booking.reference': bookingReference,
    });

    return NextResponse.json(
      {
        id: paymentIntent.id,
        status: paymentIntent.status,
        clientSecret: paymentIntent.client_secret,
        bookingReference,
        amount: paymentIntent.amount,
        currency: paymentIntent.currency,
      },
      {
        status: 200,
        headers: correlationUtils.toHeaders(correlationId),
      }
    );

  } catch (error) {
    const errorMessage = error instanceof Error ? error.message : 'Unknown error';
    
    span.recordException(error instanceof Error ? error : new Error(errorMessage));
    span.setAttributes({
      'error.message': errorMessage,
      'api.success': 'false',
    });

    console.error('Payment intent creation error:', error);

    return NextResponse.json(
      {
        error: 'Failed to create payment intent',
        message: errorMessage,
        correlationId,
      },
      {
        status: 400,
        headers: correlationUtils.toHeaders(correlationId),
      }
    );
  } finally {
    span.end();
  }
}

export const runtime = 'nodejs';