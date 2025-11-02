// T3 DevAge Implementation - Booking Service
// SOLID Principles: Single Responsibility + Open/Closed + Dependency Inversion

import { 
  IBookingService, 
  IBookingRepository, 
  IPaymentProcessor,
  INotificationService,
  Booking, 
  BookingRequest,
  CancellationResult 
} from '../architecture/interfaces';

export class BookingService implements IBookingService {
  private repository: IBookingRepository;
  private paymentProcessor: IPaymentProcessor;
  private notificationService: INotificationService;
  private logger: ILogger;
  private eventBus: IEventBus;

  constructor(
    repository: IBookingRepository,
    paymentProcessor: IPaymentProcessor,
    notificationService: INotificationService,
    logger: ILogger,
    eventBus: IEventBus
  ) {
    // Dependency Inversion: All dependencies are abstractions
    this.repository = repository;
    this.paymentProcessor = paymentProcessor;
    this.notificationService = notificationService;
    this.logger = logger;
    this.eventBus = eventBus;
  }

  // Single Responsibility: Only handles booking creation logic
  async createBooking(request: BookingRequest): Promise<Booking> {
    const bookingId = this.generateBookingId();
    
    try {
      this.logger.info('Creating booking', { bookingId, request });

      // Validate booking request
      await this.validateBookingRequest(request);

      // Create booking entity
      const booking = this.createBookingEntity(bookingId, request);
      
      // Save to repository (transactional)
      await this.repository.save(booking);

      // Process payment if required
      if (request.paymentInfo) {
        const paymentResult = await this.processPayment(booking, request.paymentInfo);
        booking.paymentId = paymentResult.id;
        booking.status = paymentResult.success ? 'confirmed' : 'pending';
        
        // Update with payment info
        await this.repository.update(booking);
      }

      // Send notifications
      await this.notificationService.sendBookingConfirmation(booking);

      // Publish booking created event (Open/Closed principle)
      await this.eventBus.publish('booking.created', {
        bookingId: booking.id,
        userId: booking.userId,
        totalAmount: booking.totalAmount
      });

      this.logger.info('Booking created successfully', { bookingId });
      return booking;

    } catch (error) {
      this.logger.error('Booking creation failed', { error, bookingId });
      
      // Compensating transaction - cleanup if needed
      await this.handleBookingFailure(bookingId, error);
      
      throw new BookingCreationError('Failed to create booking', error);
    }
  }

  async getBooking(bookingId: string): Promise<Booking> {
    try {
      this.logger.info('Retrieving booking', { bookingId });

      const booking = await this.repository.findById(bookingId);
      
      if (!booking) {
        throw new BookingNotFoundError(`Booking ${bookingId} not found`);
      }

      return booking;
    } catch (error) {
      this.logger.error('Failed to retrieve booking', { error, bookingId });
      throw error;
    }
  }

  async cancelBooking(bookingId: string): Promise<CancellationResult> {
    try {
      this.logger.info('Cancelling booking', { bookingId });

      const booking = await this.getBooking(bookingId);
      
      if (booking.status === 'cancelled') {
        throw new BookingAlreadyCancelledError(`Booking ${bookingId} already cancelled`);
      }

      // Check cancellation policy
      const canCancel = await this.checkCancellationPolicy(booking);
      if (!canCancel.allowed) {
        return {
          success: false,
          reason: canCancel.reason,
          refundAmount: 0
        };
      }

      // Process refund if payment was made
      let refundAmount = 0;
      if (booking.paymentId) {
        const refundResult = await this.paymentProcessor.refundPayment(
          booking.paymentId, 
          canCancel.refundAmount
        );
        refundAmount = refundResult.amount;
      }

      // Update booking status
      booking.status = 'cancelled';
      booking.updatedAt = new Date();
      await this.repository.update(booking);

      // Send cancellation notification
      await this.notificationService.sendCancellationConfirmation(booking, refundAmount);

      // Publish cancellation event
      await this.eventBus.publish('booking.cancelled', {
        bookingId: booking.id,
        refundAmount
      });

      this.logger.info('Booking cancelled successfully', { bookingId, refundAmount });

      return {
        success: true,
        reason: 'Booking cancelled successfully',
        refundAmount
      };

    } catch (error) {
      this.logger.error('Booking cancellation failed', { error, bookingId });
      throw new BookingCancellationError('Failed to cancel booking', error);
    }
  }

