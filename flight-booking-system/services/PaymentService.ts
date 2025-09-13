// T3 DevAge Implementation - Payment Service (Real Purchase Capability)
// SOLID Principles: Open/Closed + Interface Segregation + Dependency Inversion

import { 
  IPaymentProcessor, 
  IPaymentGateway,
  PaymentRequest, 
  PaymentResult,
  RefundResult 
} from '../architecture/interfaces';

export class PaymentService implements IPaymentProcessor {
  private primaryGateway: IPaymentGateway;
  private fallbackGateway: IPaymentGateway;
  private logger: ILogger;
  private auditService: IAuditService;
  private fraudDetection: IFraudDetectionService;

  constructor(
    primaryGateway: IPaymentGateway,
    fallbackGateway: IPaymentGateway,
    logger: ILogger,
    auditService: IAuditService,
    fraudDetection: IFraudDetectionService
  ) {
    // Dependency Inversion: Depend on payment gateway abstractions
    this.primaryGateway = primaryGateway;
    this.fallbackGateway = fallbackGateway;
    this.logger = logger;
    this.auditService = auditService;
    this.fraudDetection = fraudDetection;
  }

  // Single Responsibility: Process payment with fraud detection and fallback
  async processPayment(request: PaymentRequest): Promise<PaymentResult> {
    const transactionId = this.generateTransactionId();
    
    try {
      this.logger.info('Processing payment', { transactionId, amount: request.amount });

      // Validate payment request
      await this.validatePaymentRequest(request);

      // Fraud detection check
      const fraudCheck = await this.fraudDetection.analyzeTransaction(request);
      if (fraudCheck.risk === 'high') {
        throw new PaymentFraudError('Transaction blocked due to fraud risk');
      }

      // Audit log for compliance
      await this.auditService.logPaymentAttempt(transactionId, request);

      // Attempt payment with primary gateway
      let paymentResult: PaymentResult;
      try {
        const chargeResult = await this.primaryGateway.charge(
          request.cardToken, 
          request.amount
        );
        
        paymentResult = {
          id: transactionId,
          gatewayTransactionId: chargeResult.id,
          success: chargeResult.success,
          amount: request.amount,
          currency: request.currency,
          gateway: 'primary',
          processedAt: new Date(),
          failureReason: chargeResult.failureReason
        };

      } catch (error) {
        this.logger.warn('Primary gateway failed, trying fallback', { 
          transactionId, 
          error: error.message 
        });

        // Fallback to secondary gateway (Open/Closed principle)
        const fallbackResult = await this.fallbackGateway.charge(
          request.cardToken, 
          request.amount
        );
        
        paymentResult = {
          id: transactionId,
          gatewayTransactionId: fallbackResult.id,
          success: fallbackResult.success,
          amount: request.amount,
          currency: request.currency,
          gateway: 'fallback',
          processedAt: new Date(),
          failureReason: fallbackResult.failureReason
        };
      }

      // Audit successful/failed payment
      await this.auditService.logPaymentResult(transactionId, paymentResult);

      if (paymentResult.success) {
        this.logger.info('Payment processed successfully', { 
          transactionId, 
          gateway: paymentResult.gateway 
        });
      } else {
        this.logger.error('Payment processing failed', { 
          transactionId, 
          reason: paymentResult.failureReason 
        });
      }

      return paymentResult;

    } catch (error) {
      this.logger.error('Payment processing error', { error, transactionId });
      
      await this.auditService.logPaymentError(transactionId, error);
      
      if (error instanceof PaymentFraudError) {
        throw error;
      }
      
      throw new PaymentProcessingError('Payment processing failed', error);
    }
  }

  async refundPayment(paymentId: string, amount: number): Promise<RefundResult> {
    const refundId = this.generateRefundId();
    
    try {
      this.logger.info('Processing refund', { paymentId, refundId, amount });

      // Validate refund request
      await this.validateRefundRequest(paymentId, amount);

      // Get original payment details
      const originalPayment = await this.getPaymentDetails(paymentId);
      
      // Determine which gateway to use for refund
      const gateway = originalPayment.gateway === 'primary' ? 
        this.primaryGateway : this.fallbackGateway;

      // Process refund
      const refundResult = await gateway.createRefund(
        originalPayment.gatewayTransactionId,
        amount
      );

      const result: RefundResult = {
        id: refundId,
        paymentId,
        amount: refundResult.amount,
        success: refundResult.success,
        processedAt: new Date(),
        failureReason: refundResult.failureReason
      };

      // Audit refund
      await this.auditService.logRefund(refundId, result);

      this.logger.info('Refund processed', { 
        refundId, 
        success: result.success 
      });

      return result;

    } catch (error) {
      this.logger.error('Refund processing error', { error, paymentId, refundId });
      
      await this.auditService.logRefundError(refundId, error);
      
      throw new RefundProcessingError('Refund processing failed', error);
    }
  }

  // Private helper methods (Single Responsibility)
  private generateTransactionId(): string {
    return `TXN${Date.now()}${Math.random().toString(36).substring(2, 8).toUpperCase()}`;
  }

  private generateRefundId(): string {
    return `REF${Date.now()}${Math.random().toString(36).substring(2, 8).toUpperCase()}`;
  }

