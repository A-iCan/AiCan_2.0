// Flight Booking System - SOLID Interfaces
// T2 DevArch - Interface Segregation & Dependency Inversion

// Flight Search Interfaces
export interface IFlightSearchService {
  searchFlights(criteria: SearchCriteria): Promise<Flight[]>;
  getFlightDetails(flightId: string): Promise<FlightDetails>;
}

export interface IFlightDataProvider {
  fetchFlights(params: FlightSearchParams): Promise<RawFlightData[]>;
  validateFlightAvailability(flightId: string): Promise<boolean>;
}

// Booking Interfaces
export interface IBookingService {
  createBooking(booking: BookingRequest): Promise<Booking>;
  getBooking(bookingId: string): Promise<Booking>;
  cancelBooking(bookingId: string): Promise<CancellationResult>;
}

export interface IBookingRepository {
  save(booking: Booking): Promise<void>;
  findById(id: string): Promise<Booking | null>;
  update(booking: Booking): Promise<void>;
}

// Payment Interfaces
export interface IPaymentProcessor {
  processPayment(payment: PaymentRequest): Promise<PaymentResult>;
  refundPayment(paymentId: string, amount: number): Promise<RefundResult>;
}

export interface IPaymentGateway {
  charge(cardToken: string, amount: number): Promise<ChargeResult>;
  createRefund(chargeId: string, amount: number): Promise<RefundResult>;
}

// User Management Interfaces
export interface IUserService {
  createUser(userData: UserCreationData): Promise<User>;
  getUserProfile(userId: string): Promise<UserProfile>;
  updateProfile(userId: string, updates: ProfileUpdates): Promise<void>;
}

export interface IAuthenticationService {
  authenticate(credentials: Credentials): Promise<AuthResult>;
  validateToken(token: string): Promise<TokenValidation>;
  refreshToken(refreshToken: string): Promise<TokenRefresh>;
}

// Notification Interfaces
export interface INotificationService {
  sendBookingConfirmation(booking: Booking): Promise<void>;
  sendPaymentNotification(payment: PaymentResult): Promise<void>;
  sendFlightUpdates(flightId: string, updates: FlightUpdates): Promise<void>;
}

export interface IEmailProvider {
  sendEmail(to: string, subject: string, body: string): Promise<void>;
}

export interface ISMSProvider {
  sendSMS(to: string, message: string): Promise<void>;
}

// Data Types
export interface SearchCriteria {
  origin: string;
  destination: string;
  departureDate: string;
  returnDate?: string;
  passengers: number;
  class: 'economy' | 'business' | 'first';
}

export interface Flight {
  id: string;
  airline: string;
  flightNumber: string;
  origin: Airport;
  destination: Airport;
  departure: Date;
  arrival: Date;
  price: number;
  availableSeats: number;
  aircraft: string;
}

export interface Booking {
  id: string;
  userId: string;
  flights: Flight[];
  passengers: Passenger[];
  totalAmount: number;
  status: 'pending' | 'confirmed' | 'cancelled';
  paymentId?: string;
  createdAt: Date;
  updatedAt: Date;
}

export interface PaymentRequest {
  amount: number;
  currency: string;
  cardToken: string;
  bookingId: string;
}

export interface User {
  id: string;
  email: string;
  firstName: string;
  lastName: string;
  preferences: UserPreferences;
  createdAt: Date;
}

// Factory Pattern for Service Creation
export interface IServiceFactory {
  createFlightSearchService(): IFlightSearchService;
  createBookingService(): IBookingService;
  createPaymentProcessor(): IPaymentProcessor;
  createUserService(): IUserService;
  createNotificationService(): INotificationService;
}