  // Private helper methods (Single Responsibility)
  private generateBookingId(): string {
    return `BK${Date.now()}${Math.random().toString(36).substring(2, 5).toUpperCase()}`;
  }

  private async validateBookingRequest(request: BookingRequest): Promise<void> {
    if (!request.userId) {
      throw new ValidationError('User ID is required');
    }
    if (!request.flights || request.flights.length === 0) {
      throw new ValidationError('At least one flight is required');
    }
    if (!request.passengers || request.passengers.length === 0) {
      throw new ValidationError('At least one passenger is required');
    }
    
    // Validate flight availability
    for (const flight of request.flights) {
      const isAvailable = await this.checkFlightAvailability(flight.id, request.passengers.length);
      if (!isAvailable) {
        throw new FlightUnavailableError(`Flight ${flight.flightNumber} not available`);
      }
    }
  }

  private createBookingEntity(bookingId: string, request: BookingRequest): Booking {
    const totalAmount = request.flights.reduce((sum, flight) => sum + flight.price, 0);
    
    return {
      id: bookingId,
      userId: request.userId,
      flights: request.flights,
      passengers: request.passengers,
      totalAmount,
      status: 'pending',
      createdAt: new Date(),
      updatedAt: new Date()
    };
  }

  private async processPayment(booking: Booking, paymentInfo: PaymentInfo): Promise<PaymentResult> {
    const paymentRequest = {
      amount: booking.totalAmount,
      currency: 'USD',
      cardToken: paymentInfo.cardToken,
      bookingId: booking.id
    };

    return await this.paymentProcessor.processPayment(paymentRequest);
  }

  private async checkCancellationPolicy(booking: Booking): Promise<CancellationPolicyResult> {
    const now = new Date();
    const departureDate = new Date(booking.flights[0].departure);
    const hoursUntilDeparture = (departureDate.getTime() - now.getTime()) / (1000 * 60 * 60);

    if (hoursUntilDeparture < 2) {
      return {
        allowed: false,
        reason: 'Cannot cancel within 2 hours of departure',
        refundAmount: 0
      };
    }

    if (hoursUntilDeparture < 24) {
      return {
        allowed: true,
        reason: 'Late cancellation - partial refund',
        refundAmount: booking.totalAmount * 0.5
      };
    }

    return {
      allowed: true,
      reason: 'Full refund available',
      refundAmount: booking.totalAmount
    };
  }

  private async checkFlightAvailability(flightId: string, passengerCount: number): Promise<boolean> {
    // Implementation would check with flight provider
    return true; // Simplified for demo
  }

  private async handleBookingFailure(bookingId: string, error: Error): Promise<void> {
    // Implement compensating transactions
    this.logger.warn('Handling booking failure', { bookingId, error });
  }
}

// Custom error classes (Single Responsibility)
export class BookingCreationError extends Error {
  constructor(message: string, public originalError?: Error) {
    super(message);
    this.name = 'BookingCreationError';
  }
}

export class BookingNotFoundError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'BookingNotFoundError';
  }
}

export class BookingAlreadyCancelledError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'BookingAlreadyCancelledError';
  }
}

export class BookingCancellationError extends Error {
  constructor(message: string, public originalError?: Error) {
    super(message);
    this.name = 'BookingCancellationError';
  }
}

export class ValidationError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'ValidationError';
  }
}

export class FlightUnavailableError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'FlightUnavailableError';
  }
}

// Supporting interfaces
interface ILogger {
  info(message: string, meta?: any): void;
  error(message: string, meta?: any): void;
  warn(message: string, meta?: any): void;
}

interface IEventBus {
  publish(event: string, data: any): Promise<void>;
}

interface PaymentInfo {
  cardToken: string;
}

interface PaymentResult {
  id: string;
  success: boolean;
  amount: number;
}

interface CancellationPolicyResult {
  allowed: boolean;
  reason: string;
  refundAmount: number;
}