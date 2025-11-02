/**
 * ENTERPRISE STRIPE INTEGRATION
 * Scientific Implementation Based on Industry Standards
 * 
 * Replaces: console.log('Payment processed:', paymentData);
 * With: Real PCI DSS compliant payment processing
 */

import Stripe from 'stripe';

// Environment validation following security best practices
const validateEnvironment = () => {
  const requiredVars = [
    'STRIPE_SECRET_KEY',
    'STRIPE_PUBLISHABLE_KEY',
    'STRIPE_WEBHOOK_SECRET'
  ];
  
  const missing = requiredVars.filter(key => !process.env[key]);
  if (missing.length > 0) {
    throw new Error(`Missing required environment variables: ${missing.join(', ')}`);
  }
};

// Singleton pattern with lazy initialization - fixes module loading failure
class StripeService {
  private static instance: Stripe | null = null;
  
  static async getInstance(): Promise<Stripe> {
    if (!this.instance) {
      validateEnvironment(); // Only validate when needed, not at import time
      this.instance = new Stripe(process.env.STRIPE_SECRET_KEY!, {
        apiVersion: '2023-10-16',
        typescript: true,
        appInfo: {
          name: 'AiCan Flight Booking',
          version: '1.0.0',
          url: 'https://aican-fly-production.fly.dev'
        }
      });
    }
    return this.instance;
  }
  
  // For testing - allows injection of mock instance
  static setInstance(mockInstance: Stripe | null): void {
    this.instance = mockInstance;
  }
}

// Export factory function instead of instance to enable lazy loading
export const getStripeClient = () => StripeService.getInstance();

// Payment Intent Creation - Industry Standard Implementation
export interface FlightBookingPayment {
  flightId: string;
  passengerData: {
    adults: number;
    children: number;
    infants: number;
  };
  totalAmount: number; // In cents
  currency: string;
  customerEmail: string;
  metadata?: Record<string, string>;
}

export const createPaymentIntent = async (
  bookingData: FlightBookingPayment
): Promise<Stripe.PaymentIntent> => {
  try {
    // Validate amount (industry security practice)
    if (bookingData.totalAmount < 50) { // $0.50 minimum
      throw new Error('Payment amount below minimum threshold');
    }
    
    if (bookingData.totalAmount > 100000000) { // $1M maximum
      throw new Error('Payment amount exceeds maximum threshold');
    }

    const stripe = await getStripeClient(); // Use lazy-loaded client
    const paymentIntent = await stripe.paymentIntents.create({
      amount: bookingData.totalAmount,
      currency: bookingData.currency,
      automatic_payment_methods: {
        enabled: true,
      },
      description: `Flight booking: ${bookingData.flightId}`,
      receipt_email: bookingData.customerEmail,
      metadata: {
        flight_id: bookingData.flightId,
        passenger_count: String(
          bookingData.passengerData.adults + 
          bookingData.passengerData.children + 
          bookingData.passengerData.infants
        ),
        booking_type: 'flight',
        ...bookingData.metadata
      }
    });

    return paymentIntent;
    
  } catch (error) {
    // Structured error handling for monitoring
    console.error('Payment intent creation failed:', {
      error: error instanceof Error ? error.message : 'Unknown error',
      flightId: bookingData.flightId,
      amount: bookingData.totalAmount,
      timestamp: new Date().toISOString()
    });
    
    throw error;
  }
};

// Payment Confirmation - Replace mock 3-second delay
export const confirmPayment = async (
  paymentIntentId: string
): Promise<Stripe.PaymentIntent> => {
  try {
    const stripe = await getStripeClient();
    const paymentIntent = await stripe.paymentIntents.retrieve(paymentIntentId);
    
    if (paymentIntent.status !== 'succeeded') {
      throw new Error(`Payment not completed. Status: ${paymentIntent.status}`);
    }
    
    return paymentIntent;
    
  } catch (error) {
    console.error('Payment confirmation failed:', {
      error: error instanceof Error ? error.message : 'Unknown error',
      paymentIntentId,
      timestamp: new Date().toISOString()
    });
    
    throw error;
  }
};

// Webhook signature verification for security
export const verifyWebhookSignature = async (
  payload: string,
  signature: string
): Promise<Stripe.Event> => {
  try {
    const stripe = await getStripeClient();
    return stripe.webhooks.constructEvent(
      payload,
      signature,
      process.env.STRIPE_WEBHOOK_SECRET!
    );
  } catch (error) {
    console.error('Webhook verification failed:', {
      error: error instanceof Error ? error.message : 'Unknown error',
      timestamp: new Date().toISOString()
    });
    
    throw new Error('Webhook signature verification failed');
  }
};

// Refund handling for flight cancellations
export const processRefund = async (
  paymentIntentId: string,
  amount?: number
): Promise<Stripe.Refund> => {
  try {
    const stripe = await getStripeClient();
    const refund = await stripe.refunds.create({
      payment_intent: paymentIntentId,
      amount, // Partial refund if specified, full refund if omitted
      reason: 'requested_by_customer'
    });
    
    return refund;
    
  } catch (error) {
    console.error('Refund processing failed:', {
      error: error instanceof Error ? error.message : 'Unknown error',
      paymentIntentId,
      amount,
      timestamp: new Date().toISOString()
    });
    
    throw error;
  }
};

// Customer creation for recurring users
export const createCustomer = async (
  email: string,
  name: string,
  phone?: string
): Promise<Stripe.Customer> => {
  try {
    const stripe = await getStripeClient();
    const customer = await stripe.customers.create({
      email,
      name,
      phone,
      metadata: {
        created_via: 'aican_flight_booking',
        created_at: new Date().toISOString()
      }
    });
    
    return customer;
    
  } catch (error) {
    console.error('Customer creation failed:', {
      error: error instanceof Error ? error.message : 'Unknown error',
      email,
      timestamp: new Date().toISOString()
    });
    
    throw error;
  }
};