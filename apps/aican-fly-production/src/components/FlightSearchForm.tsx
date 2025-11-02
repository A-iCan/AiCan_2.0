'use client'

import { useState } from 'react'
import { SearchParams } from '@/types'

interface Props {
  onSearch: (params: SearchParams) => void
  isLoading: boolean
}

export function FlightSearchForm({ onSearch, isLoading }: Props) {
  const [searchParams, setSearchParams] = useState<SearchParams>({
    from: '',
    to: '',
    departDate: '',
    returnDate: '',
    passengers: 1,
    class: 'economy'
  })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSearch(searchParams)
  }

  return (
    <form onSubmit={handleSubmit} className="booking-form">
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-700">From</label>
          <input
            type="text"
            placeholder="Departure city"
            value={searchParams.from}
            onChange={(e) => setSearchParams(prev => ({...prev, from: e.target.value}))}
            className="mt-1 block w-full rounded-md border-gray-300 shadow-sm"
            required
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700">To</label>
          <input
            type="text"
            placeholder="Destination city"
            value={searchParams.to}
            onChange={(e) => setSearchParams(prev => ({...prev, to: e.target.value}))}
            className="mt-1 block w-full rounded-md border-gray-300 shadow-sm"
            required
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700">Depart</label>
          <input
            type="date"
            value={searchParams.departDate}
            onChange={(e) => setSearchParams(prev => ({...prev, departDate: e.target.value}))}
            className="mt-1 block w-full rounded-md border-gray-300 shadow-sm"
            required
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700">Return</label>
          <input
            type="date"
            value={searchParams.returnDate}
            onChange={(e) => setSearchParams(prev => ({...prev, returnDate: e.target.value}))}
            className="mt-1 block w-full rounded-md border-gray-300 shadow-sm"
          />
        </div>
      </div>

      <div className="flex justify-between items-end mt-4">
        <div className="flex gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700">Passengers</label>
            <select
              value={searchParams.passengers}
              onChange={(e) => setSearchParams(prev => ({...prev, passengers: Number(e.target.value)}))}
              className="mt-1 block rounded-md border-gray-300 shadow-sm"
            >
              {[1,2,3,4,5,6].map(num => (
                <option key={num} value={num}>{num} passenger{num > 1 ? 's' : ''}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700">Class</label>
            <select
              value={searchParams.class}
              onChange={(e) => setSearchParams(prev => ({...prev, class: e.target.value as 'economy' | 'business' | 'first'}))}
              className="mt-1 block rounded-md border-gray-300 shadow-sm"
            >
              <option value="economy">Economy</option>
              <option value="business">Business</option>
              <option value="first">First Class</option>
            </select>
          </div>
        </div>

        <button
          type="submit"
          disabled={isLoading}
          className="px-8 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700 disabled:opacity-50"
        >
          {isLoading ? 'Searching...' : 'Search Flights ✈️'}
        </button>
      </div>
    </form>
  )
}