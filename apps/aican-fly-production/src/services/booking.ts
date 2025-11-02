import { Flight, Booking, ApiResponse } from '@/types'

export class BookingService {
  private apiUrl = '/api/bookings'
  private mockBookings: Booking[] = []

  async createBooking(flight: Flight): Promise<Booking> {
    // Mock implementation for demo - replace with real API integration
    await new Promise(resolve => setTimeout(resolve, 2000)) // Simulate processing delay
    
    const booking: Booking = {
      id: `BK${Date.now()}`,
      userId: 'user123',
      flight,
      passengers: [{
        id: 'p1',
        firstName: 'John',
        lastName: 'Doe',
        email: 'john.doe@example.com'
      }],
      totalPrice: flight.price,
      currency: flight.currency,
      status: 'confirmed',
      bookingDate: new Date().toISOString(),
      paymentId: `pay_${Date.now()}`
    }
    
    this.mockBookings.push(booking)
    return booking
  }

  async getUserBookings(userId: string = 'user123'): Promise<Booking[]> {
    // Mock implementation
    return this.mockBookings.filter(b => b.userId === userId)
  }

  async cancelBooking(bookingId: string): Promise<void> {
    // Mock implementation
    await new Promise(resolve => setTimeout(resolve, 1000))
    
    const bookingIndex = this.mockBookings.findIndex(b => b.id === bookingId)
    if (bookingIndex >= 0) {
      this.mockBookings[bookingIndex].status = 'cancelled'
    }
  }

  async getBookingById(bookingId: string): Promise<Booking | null> {
    return this.mockBookings.find(b => b.id === bookingId) || null
  }
}