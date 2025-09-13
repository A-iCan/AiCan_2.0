import Stripe from 'stripe';
import { logger } from '../utils/logger';

const stripe = new Stripe(process.env.STRIPE_SECRET_KEY!, {
  apiVersion: '2023-10-16',
});

export interface PaymentIntent {
  id: string;
  amount: number;
  currency: string;
  status: string;
  clientSecret: string;
}

export interface BookingPayment {
  flightId: string;
  customerId: string;
  amount: number;
  currency: string;
  passengerCount: number;
  metadata: Record<string, any>;
}

export class PaymentService {
  async createPaymentIntent(booking: BookingPayment): Promise<PaymentIntent> {
    try {
      const intent = await stripe.paymentIntents.create({
        amount: Math.round(booking.amount * 100), // Convert to cents
        currency: booking.currency || 'usd',
        automatic_payment_methods: {
          enabled: true,
        },
        metadata: {
          flightId: booking.flightId,
          customerId: booking.customerId,
          passengerCount: booking.passengerCount.toString(),
          ...booking.metadata
        },
        description: `Flight booking for ${booking.passengerCount} passenger(s)`
      });

      logger.info(`Payment intent created: ${intent.id}`);

      return {
        id: intent.id,
        amount: intent.amount / 100,
        currency: intent.currency,
        status: intent.status,
        clientSecret: intent.client_secret!
      };
    } catch (error) {
      logger.error('Payment intent creation failed:', error);
      throw new Error('Failed to create payment intent');
    }
  }

  async confirmPayment(paymentIntentId: string): Promise<boolean> {
    try {
      const intent = await stripe.paymentIntents.retrieve(paymentIntentId);
      return intent.status === 'succeeded';
    } catch (error) {
      logger.error('Payment confirmation failed:', error);
      return false;
    }
  }

  async refundPayment(paymentIntentId: string, amount?: number): Promise<boolean> {
    try {
      const refund = await stripe.refunds.create({
        payment_intent: paymentIntentId,
        amount: amount ? Math.round(amount * 100) : undefined
      });

      logger.info(`Refund processed: ${refund.id}`);
      return refund.status === 'succeeded';
    } catch (error) {
      logger.error('Refund processing failed:', error);
      return false;
    }
  }

  async createCustomer(email: string, name: string): Promise<string> {
    try {
      const customer = await stripe.customers.create({
        email,
        name,
        metadata: {
          source: 'flight-booking-system'
        }
      });

      return customer.id;
    } catch (error) {
      logger.error('Customer creation failed:', error);
      throw new Error('Failed to create customer');
    }
  }
}

export const paymentService = new PaymentService();