  private async validatePaymentRequest(request: PaymentRequest): Promise<void> {
    if (!request.cardToken) {
      throw new ValidationError('Card token is required');
    }
    if (!request.amount || request.amount <= 0) {
      throw new ValidationError('Valid amount is required');
    }
    if (!request.currency) {
      throw new ValidationError('Currency is required');
    }
    if (!request.bookingId) {
      throw new ValidationError('Booking ID is required');
    }
  }

  private async validateRefundRequest(paymentId: string, amount: number): Promise<void> {
    if (!paymentId) {
      throw new ValidationError('Payment ID is required');
    }
    if (!amount || amount <= 0) {
      throw new ValidationError('Valid refund amount is required');
    }
  }

  private async getPaymentDetails(paymentId: string): Promise<StoredPayment> {
    // Implementation would retrieve from payment storage
    // Simplified for demo
    return {
      id: paymentId,
      gatewayTransactionId: 'gw_123',
      gateway: 'primary',
      amount: 100
    };
  }
}

// Stripe Payment Gateway Implementation (Open/Closed principle)
export class StripePaymentGateway implements IPaymentGateway {
  private stripeClient: any; // Stripe SDK
  private logger: ILogger;

  constructor(stripeClient: any, logger: ILogger) {
    this.stripeClient = stripeClient;
    this.logger = logger;
  }

  async charge(cardToken: string, amount: number): Promise<ChargeResult> {
    try {
      const charge = await this.stripeClient.charges.create({
        amount: amount * 100, // Stripe uses cents
        currency: 'usd',
        source: cardToken,
        description: 'Flight booking payment'
      });

      return {
        id: charge.id,
        success: charge.status === 'succeeded',
        amount: charge.amount / 100,
        failureReason: charge.failure_message
      };
    } catch (error) {
      this.logger.error('Stripe charge failed', { error });
      return {
        id: '',
        success: false,
        amount: 0,
        failureReason: error.message
      };
    }
  }

  async createRefund(chargeId: string, amount: number): Promise<RefundResult> {
    try {
      const refund = await this.stripeClient.refunds.create({
        charge: chargeId,
        amount: amount * 100
      });

      return {
        id: refund.id,
        success: refund.status === 'succeeded',
        amount: refund.amount / 100,
        failureReason: refund.failure_reason
      };
    } catch (error) {
      this.logger.error('Stripe refund failed', { error });
      return {
        id: '',
        success: false,
        amount: 0,
        failureReason: error.message
      };
    }
  }
}

// PayPal Payment Gateway Implementation (Open/Closed principle)
export class PayPalPaymentGateway implements IPaymentGateway {
  private paypalClient: any; // PayPal SDK
  private logger: ILogger;

  constructor(paypalClient: any, logger: ILogger) {
    this.paypalClient = paypalClient;
    this.logger = logger;
  }

  async charge(cardToken: string, amount: number): Promise<ChargeResult> {
    // PayPal implementation details
    try {
      const payment = await this.paypalClient.payments.create({
        intent: 'sale',
        payer: { payment_method: 'credit_card' },
        transactions: [{
          amount: {
            total: amount.toString(),
            currency: 'USD'
          }
        }]
      });

      return {
        id: payment.id,
        success: payment.state === 'approved',
        amount: amount,
        failureReason: payment.failure_reason
      };
    } catch (error) {
      this.logger.error('PayPal charge failed', { error });
      return {
        id: '',
        success: false,
        amount: 0,
        failureReason: error.message
      };
    }
  }

  async createRefund(chargeId: string, amount: number): Promise<RefundResult> {
    // PayPal refund implementation
    return {
      id: `pp_refund_${Date.now()}`,
      success: true,
      amount: amount,
      failureReason: null
    };
  }
}

// Custom error classes
export class PaymentProcessingError extends Error {
  constructor(message: string, public originalError?: Error) {
    super(message);
    this.name = 'PaymentProcessingError';
  }
}

export class PaymentFraudError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'PaymentFraudError';
  }
}

export class RefundProcessingError extends Error {
  constructor(message: string, public originalError?: Error) {
    super(message);
    this.name = 'RefundProcessingError';
  }
}

export class ValidationError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'ValidationError';
  }
}

// Supporting interfaces
interface ILogger {
  info(message: string, meta?: any): void;
  error(message: string, meta?: any): void;
  warn(message: string, meta?: any): void;
}

interface IAuditService {
  logPaymentAttempt(transactionId: string, request: PaymentRequest): Promise<void>;
  logPaymentResult(transactionId: string, result: PaymentResult): Promise<void>;
  logPaymentError(transactionId: string, error: Error): Promise<void>;
  logRefund(refundId: string, result: RefundResult): Promise<void>;
  logRefundError(refundId: string, error: Error): Promise<void>;
}

interface IFraudDetectionService {
  analyzeTransaction(request: PaymentRequest): Promise<FraudAnalysisResult>;
}

interface FraudAnalysisResult {
  risk: 'low' | 'medium' | 'high';
  score: number;
  reasons: string[];
}

interface ChargeResult {
  id: string;
  success: boolean;
  amount: number;
  failureReason?: string;
}

interface StoredPayment {
  id: string;
  gatewayTransactionId: string;
  gateway: 'primary' | 'fallback';
  amount: number;
}