/**
 * Booking Payment Status Update API
 * Updates booking status based on payment webhook events
 */

import { NextRequest, NextResponse } from 'next/server';
import { createSpan, correlationUtils, SpanKind } from '../../../../lib/irad/telemetry';
import { v4 as uuidv4 } from 'uuid';

interface UpdatePaymentStatusRequest {
  paymentIntentId: string;
  status: 'succeeded' | 'failed' | 'canceled';
  amount?: number;
  currency?: string;
  error?: any;
  metadata?: any;
}

interface BookingRecord {
  id: string;
  bookingReference: string;
  paymentIntentId: string;
  status: string;
  flightId: string;
  passengerCount: number;
  totalAmount: number;
  currency: string;
  updatedAt: string;
  correlationId: string;
}

// Simulated database operations (replace with actual database)
const bookingStorage = new Map<string, BookingRecord>();

export async function POST(request: NextRequest) {
  const correlationId = correlationUtils.fromHeaders(Object.fromEntries(request.headers.entries())) || uuidv4();
  const span = createSpan('api.bookings.update_payment_status', correlationId, SpanKind.SERVER);
  
  try {
    const body: UpdatePaymentStatusRequest = await request.json();
    const { paymentIntentId, status, amount, currency, error, metadata } = body;

    // Validate request
    if (!paymentIntentId || !status) {
      throw new Error('Missing required fields: paymentIntentId and status');
    }

    span.setAttributes({
      'payment_intent.id': paymentIntentId,
      'payment.status': status,
      'payment.amount': amount || 0,
      'payment.currency': currency || '',
    });

    // Find booking by payment intent ID
    // In a real app, this would be a database query
    let booking: BookingRecord | undefined;
    for (const [key, record] of bookingStorage.entries()) {
      if (record.paymentIntentId === paymentIntentId) {
        booking = record;
        break;
      }
    }

    if (!booking) {
      // Create a new booking record if not found (webhook came before booking creation)
      const bookingReference = metadata?.bookingReference || `FLY-${Date.now()}-${paymentIntentId.substring(0, 8)}`;
      booking = {
        id: uuidv4(),
        bookingReference,
        paymentIntentId,
        status: status === 'succeeded' ? 'confirmed' : 'failed',
        flightId: metadata?.flightId || '',
        passengerCount: parseInt(metadata?.passengerCount || '1'),
        totalAmount: amount ? amount / 100 : 0, // Convert from cents
        currency: currency || 'USD',
        updatedAt: new Date().toISOString(),
        correlationId,
      };
      bookingStorage.set(booking.id, booking);
    } else {
      // Update existing booking
      booking.status = status === 'succeeded' ? 'confirmed' : 'failed';
      booking.updatedAt = new Date().toISOString();
      if (amount) booking.totalAmount = amount / 100; // Convert from cents
      if (currency) booking.currency = currency;
    }

    span.setAttributes({
      'booking.id': booking.id,
      'booking.reference': booking.bookingReference,
      'booking.status': booking.status,
      'booking.flight_id': booking.flightId,
    });

    // Handle payment success
    if (status === 'succeeded') {
      // Trigger additional success actions
      await handlePaymentSuccess(booking, correlationId);
      
      span.setAttributes({
        'booking.confirmation_sent': 'true',
      });
    } else {
      // Handle payment failure
      await handlePaymentFailure(booking, error, correlationId);
      
      span.setAttributes({
        'booking.failure_processed': 'true',
        'booking.error': error?.message || 'Payment failed',
      });
    }

    return NextResponse.json(
      {
        success: true,
        booking: {
          id: booking.id,
          bookingReference: booking.bookingReference,
          status: booking.status,
          updatedAt: booking.updatedAt,
        },
        correlationId,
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

    console.error('Booking payment status update error:', error);

    return NextResponse.json(
      {
        error: 'Failed to update booking payment status',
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

/**
 * Handle successful payment processing
 */
async function handlePaymentSuccess(booking: BookingRecord, correlationId: string): Promise<void> {
  const span = createSpan('booking.payment_success_handler', correlationId);
  
  try {
    // Send confirmation email
    console.log(`Sending confirmation email for booking ${booking.bookingReference}`);
    
    // Update flight reservation status
    console.log(`Confirming flight reservation for ${booking.flightId}`);
    
    // Send booking confirmation to external systems
    console.log(`Notifying external systems of confirmed booking ${booking.id}`);
    
    // Store confirmation details
    span.setAttributes({
      'booking.confirmation.email_sent': 'true',
      'booking.confirmation.reservation_confirmed': 'true',
      'booking.confirmation.external_notification_sent': 'true',
    });
    
  } catch (error) {
    span.recordException(error instanceof Error ? error : new Error(String(error)));
    console.error('Error in payment success handler:', error);
  } finally {
    span.end();
  }
}

/**
 * Handle failed payment processing
 */
async function handlePaymentFailure(booking: BookingRecord, error: any, correlationId: string): Promise<void> {
  const span = createSpan('booking.payment_failure_handler', correlationId);
  
  try {
    // Send failure notification
    console.log(`Sending failure notification for booking ${booking.bookingReference}`);
    
    // Release flight hold if applicable
    console.log(`Releasing flight hold for ${booking.flightId}`);
    
    // Log failure details for analysis
    console.log(`Payment failure details:`, { booking: booking.id, error });
    
    span.setAttributes({
      'booking.failure.notification_sent': 'true',
      'booking.failure.hold_released': 'true',
      'booking.failure.logged': 'true',
      'booking.failure.error_code': error?.code || 'unknown',
    });
    
  } catch (processingError) {
    span.recordException(processingError instanceof Error ? processingError : new Error(String(processingError)));
    console.error('Error in payment failure handler:', processingError);
  } finally {
    span.end();
  }
}

export const runtime = 'nodejs';