'use client'

import { Flight } from '@/types'

interface Props {
  flights: Flight[]
  onBook: (flight: Flight) => void
  selectedFlight: Flight | null
}

export function FlightResults({ flights, onBook, selectedFlight }: Props) {
  return (
    <div className="mt-8">
      <h2 className="text-2xl font-bold mb-6">Available Flights ({flights.length})</h2>
      <div className="space-y-4">
        {flights.map((flight) => (
          <div key={flight.id} className="flight-card">
            <div className="flex justify-between items-center">
              <div className="flex-1">
                <div className="flex items-center gap-4 mb-2">
                  <span className="font-semibold text-lg">{flight.airline}</span>
                  <span className="text-gray-600">{flight.flightNumber}</span>
                </div>
                <div className="grid grid-cols-3 gap-4">
                  <div>
                    <div className="font-medium">{flight.from}</div>
                    <div className="text-sm text-gray-600">{flight.departTime}</div>
                  </div>
                  <div className="text-center">
                    <div className="text-sm text-gray-600">{flight.duration}</div>
                    <div className="text-xs">{flight.stops === 0 ? 'Direct' : `${flight.stops} stops`}</div>
                  </div>
                  <div>
                    <div className="font-medium">{flight.to}</div>
                    <div className="text-sm text-gray-600">{flight.arriveTime}</div>
                  </div>
                </div>
              </div>
              <div className="text-right">
                <div className="price-display">
                  {flight.currency} {flight.price.toLocaleString()}
                </div>
                <button
                  onClick={() => onBook(flight)}
                  disabled={selectedFlight?.id === flight.id}
                  className="mt-2 px-6 py-2 bg-green-600 text-white rounded-md hover:bg-green-700 disabled:opacity-50"
                >
                  {selectedFlight?.id === flight.id ? 'Booking...' : 'Book Now'}
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}