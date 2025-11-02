/**
 * Flight Search Form Component
 * Following Google Material Design & Microsoft Fluent UI patterns
 */

'use client'

import { useState } from 'react'

interface FlightSearchParams {
  origin: string
  destination: string  
  departureDate: string
  returnDate?: string
  passengers: number
  cabinClass: 'economy' | 'premium_economy' | 'business' | 'first'
}

interface FlightSearchFormProps {
  onSearch: (params: FlightSearchParams) => void
  isLoading: boolean
  searchHistory: FlightSearchParams[]
}

// Popular airports for enterprise UX (Google-style suggestions)
const POPULAR_AIRPORTS = [
  { code: 'LHR', name: 'London Heathrow', city: 'London' },
  { code: 'JFK', name: 'John F. Kennedy', city: 'New York' },
  { code: 'LAX', name: 'Los Angeles International', city: 'Los Angeles' },
  { code: 'CDG', name: 'Charles de Gaulle', city: 'Paris' },
  { code: 'NRT', name: 'Narita International', city: 'Tokyo' },
  { code: 'SFO', name: 'San Francisco International', city: 'San Francisco' },
  { code: 'DXB', name: 'Dubai International', city: 'Dubai' },
  { code: 'SIN', name: 'Singapore Changi', city: 'Singapore' },
]

