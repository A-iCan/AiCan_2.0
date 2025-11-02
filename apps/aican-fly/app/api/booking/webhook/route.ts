/**
 * Stripe Webhook Handler
 * Processes payment events asynchronously with proper error handling
 */
import { NextRequest, NextResponse } from 'next/server';
import Stripe from 'stripe';
import { getStripeServer } from '@/lib/integrations/stripe';
import { bookingService } from '@/services/BookingService';
import { orderStateService } from '@/lib/db/OrderStateService';

const stripe = getStripeServer();

export async function POST(request: NextRequest) {
  const webhookSecret = process.env.STRIPE_WEBHOOK_SECRET;

  if (!webhookSecret) {
    console.error('[Webhook] STRIPE_WEBHOOK_SECRET not configured');
    return NextResponse.json(
      { error: 'Webhook not configured' },
      { status: 500 }
    );
  }

  const signature = request.headers.get('stripe-signature');
  if (!signature) {
    return NextResponse.json(
      { error: 'Missing signature' },
      { status: 400 }
    );
  }

  let event: Stripe.Event;

  try {
    const body = await request.text();
    event = stripe.webhooks.constructEvent(body, signature, webhookSecret);
  } catch (err) {
    console.error('[Webhook] Signature verification failed:', err);
    return NextResponse.json(
      { error: 'Invalid signature' },
      { status: 400 }
    );
  }

  // Handle different event types
  try {
    switch (event.type) {
      case 'payment_intent.succeeded': {
        const paymentIntent = event.data.object as Stripe.PaymentIntent;
        console.log(`[Webhook] Payment succeeded: ${paymentIntent.id}`);

        // Update order status
        await orderStateService.updateOrderStatus(
          paymentIntent.id,
          'PAYMENT_SUCCEEDED'
        );

        // Trigger async booking process
        // This is non-blocking - we return 200 immediately
        processBookingAsync(paymentIntent.id).catch(error => {
          console.error('[Webhook] Async booking failed:', error);
          // Error is logged but doesn't affect webhook response
        });

        break;
      }

      case 'payment_intent.payment_failed': {
        const paymentIntent = event.data.object as Stripe.PaymentIntent;
        console.log(`[Webhook] Payment failed: ${paymentIntent.id}`);

        await orderStateService.updateOrderStatus(
          paymentIntent.id,
          'ERROR',
          { error: 'Payment failed' }
        );
        break;
      }

      case 'payment_intent.canceled': {
        const paymentIntent = event.data.object as Stripe.PaymentIntent;
        console.log(`[Webhook] Payment canceled: ${paymentIntent.id}`);

        await orderStateService.updateOrderStatus(
          paymentIntent.id,
          'ERROR',
          { error: 'Payment canceled' }
        );
        break;
      }

      default:
        console.log(`[Webhook] Unhandled event type: ${event.type}`);
    }

    // Always return 200 to acknowledge receipt
    return NextResponse.json({ received: true });

  } catch (error) {
    console.error('[Webhook] Processing error:', error);
    // Still return 200 to prevent Stripe retries for processing errors
    return NextResponse.json({ received: true });
  }
}

/**
 * Process booking asynchronously after payment success
 * This runs in the background and doesn't block the webhook response
 */
async function processBookingAsync(paymentIntentId: string) {
  try {
    // Update status to booking in progress
    await orderStateService.updateOrderStatus(
      paymentIntentId,
      'BOOKING_IN_PROGRESS'
    );

    // Get order details
    const order = await orderStateService.getOrder(paymentIntentId);
    if (!order) {
      throw new Error(`Order not found: ${paymentIntentId}`);
    }

    // Process the booking with retry logic
    const maxRetries = 3;
    let lastError: Error | null = null;

    for (let attempt = 1; attempt <= maxRetries; attempt++) {
      try {
        console.log(`[Booking] Attempt ${attempt} for ${paymentIntentId}`);

        // Call the actual booking service
        const bookingResult = await bookingService.createOrder(
          {
            type: 'flight-offer',
            id: order.offerId,
            price: {
              total: (order.amount / 100).toString(),
              currency: order.currency
            }
          },
          [{ id: "1", name: { firstName: "Test", lastName: "User" } }], // TODO: Get real traveler data
          paymentIntentId
        );

        // Update order with booking reference
        await orderStateService.updateOrderStatus(
          paymentIntentId,
          'BOOKING_CONFIRMED',
          {
            bookingReference: bookingResult.bookingDetails?.id || 'BOOK_' + Date.now()
          }
        );

        console.log(`[Booking] Successfully booked: ${paymentIntentId}`);
        return;

      } catch (error) {
        lastError = error as Error;
        console.error(`[Booking] Attempt ${attempt} failed:`, error);

        if (attempt < maxRetries) {
          // Exponential backoff: 2s, 4s, 8s
          await new Promise(resolve => setTimeout(resolve, 2000 * Math.pow(2, attempt - 1)));
        }
      }
    }

    // All retries failed - initiate refund
    console.error(`[Booking] All attempts failed for ${paymentIntentId}, initiating refund`);

    await orderStateService.updateOrderStatus(
      paymentIntentId,
      'BOOKING_FAILED',
      { error: lastError?.message || 'Booking failed after retries' }
    );

    // Initiate refund
    try {
      const stripe = getStripeServer();
      await stripe.refunds.create({ payment_intent: paymentIntentId });

      await orderStateService.updateOrderStatus(
        paymentIntentId,
        'REFUND_COMPLETED'
      );

      console.log(`[Refund] Successfully refunded: ${paymentIntentId}`);
    } catch (refundError) {
      console.error(`[Refund] CRITICAL - Refund failed for ${paymentIntentId}:`, refundError);

      await orderStateService.updateOrderStatus(
        paymentIntentId,
        'ERROR',
        { error: 'Refund failed - manual intervention required' }
      );
    }

  } catch (error) {
    console.error(`[Booking] Fatal error for ${paymentIntentId}:`, error);

    await orderStateService.updateOrderStatus(
      paymentIntentId,
      'ERROR',
      { error: (error as Error).message }
    );
  }
}