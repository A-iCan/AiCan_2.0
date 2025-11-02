export interface SearchParams {
  from: string
  to: string
  departDate: string
  returnDate?: string
  passengers: number
  class: 'economy' | 'business' | 'first'
}

export interface Flight {
  id: string
  airline: string
  flightNumber: string
  from: string
  to: string
  departTime: string
  arriveTime: string
  duration: string
  price: number
  currency: string
  stops: number
  aircraft: string
  availableSeats: number
  amenities: string[]
}

export interface Booking {
  id: string
  userId: string
  flight: Flight
  passengers: Passenger[]
  totalPrice: number
  currency: string
  status: 'confirmed' | 'cancelled' | 'pending'
  bookingDate: string
  paymentId?: string
}

export interface Passenger {
  id: string
  firstName: string
  lastName: string
  email: string
  phone?: string
  dateOfBirth?: string
  passportNumber?: string
}

export interface PaymentDetails {
  cardNumber: string
  expiryMonth: string
  expiryYear: string
  cvv: string
  billingName: string
  billingEmail: string
}

export interface ApiResponse<T> {
  success: boolean
  data?: T
  error?: string
  message?: string
}

export interface User {
  id: string
  email: string
  firstName: string
  lastName: string
  phone?: string
  bookings: string[]
}