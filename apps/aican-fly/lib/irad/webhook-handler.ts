/**
 * Stripe Webhook Handler for iRAD Commerce Evolution
 * Provides secure webhook processing with signature verification
 */

import Stripe from 'stripe';
import { NextRequest, NextResponse } from 'next/server';
import { createSpan, correlationUtils, SpanKind } from './telemetry';
import { v4 as uuidv4 } from 'uuid';

// Initialize Stripe
const stripe = new Stripe(process.env.STRIPE_SECRET_KEY!, {
  apiVersion: '2024-09-30.acacia',
});

// Webhook event types we handle
type WebhookEventType = 
  | 'payment_intent.succeeded'
  | 'payment_intent.payment_failed'
  | 'payment_intent.canceled'
  | 'checkout.session.completed'
  | 'invoice.payment_succeeded'
  | 'invoice.payment_failed';

interface WebhookContext {
  correlationId: string;
  event: Stripe.Event;
  signature: string;
  timestamp: number;
}

/**
 * Verifies Stripe webhook signature
 */
const verifyWebhookSignature = (
  payload: string,
  signature: string,
  secret: string
): Stripe.Event => {
  try {
    return stripe.webhooks.constructEvent(payload, signature, secret);
  } catch (error) {
    throw new Error(`Webhook signature verification failed: ${error instanceof Error ? error.message : 'Unknown error'}`);
  }
};

/**
 * Processes payment intent success
 */
const handlePaymentIntentSucceeded = async (
  event: Stripe.Event,
  correlationId: string
): Promise<{ success: boolean; message: string }> => {
  const span = createSpan('webhook.payment_intent.succeeded', correlationId, SpanKind.CONSUMER);
  
  try {
    const paymentIntent = event.data.object as Stripe.PaymentIntent;
    
    span.setAttributes({
      'payment_intent.id': paymentIntent.id,
      'payment_intent.amount': paymentIntent.amount,
      'payment_intent.currency': paymentIntent.currency,
      'payment_intent.status': paymentIntent.status,
    });

    // Update booking status in database
    const response = await fetch(`${process.env.NEXT_PUBLIC_APP_URL}/api/bookings/update-payment-status`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Correlation-ID': correlationId,
      },
      body: JSON.stringify({
        paymentIntentId: paymentIntent.id,
        status: 'succeeded',
        amount: paymentIntent.amount,
        currency: paymentIntent.currency,
        metadata: paymentIntent.metadata,
      }),
    });

    if (!response.ok) {
      throw new Error(`Failed to update booking status: ${response.status}`);
    }

    // Trigger flight booking confirmation
    await fetch(`${process.env.NEXT_PUBLIC_APP_URL}/api/flights/confirm-booking`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Correlation-ID': correlationId,
      },
      body: JSON.stringify({
        paymentIntentId: paymentIntent.id,
        bookingReference: paymentIntent.metadata.bookingReference,
      }),
    });

    return { success: true, message: 'Payment processed successfully' };
  } catch (error) {
    span.recordException(error instanceof Error ? error : new Error(String(error)));
    throw error;
  } finally {
    span.end();
  }
};

/**
 * Processes payment intent failure
 */
const handlePaymentIntentFailed = async (
  event: Stripe.Event,
  correlationId: string
): Promise<{ success: boolean; message: string }> => {
  const span = createSpan('webhook.payment_intent.failed', correlationId, SpanKind.CONSUMER);
  
  try {
    const paymentIntent = event.data.object as Stripe.PaymentIntent;
    
    span.setAttributes({
      'payment_intent.id': paymentIntent.id,
      'payment_intent.status': paymentIntent.status,
      'payment_intent.last_payment_error.code': paymentIntent.last_payment_error?.code || '',
      'payment_intent.last_payment_error.message': paymentIntent.last_payment_error?.message || '',
    });

    // Update booking status to failed
    const response = await fetch(`${process.env.NEXT_PUBLIC_APP_URL}/api/bookings/update-payment-status`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Correlation-ID': correlationId,
      },
      body: JSON.stringify({
        paymentIntentId: paymentIntent.id,
        status: 'failed',
        error: paymentIntent.last_payment_error,
        metadata: paymentIntent.metadata,
      }),
    });

    if (!response.ok) {
      throw new Error(`Failed to update booking status: ${response.status}`);
    }

    // Send failure notification
    await fetch(`${process.env.NEXT_PUBLIC_APP_URL}/api/notifications/payment-failed`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Correlation-ID': correlationId,
      },
      body: JSON.stringify({
        paymentIntentId: paymentIntent.id,
        bookingReference: paymentIntent.metadata.bookingReference,
        error: paymentIntent.last_payment_error,
      }),
    });

    return { success: true, message: 'Payment failure processed' };
  } catch (error) {
    span.recordException(error instanceof Error ? error : new Error(String(error)));
    throw error;
  } finally {
    span.end();
  }
};

/**
 * Processes checkout session completion
 */
