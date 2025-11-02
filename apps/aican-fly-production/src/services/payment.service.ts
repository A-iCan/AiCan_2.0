// LANE 2 (DevArch): Enterprise-grade Payment Processing with Stripe Production
// SOLID Principle: Single Responsibility & Dependency Inversion

import Stripe from 'stripe';
import { IPaymentService, ILoggingService, IConfigService } from './interfaces';
import { IPaymentRequest, IPaymentResponse } from '@/types/flight.types';

export class StripePaymentService implements IPaymentService {
  private stripe: Stripe;

  constructor(
    private readonly logging: ILoggingService,
    private readonly config: IConfigService
  ) {
    // Initialize Stripe with production keys
    this.stripe = new Stripe(config.getRequired<string>('STRIPE_SECRET_KEY'), {
      apiVersion: '2024-06-20',
      typescript: true,
    });
  }

  async processPayment(request: IPaymentRequest): Promise<IPaymentResponse> {
    try {
      await this.logging.logInfo('Processing payment via Stripe', {
        bookingId: request.bookingId,
        amount: request.amount,
        currency: request.currency
      });

      // Create payment intent with Stripe
      const paymentIntent = await this.stripe.paymentIntents.create({
        amount: Math.round(request.amount * 100), // Convert to cents
        currency: request.currency.toLowerCase(),
        payment_method_types: ['card'],
        metadata: {
          bookingId: request.bookingId,
          service: 'aican-fly',
          environment: this.config.get<string>('NODE_ENV') || 'production'
        },
        description: `AiCan Fly booking payment for ${request.bookingId}`,
        receipt_email: this.getEmailFromMetadata(request),
        // Enable automatic payment methods for international customers
        automatic_payment_methods: {
          enabled: true,
        },
        // Set up for 3D Secure authentication
        payment_method_options: {
          card: {
            request_three_d_secure: 'if_required',
          },
        },
      });

      // If payment method is provided, confirm the payment immediately
      if (request.paymentMethod.type === 'card' && request.paymentMethod.card) {
        await this.confirmCardPayment(paymentIntent.id, request.paymentMethod.card);
      }

      const response: IPaymentResponse = {
        id: paymentIntent.id,
        status: this.mapStripeStatus(paymentIntent.status),
        amount: request.amount,
        currency: request.currency,
        created: paymentIntent.created,
        metadata: {
          clientSecret: paymentIntent.client_secret || '',
          bookingId: request.bookingId
        }
      };

      await this.logging.logMetric('payment_processed', 1, {
        amount: request.amount.toString(),
        currency: request.currency,
        status: response.status
      });

      return response;

    } catch (error) {
      await this.logging.logError(error as Error, {
        bookingId: request.bookingId,
        service: 'stripe'
      });

      throw new Error(`Payment processing failed: ${(error as Error).message}`);
    }
  }

  async refundPayment(paymentId: string, amount?: number): Promise<IPaymentResponse> {
    try {
      await this.logging.logInfo('Processing refund via Stripe', {
        paymentId,
        refundAmount: amount
      });

      const refund = await this.stripe.refunds.create({
        payment_intent: paymentId,
        amount: amount ? Math.round(amount * 100) : undefined, // Partial or full refund
        metadata: {
          service: 'aican-fly',
          refundType: amount ? 'partial' : 'full'
        }
      });

      const response: IPaymentResponse = {
        id: refund.id,
        status: refund.status === 'succeeded' ? 'succeeded' : 'pending',
        amount: (refund.amount || 0) / 100,
        currency: refund.currency,
        created: refund.created,
        metadata: {
          originalPaymentId: paymentId,
          refundReason: refund.reason || 'requested_by_customer'
        }
      };

      await this.logging.logMetric('payment_refunded', 1, {
        originalPaymentId: paymentId,
        refundAmount: response.amount.toString(),
        currency: response.currency
      });

      return response;

    } catch (error) {
      await this.logging.logError(error as Error, {
        paymentId,
        service: 'stripe',
        operation: 'refund'
      });

      throw new Error(`Refund processing failed: ${(error as Error).message}`);
    }
  }