export function FlightSearchForm({ onSearch, isLoading, searchHistory }: FlightSearchFormProps) {
  const [formData, setFormData] = useState<FlightSearchParams>({
    origin: '',
    destination: '',
    departureDate: '',
    returnDate: '',
    passengers: 1,
    cabinClass: 'economy'
  })
  
  const [isRoundTrip, setIsRoundTrip] = useState(true)
  const [errors, setErrors] = useState<Record<string, string>>({})

  // Enterprise form validation (Microsoft-style)
  const validateForm = (): boolean => {
    const newErrors: Record<string, string> = {}

    if (!formData.origin.trim()) {
      newErrors.origin = 'Origin airport is required'
    }
    
    if (!formData.destination.trim()) {
      newErrors.destination = 'Destination airport is required'
    }
    
    if (formData.origin === formData.destination) {
      newErrors.destination = 'Origin and destination must be different'
    }
    
    if (!formData.departureDate) {
      newErrors.departureDate = 'Departure date is required'
    }
    
    if (isRoundTrip && !formData.returnDate) {
      newErrors.returnDate = 'Return date is required for round-trip flights'
    }
    
    if (formData.passengers < 1 || formData.passengers > 9) {
      newErrors.passengers = 'Passengers must be between 1 and 9'
    }
    
    // Date validation (enterprise business rules)
    const today = new Date().toISOString().split('T')[0]
    if (formData.departureDate < today) {
      newErrors.departureDate = 'Departure date cannot be in the past'
    }
    
    if (isRoundTrip && formData.returnDate && formData.returnDate < formData.departureDate) {
      newErrors.returnDate = 'Return date must be after departure date'
    }

    setErrors(newErrors)
    return Object.keys(newErrors).length === 0
  }

  // AWS Lambda-style form submission
  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    
    if (!validateForm()) {
      return
    }

    const searchParams: FlightSearchParams = {
      ...formData,
      returnDate: isRoundTrip ? formData.returnDate : undefined
    }

    // Enterprise analytics tracking (Google Analytics style)
    console.log('[Flight Search Form] Search initiated:', {
      searchType: isRoundTrip ? 'round-trip' : 'one-way',
      cabinClass: formData.cabinClass,
      passengers: formData.passengers,
      timestamp: new Date().toISOString()
    })

    onSearch(searchParams)
  }

  // Salesforce-style quick search from history
  const useHistorySearch = (historyItem: FlightSearchParams) => {
    setFormData(historyItem)
    setIsRoundTrip(!!historyItem.returnDate)
    setErrors({})
  }

  return (
    <div className="elevation-2 bg-white rounded-lg p-6">
      {/* Trip Type Toggle - Google Material Design */}
      <div className="flex space-x-4 mb-6">
        <label className="flex items-center cursor-pointer">
          <input
            type="radio"
            checked={isRoundTrip}
            onChange={() => setIsRoundTrip(true)}
            className="mr-2"
          />
          <span className="body-base font-medium">Round-trip</span>
        </label>
        <label className="flex items-center cursor-pointer">
          <input
            type="radio"
            checked={!isRoundTrip}
            onChange={() => setIsRoundTrip(false)}
            className="mr-2"
          />
          <span className="body-base font-medium">One-way</span>
        </label>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Origin & Destination Row */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label htmlFor="origin" className="block body-small font-medium mb-2">
              From
            </label>
            <input
              id="origin"
              type="text"
              value={formData.origin}
              onChange={(e) => setFormData(prev => ({ ...prev, origin: e.target.value.toUpperCase() }))}
              placeholder="e.g., LHR, JFK"
              className={`form-input ${errors.origin ? 'border-red-500' : ''}`}
              maxLength={3}
              disabled={isLoading}
            />
            {errors.origin && <p className="body-small text-red-600 mt-1">{errors.origin}</p>}
          </div>
          
          <div>
            <label htmlFor="destination" className="block body-small font-medium mb-2">
              To
            </label>
            <input
              id="destination"
              type="text"
              value={formData.destination}
              onChange={(e) => setFormData(prev => ({ ...prev, destination: e.target.value.toUpperCase() }))}
              placeholder="e.g., LAX, CDG"
              className={`form-input ${errors.destination ? 'border-red-500' : ''}`}
              maxLength={3}
              disabled={isLoading}
            />
            {errors.destination && <p className="body-small text-red-600 mt-1">{errors.destination}</p>}
          </div>
        </div>

        {/* Date Selection Row */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label htmlFor="departureDate" className="block body-small font-medium mb-2">
              Departure Date
            </label>
            <input
              id="departureDate"
              type="date"
              value={formData.departureDate}
              onChange={(e) => setFormData(prev => ({ ...prev, departureDate: e.target.value }))}
              className={`form-input ${errors.departureDate ? 'border-red-500' : ''}`}
              disabled={isLoading}
            />
            {errors.departureDate && <p className="body-small text-red-600 mt-1">{errors.departureDate}</p>}
          </div>
          
          {isRoundTrip && (
            <div>
              <label htmlFor="returnDate" className="block body-small font-medium mb-2">
                Return Date
              </label>
              <input
                id="returnDate"
                type="date"
                value={formData.returnDate || ''}
                onChange={(e) => setFormData(prev => ({ ...prev, returnDate: e.target.value }))}
                className={`form-input ${errors.returnDate ? 'border-red-500' : ''}`}
                disabled={isLoading}
              />
              {errors.returnDate && <p className="body-small text-red-600 mt-1">{errors.returnDate}</p>}
            </div>
          )}
        </div>

        {/* Passengers & Cabin Class Row */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label htmlFor="passengers" className="block body-small font-medium mb-2">
              Passengers
            </label>
            <select
              id="passengers"
              value={formData.passengers}
              onChange={(e) => setFormData(prev => ({ ...prev, passengers: parseInt(e.target.value) }))}
              className={`form-input ${errors.passengers ? 'border-red-500' : ''}`}
              disabled={isLoading}
            >
              {[1, 2, 3, 4, 5, 6, 7, 8, 9].map(num => (
                <option key={num} value={num}>{num} {num === 1 ? 'Passenger' : 'Passengers'}</option>
              ))}
            </select>
            {errors.passengers && <p className="body-small text-red-600 mt-1">{errors.passengers}</p>}
          </div>
          
          <div>
            <label htmlFor="cabinClass" className="block body-small font-medium mb-2">
              Cabin Class
            </label>
            <select
              id="cabinClass"
              value={formData.cabinClass}
              onChange={(e) => setFormData(prev => ({ ...prev, cabinClass: e.target.value as any }))}
              className="form-input"
              disabled={isLoading}
            >
              <option value="economy">Economy</option>
              <option value="premium_economy">Premium Economy</option>
              <option value="business">Business</option>
              <option value="first">First Class</option>
            </select>
          </div>
        </div>

        {/* Search Button */}
        <div className="flex justify-center pt-4">
          <button
            type="submit"
            disabled={isLoading}
            className="btn-primary px-8 py-3 text-lg font-semibold min-w-[200px]"
          >
            {isLoading ? 'Searching...' : 'Search Flights'}
          </button>
        </div>
      </form>

      {/* Popular Airports Quick Access */}
      <div className="mt-8 pt-6 border-t border-gray-200">
        <h3 className="body-base font-medium mb-3">Popular Destinations</h3>
        <div className="flex flex-wrap gap-2">
          {POPULAR_AIRPORTS.slice(0, 6).map(airport => (
            <button
              key={airport.code}
              type="button"
              onClick={() => setFormData(prev => ({ ...prev, destination: airport.code }))}
              className="px-3 py-1 text-sm bg-gray-100 hover:bg-gray-200 rounded-md transition-colors"
              disabled={isLoading}
            >
              {airport.code} - {airport.city}
            </button>
          ))}
        </div>
      </div>

      {/* Search History - Salesforce-style */}
      {searchHistory.length > 0 && (
        <div className="mt-6 pt-6 border-t border-gray-200">
          <h3 className="body-base font-medium mb-3">Recent Searches</h3>
          <div className="space-y-2">
            {searchHistory.slice(0, 3).map((search, index) => (
              <button
                key={index}
                type="button"
                onClick={() => useHistorySearch(search)}
                className="w-full text-left p-3 rounded-md bg-gray-50 hover:bg-gray-100 transition-colors"
                disabled={isLoading}
              >
                <div className="flex justify-between items-center">
                  <span className="body-small">
                    {search.origin} → {search.destination}
                  </span>
                  <span className="body-small text-gray-500">
                    {search.departureDate}
                  </span>
                </div>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}