const handleCheckoutSessionCompleted = async (
  event: Stripe.Event,
  correlationId: string
): Promise<{ success: boolean; message: string }> => {
  const span = createSpan('webhook.checkout.session.completed', correlationId, SpanKind.CONSUMER);
  
  try {
    const session = event.data.object as Stripe.Checkout.Session;
    
    span.setAttributes({
      'session.id': session.id,
      'session.payment_status': session.payment_status,
      'session.amount_total': session.amount_total || 0,
      'session.currency': session.currency || '',
    });

    // Process completed checkout session
    const response = await fetch(`${process.env.NEXT_PUBLIC_APP_URL}/api/checkout/complete`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Correlation-ID': correlationId,
      },
      body: JSON.stringify({
        sessionId: session.id,
        paymentStatus: session.payment_status,
        customerEmail: session.customer_details?.email,
        metadata: session.metadata,
      }),
    });

    if (!response.ok) {
      throw new Error(`Failed to complete checkout: ${response.status}`);
    }

    return { success: true, message: 'Checkout session completed' };
  } catch (error) {
    span.recordException(error instanceof Error ? error : new Error(String(error)));
    throw error;
  } finally {
    span.end();
  }
};

/**
 * Main webhook event processor
 */
const processWebhookEvent = async (
  context: WebhookContext
): Promise<{ success: boolean; message: string }> => {
  const { event, correlationId } = context;

  switch (event.type as WebhookEventType) {
    case 'payment_intent.succeeded':
      return await handlePaymentIntentSucceeded(event, correlationId);
    
    case 'payment_intent.payment_failed':
      return await handlePaymentIntentFailed(event, correlationId);
    
    case 'payment_intent.canceled':
      return await handlePaymentIntentFailed(event, correlationId);
    
    case 'checkout.session.completed':
      return await handleCheckoutSessionCompleted(event, correlationId);
    
    case 'invoice.payment_succeeded':
    case 'invoice.payment_failed':
      // Handle invoice events if needed
      return { success: true, message: `Invoice event ${event.type} processed` };
    
    default:
      console.log(`Unhandled webhook event type: ${event.type}`);
      return { success: true, message: `Unhandled event type: ${event.type}` };
  }
};

/**
 * Main webhook handler for Next.js API routes
 */
export const handleStripeWebhook = async (request: NextRequest): Promise<NextResponse> => {
  const correlationId = correlationUtils.fromHeaders(Object.fromEntries(request.headers.entries())) || uuidv4();
  const span = createSpan('webhook.stripe.handler', correlationId, SpanKind.SERVER);
  
  try {
    // Get raw body and signature
    const body = await request.text();
    const signature = request.headers.get('stripe-signature');
    
    if (!signature) {
      throw new Error('Missing Stripe signature');
    }
    
    if (!process.env.STRIPE_WEBHOOK_SECRET) {
      throw new Error('Missing webhook secret configuration');
    }

    // Verify webhook signature
    const event = verifyWebhookSignature(body, signature, process.env.STRIPE_WEBHOOK_SECRET);
    
    span.setAttributes({
      'webhook.event.id': event.id,
      'webhook.event.type': event.type,
      'webhook.event.api_version': event.api_version,
      'webhook.signature.verified': 'true',
    });

    // Process the event
    const result = await processWebhookEvent({
      correlationId,
      event,
      signature,
      timestamp: Date.now(),
    });

    span.setAttributes({
      'webhook.processing.success': result.success.toString(),
      'webhook.processing.message': result.message,
    });

    return NextResponse.json(
      { received: true, ...result },
      { 
        status: 200,
        headers: correlationUtils.toHeaders(correlationId),
      }
    );
  } catch (error) {
    const errorMessage = error instanceof Error ? error.message : 'Unknown error';
    
    span.recordException(error instanceof Error ? error : new Error(errorMessage));
    span.setAttributes({
      'webhook.error': errorMessage,
      'webhook.processing.success': 'false',
    });

    console.error('Webhook error:', error);

    return NextResponse.json(
      { 
        error: 'Webhook processing failed',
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
};

/**
 * Webhook retry logic with exponential backoff
 */
export const retryWebhookProcessing = async (
  eventId: string,
  maxRetries: number = 3
): Promise<boolean> => {
  const correlationId = uuidv4();
  
  for (let attempt = 1; attempt <= maxRetries; attempt++) {
    try {
      const span = createSpan(`webhook.retry.attempt_${attempt}`, correlationId);
      
      // Retrieve the event from Stripe
      const event = await stripe.events.retrieve(eventId);
      
      // Process the event
      const result = await processWebhookEvent({
        correlationId,
        event,
        signature: '', // Not needed for retry
        timestamp: Date.now(),
      });
      
      span.end();
      
      if (result.success) {
        return true;
      }
    } catch (error) {
      console.error(`Webhook retry attempt ${attempt} failed:`, error);
      
      if (attempt < maxRetries) {
        // Exponential backoff: 2^attempt seconds
        const delay = Math.pow(2, attempt) * 1000;
        await new Promise(resolve => setTimeout(resolve, delay));
      }
    }
  }
  
  return false;
};