  async getPaymentStatus(paymentId: string): Promise<IPaymentResponse> {
    try {
      const paymentIntent = await this.stripe.paymentIntents.retrieve(paymentId);

      return {
        id: paymentIntent.id,
        status: this.mapStripeStatus(paymentIntent.status),
        amount: (paymentIntent.amount || 0) / 100,
        currency: paymentIntent.currency,
        created: paymentIntent.created,
        metadata: paymentIntent.metadata
      };

    } catch (error) {
      await this.logging.logError(error as Error, {
        paymentId,
        service: 'stripe',
        operation: 'status_check'
      });

      throw new Error(`Failed to get payment status: ${(error as Error).message}`);
    }
  }

  private async confirmCardPayment(paymentIntentId: string, cardDetails: any): Promise<void> {
    try {
      // Create payment method
      const paymentMethod = await this.stripe.paymentMethods.create({
        type: 'card',
        card: {
          number: cardDetails.number,
          exp_month: cardDetails.exp_month,
          exp_year: cardDetails.exp_year,
          cvc: cardDetails.cvc,
        },
      });

      // Confirm payment intent with payment method
      await this.stripe.paymentIntents.confirm(paymentIntentId, {
        payment_method: paymentMethod.id,
        return_url: this.config.get<string>('STRIPE_RETURN_URL') || 'https://aican-fly.com/payment/complete',
      });

    } catch (error) {
      await this.logging.logError(error as Error, {
        paymentIntentId,
        operation: 'card_payment_confirmation'
      });
      throw error;
    }
  }

  private mapStripeStatus(stripeStatus: string): 'succeeded' | 'pending' | 'failed' {
    switch (stripeStatus) {
      case 'succeeded':
        return 'succeeded';
      case 'processing':
      case 'requires_payment_method':
      case 'requires_confirmation':
      case 'requires_action':
        return 'pending';
      case 'canceled':
      case 'payment_failed':
        return 'failed';
      default:
        return 'pending';
    }
  }

  private getEmailFromMetadata(request: IPaymentRequest): string | undefined {
    // Extract email from metadata if available
    return request.metadata?.email || undefined;
  }
}

// Enterprise security wrapper for PCI compliance
export class SecurePaymentWrapper implements IPaymentService {
  constructor(
    private readonly paymentService: IPaymentService,
    private readonly logging: ILoggingService
  ) {}

  async processPayment(request: IPaymentRequest): Promise<IPaymentResponse> {
    // Remove sensitive card data from logs
    const sanitizedRequest = {
      ...request,
      paymentMethod: {
        ...request.paymentMethod,
        card: request.paymentMethod.card ? {
          number: '****-****-****-' + request.paymentMethod.card.number.slice(-4),
          exp_month: request.paymentMethod.card.exp_month,
          exp_year: request.paymentMethod.card.exp_year,
          cvc: '***'
        } : undefined
      }
    };

    await this.logging.logInfo('Secure payment processing initiated', sanitizedRequest);

    try {
      const result = await this.paymentService.processPayment(request);
      
      // Remove sensitive data from response
      const sanitizedResponse = {
        ...result,
        metadata: {
          ...result.metadata,
          clientSecret: result.metadata?.clientSecret ? 'pi_****' : undefined
        }
      };

      await this.logging.logInfo('Secure payment processing completed', sanitizedResponse);
      return result;

    } catch (error) {
      await this.logging.logError(error as Error, {
        operation: 'secure_payment_processing',
        bookingId: request.bookingId
      });
      throw error;
    }
  }

  async refundPayment(paymentId: string, amount?: number): Promise<IPaymentResponse> {
    return this.paymentService.refundPayment(paymentId, amount);
  }

  async getPaymentStatus(paymentId: string): Promise<IPaymentResponse> {
    return this.paymentService.getPaymentStatus(paymentId);
  }
}

// Factory for creating payment services
export class PaymentServiceFactory {
  static create(
    provider: 'stripe',
    logging: ILoggingService,
    config: IConfigService,
    enableSecurityWrapper = true
  ): IPaymentService {
    let service: IPaymentService;

    switch (provider) {
      case 'stripe':
        service = new StripePaymentService(logging, config);
        break;
      default:
        throw new Error(`Unknown payment provider: ${provider}`);
    }

    // Wrap with security layer for PCI compliance
    if (enableSecurityWrapper) {
      service = new SecurePaymentWrapper(service, logging);
    }

    return service;
  }
}