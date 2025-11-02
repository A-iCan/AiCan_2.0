/**
 * Flight Booking Confirmation API
 * Confirms flight reservations after successful payment
 */

import { NextRequest, NextResponse } from 'next/server';
import { createSpan, correlationUtils, SpanKind } from '../../../../lib/irad/telemetry';
import { v4 as uuidv4 } from 'uuid';

interface ConfirmBookingRequest {
  paymentIntentId: string;
  bookingReference: string;
  flightId?: string;
  passengerDetails?: Array<{
    firstName: string;
    lastName: string;
    email: string;
    dateOfBirth: string;
    passportNumber?: string;
  }>;
}

interface BookingConfirmation {
  id: string;
  bookingReference: string;
  confirmationCode: string;
  flightId: string;
  status: 'confirmed' | 'pending' | 'failed';
  pnr?: string; // Passenger Name Record
  ticketNumbers: string[];
  confirmedAt: string;
  correlationId: string;
}

// Simulated booking storage
const bookingConfirmations = new Map<string, BookingConfirmation>();

export async function POST(request: NextRequest) {
  const correlationId = correlationUtils.fromHeaders(Object.fromEntries(request.headers.entries())) || uuidv4();
  const span = createSpan('api.flights.confirm_booking', correlationId, SpanKind.SERVER);
  
  try {
    const body: ConfirmBookingRequest = await request.json();
    const { paymentIntentId, bookingReference, flightId, passengerDetails } = body;

    // Validate request
    if (!paymentIntentId || !bookingReference) {
      throw new Error('Missing required fields: paymentIntentId and bookingReference');
    }

    span.setAttributes({
      'payment_intent.id': paymentIntentId,
      'booking.reference': bookingReference,
      'flight.id': flightId || '',
      'passengers.count': passengerDetails?.length || 0,
    });

    // Generate confirmation code and PNR
    const confirmationCode = generateConfirmationCode();
    const pnr = generatePNR();
    
    // Simulate flight booking with external airline API
    const bookingResult = await processFlightBooking({
      flightId: flightId || '',
      bookingReference,
      confirmationCode,
      pnr,
      passengers: passengerDetails || [],
      correlationId,
    });

    // Create booking confirmation record
    const confirmation: BookingConfirmation = {
      id: uuidv4(),
      bookingReference,
      confirmationCode,
      flightId: flightId || '',
      status: bookingResult.success ? 'confirmed' : 'failed',
      pnr: bookingResult.pnr,
      ticketNumbers: bookingResult.ticketNumbers || [],
      confirmedAt: new Date().toISOString(),
      correlationId,
    };

    bookingConfirmations.set(bookingReference, confirmation);

    span.setAttributes({
      'booking.confirmation.id': confirmation.id,
      'booking.confirmation.code': confirmationCode,
      'booking.pnr': pnr,
      'booking.status': confirmation.status,
      'booking.tickets_issued': confirmation.ticketNumbers.length,
    });

    if (confirmation.status === 'confirmed') {
      // Send confirmation notifications
      await sendBookingConfirmations(confirmation, passengerDetails, correlationId);
      
      return NextResponse.json(
        {
          success: true,
          booking: {
            id: confirmation.id,
            reference: bookingReference,
            confirmationCode,
            pnr: confirmation.pnr,
            status: confirmation.status,
            ticketNumbers: confirmation.ticketNumbers,
            confirmedAt: confirmation.confirmedAt,
          },
          message: 'Flight booking confirmed successfully',
        },
        {
          status: 200,
          headers: correlationUtils.toHeaders(correlationId),
        }
      );
    } else {
      return NextResponse.json(
        {
          success: false,
          booking: {
            reference: bookingReference,
            status: confirmation.status,
          },
          error: bookingResult.error || 'Flight booking confirmation failed',
          message: 'Failed to confirm flight booking',
        },
        {
          status: 400,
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

    console.error('Flight booking confirmation error:', error);

    return NextResponse.json(
      {
        error: 'Failed to confirm flight booking',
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
 * Process flight booking with external airline system
 */
async function processFlightBooking(params: {
  flightId: string;
  bookingReference: string;
  confirmationCode: string;
  pnr: string;
  passengers: any[];
  correlationId: string;
}): Promise<{
  success: boolean;
  pnr?: string;
  ticketNumbers?: string[];
  error?: string;
}> {
  const span = createSpan('flight.booking.process', params.correlationId);
  
  try {
    span.setAttributes({
      'flight.booking.flight_id': params.flightId,
      'flight.booking.reference': params.bookingReference,
      'flight.booking.pnr': params.pnr,
      'flight.booking.passenger_count': params.passengers.length,
    });

    // Simulate API call to airline booking system
    console.log('Processing flight booking with airline system:', {
      flightId: params.flightId,
      bookingReference: params.bookingReference,
      pnr: params.pnr,
      passengers: params.passengers.length,
    });

    // Simulate successful booking (90% success rate)
    const success = Math.random() > 0.1;
    
    if (success) {
      // Generate ticket numbers for each passenger
      const ticketNumbers = params.passengers.map((_, index) => 
        `${params.pnr}${String(index + 1).padStart(3, '0')}`
      );
      
      span.setAttributes({
        'flight.booking.success': 'true',
        'flight.booking.tickets_generated': ticketNumbers.length,
      });

      return {
        success: true,
        pnr: params.pnr,
        ticketNumbers,
      };
    } else {
      const error = 'Airline system temporarily unavailable';
      span.setAttributes({
        'flight.booking.success': 'false',
        'flight.booking.error': error,
      });

      return {
        success: false,
        error,
      };
    }

  } catch (error) {
    span.recordException(error instanceof Error ? error : new Error(String(error)));
    return {
      success: false,
      error: error instanceof Error ? error.message : 'Booking processing failed',
    };
  } finally {
    span.end();
  }
}

/**
 * Send booking confirmation notifications
 */
async function sendBookingConfirmations(
  confirmation: BookingConfirmation,
  passengers: any[] = [],
  correlationId: string
): Promise<void> {
  const span = createSpan('booking.send_confirmations', correlationId);
  
  try {
    // Send email confirmations to all passengers
    for (const passenger of passengers) {
      if (passenger.email) {
        console.log(`Sending booking confirmation to ${passenger.email}:`, {
          bookingReference: confirmation.bookingReference,
          confirmationCode: confirmation.confirmationCode,
          pnr: confirmation.pnr,
          ticketNumbers: confirmation.ticketNumbers,
        });
      }
    }

    // Send SMS notifications if phone numbers available
    console.log('SMS notifications would be sent here');

    // Update customer profiles with booking history
    console.log('Updating customer booking history');

    span.setAttributes({
      'confirmations.emails_sent': passengers.filter(p => p.email).length,
      'confirmations.sms_sent': 0, // Would count actual SMS
      'confirmations.customer_profiles_updated': passengers.length,
    });

  } catch (error) {
    span.recordException(error instanceof Error ? error : new Error(String(error)));
    console.error('Error sending booking confirmations:', error);
  } finally {
    span.end();
  }
}

/**
 * Generate airline-style confirmation code
 */
function generateConfirmationCode(): string {
  const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
  let result = '';
  for (let i = 0; i < 6; i++) {
    result += chars.charAt(Math.floor(Math.random() * chars.length));
  }
  return result;
}

/**
 * Generate Passenger Name Record (PNR)
 */
function generatePNR(): string {
  const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
  const numbers = '0123456789';
  let result = '';
  
  // 2 letters + 4 numbers format
  for (let i = 0; i < 2; i++) {
    result += chars.charAt(Math.floor(Math.random() * chars.length));
  }
  for (let i = 0; i < 4; i++) {
    result += numbers.charAt(Math.floor(Math.random() * numbers.length));
  }
  
  return result;
}

export const runtime = 'nodejs';