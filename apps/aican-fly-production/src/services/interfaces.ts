// SOLID Principle: Interface Segregation & Dependency Inversion
// Define separate interfaces for each responsibility

import {
  IFlightSearchRequest,
  IFlightOffer,
  IBookingRequest,
  IBookingResponse,
  IPaymentRequest,
  IPaymentResponse,
  IAIConversationContext,
  IAIResponse,
  IS2LaneRequest,
  IS2LaneResponse
} from '@/types/flight.types';

// Single Responsibility: Flight Search
export interface IFlightSearchService {
  searchFlights(request: IFlightSearchRequest): Promise<IFlightOffer[]>;
  getFlightDetails(offerId: string): Promise<IFlightOffer>;
}

// Single Responsibility: Flight Booking
export interface IFlightBookingService {
  createBooking(request: IBookingRequest): Promise<IBookingResponse>;
  confirmBooking(bookingId: string): Promise<IBookingResponse>;
  cancelBooking(bookingId: string): Promise<{ status: string; refundAmount?: number }>;
  getBooking(bookingId: string): Promise<IBookingResponse>;
}

// Single Responsibility: Payment Processing
export interface IPaymentService {
  processPayment(request: IPaymentRequest): Promise<IPaymentResponse>;
  refundPayment(paymentId: string, amount?: number): Promise<IPaymentResponse>;
  getPaymentStatus(paymentId: string): Promise<IPaymentResponse>;
}

// Single Responsibility: AI Conversation Management
export interface IAIConversationService {
  processMessage(context: IAIConversationContext, message: string): Promise<IAIResponse>;
  updateContext(context: IAIConversationContext): Promise<void>;
  getContext(sessionId: string): Promise<IAIConversationContext | null>;
  createSession(userId?: string): Promise<string>;
}

// Single Responsibility: S² Lane Communication
export interface IS2LaneService {
  routeToLane(request: IS2LaneRequest): Promise<IS2LaneResponse>;
  getStatus(): Promise<{ status: string; activeAgents: number }>;
}

// Single Responsibility: Data Validation
export interface IValidationService {
  validateFlightSearch(request: IFlightSearchRequest): Promise<ValidationResult>;
  validateBookingData(request: IBookingRequest): Promise<ValidationResult>;
  validatePaymentData(request: IPaymentRequest): Promise<ValidationResult>;
}

export interface ValidationResult {
  isValid: boolean;
  errors: string[];
  warnings?: string[];
}

// Single Responsibility: Logging & Monitoring
export interface ILoggingService {
  logInfo(message: string, metadata?: Record<string, any>): Promise<void>;
  logWarning(message: string, metadata?: Record<string, any>): Promise<void>;
  logError(error: Error, metadata?: Record<string, any>): Promise<void>;
  logMetric(name: string, value: number, tags?: Record<string, string>): Promise<void>;
}

// Single Responsibility: Notification Service
export interface INotificationService {
  sendBookingConfirmation(booking: IBookingResponse): Promise<void>;
  sendPaymentReceipt(payment: IPaymentResponse, booking: IBookingResponse): Promise<void>;
  sendCancellationNotice(bookingId: string, email: string): Promise<void>;
}

// Single Responsibility: Cache Management
export interface ICacheService {
  get<T>(key: string): Promise<T | null>;
  set<T>(key: string, value: T, ttlSeconds?: number): Promise<void>;
  delete(key: string): Promise<void>;
  clear(): Promise<void>;
}

// Single Responsibility: Configuration Management
export interface IConfigService {
  get<T>(key: string): T;
  has(key: string): boolean;
  getRequired<T>(key: string): T;
}

// Single Responsibility: Rate Limiting
export interface IRateLimitService {
  checkLimit(key: string, maxRequests: number, windowSeconds: number): Promise<boolean>;
  getRemainingRequests(key: string): Promise<number>;
}

// Factory pattern for service creation (Open/Closed Principle)
export interface IServiceFactory {
  createFlightSearchService(): IFlightSearchService;
  createFlightBookingService(): IFlightBookingService;
  createPaymentService(): IPaymentService;
  createAIConversationService(): IAIConversationService;
  createS2LaneService(): IS2LaneService;
  createValidationService(): IValidationService;
  createLoggingService(): ILoggingService;
  createNotificationService(): INotificationService;
  createCacheService(): ICacheService;
  createConfigService(): IConfigService;
  createRateLimitService(): IRateLimitService;
}

// Aggregated service interface for dependency injection
export interface IServiceContainer {
  flightSearch: IFlightSearchService;
  flightBooking: IFlightBookingService;
  payment: IPaymentService;
  aiConversation: IAIConversationService;
  s2Lane: IS2LaneService;
  validation: IValidationService;
  logging: ILoggingService;
  notification: INotificationService;
  cache: ICacheService;
  config: IConfigService;
  rateLimit: IRateLimitService;
}