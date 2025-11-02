'use client'

import { Booking } from '@/types'

interface Props {
  bookings: Booking[]
  onCancelBooking: (bookingId: string) => void
  onClose: () => void
}

export function BookingManager({ bookings, onCancelBooking, onClose }: Props) {
  return (
    <div className="bg-white rounded-lg shadow-lg p-6">
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-2xl font-bold">My Bookings</h2>
        <button
          onClick={onClose}
          className="text-gray-500 hover:text-gray-700"
        >
          ✕
        </button>
      </div>
      
      {bookings.length === 0 ? (
        <p className="text-gray-600 text-center py-8">No bookings found</p>
      ) : (
        <div className="space-y-4">
          {bookings.map((booking) => (
            <div key={booking.id} className="border rounded-lg p-4">
              <div className="flex justify-between items-start">
                <div>
                  <h3 className="font-semibold">{booking.flight.airline} {booking.flight.flightNumber}</h3>
                  <p className="text-gray-600">{booking.flight.from} → {booking.flight.to}</p>
                  <p className="text-sm text-gray-500">Booking ID: {booking.id}</p>
                  <p className="text-sm text-gray-500">Status: {booking.status}</p>
                </div>
                <div className="text-right">
                  <div className="font-bold text-lg">
                    {booking.currency} {booking.totalPrice.toLocaleString()}
                  </div>
                  {booking.status === 'confirmed' && (
                    <button
                      onClick={() => onCancelBooking(booking.id)}
                      className="mt-2 px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700"
                    >
                      Cancel
                    </button>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}