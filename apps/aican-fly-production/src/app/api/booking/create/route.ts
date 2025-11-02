import { NextRequest, NextResponse } from 'next/server';
import Stripe from 'stripe';
import { v4 as uuidv4 } from 'uuid';

// S² Lane 3: Security - Secure booking with Stripe integration
const stripe = new Stripe(process.env.STRIPE_SECRET_KEY!, {
  apiVersion: '2023-10-16'
});

interface BookingRequest {
  flight: {
    id: string;
    airline: string;
    flightNumber: string;
    origin: string;
    destination: string;
    departureTime: string;
    arrivalTime: string;
    price: number;
    currency: string;
  };
  passenger: {
    firstName: string;
    lastName: string;
    email: string;
    phone: string;
    dateOfBirth: string;
    passportNumber?: string;
  };
  payment: {
    cardNumber: string;
    expiryMonth: string;
    expiryYear: string;
    cvv: string;
    cardholderName: string;
  };
}

interface BookingResult {
  confirmationCode: string;
  status: 'confirmed' | 'pending' | 'failed';
  paymentIntentId: string;
  totalAmount: number;
  currency: string;
  passenger: any;
  flight: any;
  createdAt: string;
  bookingReference: string;
}

export async function POST(request: NextRequest) {
  try {
    // Validate S² security lane
    const s2Lane = request.headers.get('X-S2-Lane');
    if (s2Lane !== 'security') {
      return NextResponse.json({ 
        error: 'Invalid S² lane for booking operations' 
      }, { status: 400 });
    }

    const body: BookingRequest = await request.json();
    const { flight, passenger, payment } = body;

    // Security validation
    const validationResult = validateBookingData(body);
    if (!validationResult.isValid) {
      return NextResponse.json({ 
        error: 'Validation failed', 
        details: validationResult.errors 
      }, { status: 400 });
    }

    // Calculate total amount (flight price + taxes/fees)
    const taxes = 89; // Fixed tax/fee amount
    const totalAmount = Math.round((flight.price + taxes) * 100); // Convert to cents for Stripe

    // Generate booking reference
    const confirmationCode = generateConfirmationCode();
    const bookingReference = `AICAN-${confirmationCode}`;

    // Create Stripe Payment Intent with enhanced security
    let paymentIntent;
    
    try {
      paymentIntent = await stripe.paymentIntents.create({
        amount: totalAmount,
        currency: flight.currency.toLowerCase(),
        payment_method_data: {
          type: 'card',
          card: {
            number: payment.cardNumber.replace(/\s/g, ''),
            exp_month: parseInt(payment.expiryMonth),
            exp_year: parseInt('20' + payment.expiryYear),
            cvc: payment.cvv,
          },
          billing_details: {
            name: payment.cardholderName,
            email: passenger.email,
            phone: passenger.phone,
          }
        },
        confirm: true,
        return_url: `${process.env.NEXT_PUBLIC_BASE_URL}/booking/confirmation`,
        metadata: {
          bookingReference,
          flightNumber: flight.flightNumber,
          passengerName: `${passenger.firstName} ${passenger.lastName}`,
          route: `${flight.origin}-${flight.destination}`,
          s2Lane: 'security'
        },
        description: `Flight booking: ${flight.flightNumber} from ${flight.origin} to ${flight.destination}`
      });

    } catch (stripeError: any) {
      console.error('Stripe payment failed:', stripeError);
      
      return NextResponse.json({
        success: false,
        error: 'Payment processing failed',
        details: stripeError.message || 'Unknown payment error'
      }, { status: 400 });
    }

    // If payment succeeded, create booking record
    if (paymentIntent.status === 'succeeded') {
      
      // In production, this would save to a secure database
      const bookingResult: BookingResult = {
        confirmationCode,
        status: 'confirmed',
        paymentIntentId: paymentIntent.id,
        totalAmount: totalAmount / 100, // Convert back to dollars
        currency: flight.currency,
        passenger: {
          ...passenger,
          // Remove sensitive data from response
          dateOfBirth: undefined,
          passportNumber: undefined
        },
        flight: {
          ...flight,
          bookingClass: flight.class || 'Economy'
        },
        createdAt: new Date().toISOString(),
        bookingReference
      };

      // Send confirmation email (mock implementation)
      await sendBookingConfirmation(passenger.email, bookingResult);

      // Log successful booking for audit
      console.log(`Booking confirmed: ${bookingReference} for ${passenger.email}`);

      return NextResponse.json({
        success: true,
        booking: bookingResult,
        message: 'Booking confirmed successfully'
      });

    } else {
      return NextResponse.json({
        success: false,
        error: 'Payment requires additional authentication',
        paymentIntent: {
          id: paymentIntent.id,
          status: paymentIntent.status,
          client_secret: paymentIntent.client_secret
        }
      }, { status: 400 });
    }

  } catch (error) {
    console.error('Booking creation error:', error);
    return NextResponse.json({
      success: false,
      error: 'Failed to process booking'
    }, { status: 500 });
  }
}

function validateBookingData(data: BookingRequest): { isValid: boolean; errors: string[] } {
  const errors: string[] = [];

  // Flight validation
  if (!data.flight?.id) errors.push('Flight ID required');
  if (!data.flight?.price || data.flight.price <= 0) errors.push('Valid flight price required');
  if (!data.flight?.origin) errors.push('Flight origin required');
  if (!data.flight?.destination) errors.push('Flight destination required');

  // Passenger validation
  if (!data.passenger?.firstName) errors.push('Passenger first name required');
  if (!data.passenger?.lastName) errors.push('Passenger last name required');
  if (!data.passenger?.email || !isValidEmail(data.passenger.email)) {
    errors.push('Valid email address required');
  }
  if (!data.passenger?.phone) errors.push('Phone number required');
  if (!data.passenger?.dateOfBirth) errors.push('Date of birth required');

  // Payment validation
  if (!data.payment?.cardNumber || data.payment.cardNumber.replace(/\s/g, '').length < 13) {
    errors.push('Valid card number required');
  }
  if (!data.payment?.expiryMonth || !data.payment?.expiryYear) {
    errors.push('Card expiry date required');
  }
  if (!data.payment?.cvv || data.payment.cvv.length < 3) {
    errors.push('Valid CVV required');
  }
  if (!data.payment?.cardholderName) errors.push('Cardholder name required');

  // Security checks
  if (data.passenger.firstName.length < 2 || data.passenger.lastName.length < 2) {
    errors.push('Name too short - security requirement');
  }

  return {
    isValid: errors.length === 0,
    errors
  };
}

function isValidEmail(email: string): boolean {
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  return emailRegex.test(email);
}

function generateConfirmationCode(): string {
  const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
  let result = '';
  for (let i = 0; i < 6; i++) {
    result += chars.charAt(Math.floor(Math.random() * chars.length));
  }
  return result;
}

async function sendBookingConfirmation(email: string, booking: BookingResult): Promise<void> {
  // Mock email sending - in production, integrate with email service
  console.log(`Booking confirmation email sent to ${email}:`);
  console.log(`Confirmation Code: ${booking.confirmationCode}`);
  console.log(`Booking Reference: ${booking.bookingReference}`);
  console.log(`Flight: ${booking.flight.flightNumber}`);
  console.log(`Total: ${booking.currency} ${booking.totalAmount}`);
  
  // Here you would integrate with:
  // - SendGrid, Mailgun, AWS SES, etc.
  // - Include booking QR code
  // - Attach e-ticket PDF
}