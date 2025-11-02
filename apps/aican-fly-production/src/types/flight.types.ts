// SOLID Principle: Interface Segregation - Define specific interfaces for different concerns

export interface IFlightSearchRequest {
  origin: string;
  destination: string;
  departureDate: string;
  returnDate?: string;
  passengers: number;
  class: 'economy' | 'business' | 'first';
  currency: string;
}

export interface IFlightOffer {
  id: string;
  price: {
    currency: string;
    total: string;
    base: string;
    fees: Array<{
      amount: string;
      type: string;
    }>;
  };
  itineraries: IItinerary[];
  airline: string;
  validatingAirlineCodes: string[];
  travelerPricings: ITravelerPricing[];
}

export interface IItinerary {
  duration: string;
  segments: IFlightSegment[];
}

export interface IFlightSegment {
  departure: {
    iataCode: string;
    terminal?: string;
    at: string;
  };
  arrival: {
    iataCode: string;
    terminal?: string;
    at: string;
  };
  carrierCode: string;
  number: string;
  aircraft: {
    code: string;
  };
  duration: string;
}

export interface ITravelerPricing {
  travelerId: string;
  fareOption: string;
  travelerType: string;
  price: {
    currency: string;
    total: string;
    base: string;
  };
}

export interface IBookingRequest {
  flightOffer: IFlightOffer;
  travelers: ITraveler[];
  contacts: IContact[];
  remarks?: {
    general?: Array<{
      subType: string;
      text: string;
    }>;
  };
}

export interface ITraveler {
  id: string;
  dateOfBirth: string;
  name: {
    firstName: string;
    lastName: string;
  };
  gender: 'MALE' | 'FEMALE';
  contact?: IContact;
  documents?: Array<{
    documentType: string;
    number: string;
    expiryDate: string;
    issuanceCountry: string;
    nationality: string;
    holder: boolean;
  }>;
}

export interface IContact {
  emailAddress: string;
  phones: Array<{
    deviceType: 'MOBILE' | 'LANDLINE';
    countryCallingCode: string;
    number: string;
  }>;
}

export interface IBookingResponse {
  id: string;
  associatedRecords: Array<{
    reference: string;
    creationDate: string;
    originSystemCode: string;
    flightOfferId: string;
  }>;
  flightOffers: IFlightOffer[];
  travelers: ITraveler[];
  contacts: IContact[];
}

export interface IPaymentRequest {
  bookingId: string;
  paymentMethod: {
    type: 'card' | 'paypal' | 'bank_transfer';
    card?: {
      number: string;
      exp_month: number;
      exp_year: number;
      cvc: string;
    };
  };
  amount: number;
  currency: string;
}

export interface IPaymentResponse {
  id: string;
  status: 'succeeded' | 'pending' | 'failed';
  amount: number;
  currency: string;
  created: number;
  metadata?: Record<string, string>;
}

// AI Conversation Types
export interface IAIConversationContext {
  sessionId: string;
  userId?: string;
  currentStep: 'search' | 'selection' | 'booking' | 'payment' | 'confirmation';
  searchCriteria?: IFlightSearchRequest;
  selectedFlight?: IFlightOffer;
  travelers?: ITraveler[];
  conversationHistory: Array<{
    role: 'user' | 'assistant';
    content: string;
    timestamp: string;
  }>;
}

export interface IAIResponse {
  message: string;
  action?: 'search_flights' | 'select_flight' | 'collect_details' | 'process_payment';
  data?: any;
  nextStep?: string;
}

// S² Lane Integration Types
export interface IS2LaneRequest {
  laneType: 'DevArch' | 'DevAge' | 'DevOps';
  operation: string;
  data: any;
  priority: 'low' | 'medium' | 'high' | 'critical';
}

export interface IS2LaneResponse {
  laneType: string;
  operation: string;
  status: 'success' | 'error' | 'pending';
  data?: any;
  error?: string;
  timestamp: string;
}