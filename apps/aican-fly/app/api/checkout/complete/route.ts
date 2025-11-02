/**
 * Checkout Completion API
 * Handles checkout session completion for iRAD Commerce Evolution
 */

import { NextRequest, NextResponse } from 'next/server';
import { createSpan, correlationUtils, SpanKind } from '../../../../lib/irad/telemetry';
import { v4 as uuidv4 } from 'uuid';

interface CheckoutCompleteRequest {
  sessionId: string;
  paymentStatus: string;
  customerEmail?: string;
  metadata?: any;
}

interface CheckoutSession {
  id: string;
  sessionId: string;
  status: 'completed' | 'failed' | 'processing';
  paymentStatus: string;
  customerEmail?: string;
  bookingReference?: string;
  completedAt: string;
  correlationId: string;
}

// Simulated session storage
const sessionStorage = new Map<string, CheckoutSession>();

export async function POST(request: NextRequest) {
  const correlationId = correlationUtils.fromHeaders(Object.fromEntries(request.headers.entries())) || uuidv4();
  const span = createSpan('api.checkout.complete', correlationId, SpanKind.SERVER);
  
  try {
    const body: CheckoutCompleteRequest = await request.json();
    const { sessionId, paymentStatus, customerEmail, metadata } = body;

    // Validate request
    if (!sessionId || !paymentStatus) {
      throw new Error('Missing required fields: sessionId and paymentStatus');
    }

    span.setAttributes({
      'checkout.session_id': sessionId,
      'checkout.payment_status': paymentStatus,
      'checkout.customer_email': customerEmail || '',
    });

    const isPaymentSuccessful = paymentStatus === 'paid' || paymentStatus === 'complete';
    const bookingReference = metadata?.bookingReference || `FLY-${Date.now()}-${sessionId.substring(0, 8)}`;

    // Create or update checkout session record
    const session: CheckoutSession = {
      id: uuidv4(),
      sessionId,
      status: isPaymentSuccessful ? 'completed' : 'failed',
      paymentStatus,
      customerEmail,
      bookingReference,
      completedAt: new Date().toISOString(),
      correlationId,
    };

    sessionStorage.set(sessionId, session);

    span.setAttributes({
      'checkout.session.id': session.id,
      'checkout.booking_reference': bookingReference,
      'checkout.status': session.status,
    });

    if (isPaymentSuccessful) {
      // Trigger post-payment success actions
      await handleSuccessfulCheckout(session, metadata, correlationId);
      
      return NextResponse.json(
        {
          success: true,
          sessionId,
          status: 'completed',
          bookingReference,
          message: 'Checkout completed successfully',
          nextSteps: {
            confirmationEmail: 'sent',
            flightBooking: 'processing',
            receiptGeneration: 'completed',
          },
        },
        {
          status: 200,
          headers: correlationUtils.toHeaders(correlationId),
        }
      );
    } else {
      // Handle failed checkout
      await handleFailedCheckout(session, correlationId);
      
      return NextResponse.json(
        {
          success: false,
          sessionId,
          status: 'failed',
          message: 'Checkout failed',
          error: 'Payment was not successful',
        },
        {
          status: 200,
          headers: correlationUtils.toHeaders(correlationId),
        }
      );
    }

  } catch (error) {
    const errorMessage = error instanceof Error ? error.message : 'Unknown error';
    
    span.recordException(error instanceof Error ? error : new Error(errorMessage));
    span.setAttributes({
      'error.message': errorMessage,
      'api.success': 'false',
    });

    console.error('Checkout completion error:', error);

    return NextResponse.json(
      {
        error: 'Failed to complete checkout',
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
 * Handle successful checkout completion
 */
async function handleSuccessfulCheckout(
  session: CheckoutSession, 
  metadata: any, 
  correlationId: string
): Promise<void> {
  const span = createSpan('checkout.success_handler', correlationId);
  
  try {
    // Send confirmation email
    if (session.customerEmail) {
      console.log(`Sending confirmation email to ${session.customerEmail} for ${session.bookingReference}`);
      span.setAttributes({
        'email.confirmation_sent': 'true',
        'email.recipient': session.customerEmail,
      });
    }

    // Generate receipt
    const receipt = {
      id: uuidv4(),
      sessionId: session.sessionId,
      bookingReference: session.bookingReference,
      amount: metadata?.amount || 0,
      currency: metadata?.currency || 'USD',
      generatedAt: new Date().toISOString(),
    };
    
    console.log(`Generated receipt:`, receipt);
    span.setAttributes({
      'receipt.generated': 'true',
      'receipt.id': receipt.id,
    });

    // Trigger flight booking confirmation (async)
    if (metadata?.flightId) {
      console.log(`Initiating flight booking confirmation for ${metadata.flightId}`);
      span.setAttributes({
        'flight.booking_initiated': 'true',
        'flight.id': metadata.flightId,
      });
    }

    // Update customer records
    if (session.customerEmail && metadata?.customerData) {
      console.log(`Updating customer records for ${session.customerEmail}`);
      span.setAttributes({
        'customer.records_updated': 'true',
      });
    }

    // Analytics tracking
    console.log(`Tracking checkout completion analytics`, {
      sessionId: session.sessionId,
      bookingReference: session.bookingReference,
      completedAt: session.completedAt,
    });
    
    span.setAttributes({
      'analytics.tracked': 'true',
      'checkout.success_actions_completed': 'true',
    });

  } catch (error) {
    span.recordException(error instanceof Error ? error : new Error(String(error)));
    console.error('Error in successful checkout handler:', error);
  } finally {
    span.end();
  }
}

/**
 * Handle failed checkout
 */
async function handleFailedCheckout(session: CheckoutSession, correlationId: string): Promise<void> {
  const span = createSpan('checkout.failure_handler', correlationId);
  
  try {
    // Log failure for analysis
    console.log(`Checkout failed for session ${session.sessionId}:`, {
      paymentStatus: session.paymentStatus,
      completedAt: session.completedAt,
    });

    // Send failure notification if email available
    if (session.customerEmail) {
      console.log(`Sending failure notification to ${session.customerEmail}`);
      span.setAttributes({
        'email.failure_notification_sent': 'true',
        'email.recipient': session.customerEmail,
      });
    }

    // Track failed checkout analytics
    console.log(`Tracking failed checkout analytics`, {
      sessionId: session.sessionId,
      paymentStatus: session.paymentStatus,
      failedAt: session.completedAt,
    });
    
    span.setAttributes({
      'analytics.failure_tracked': 'true',
      'checkout.failure_actions_completed': 'true',
    });

  } catch (error) {
    span.recordException(error instanceof Error ? error : new Error(String(error)));
    console.error('Error in failed checkout handler:', error);
  } finally {
    span.end();
  }
}

export const runtime = 'nodejs';