'use client';

import { useState } from 'react';
import { Search, Calendar, Users, MapPin, ArrowRightLeft } from 'lucide-react';

interface FlightSearchFormProps {
  onSearch: (criteria: any) => void;
  isLoading: boolean;
}

interface SearchCriteria {
  from: string;
  to: string;
  departure: string;
  return?: string;
  passengers: {
    adults: number;
    children: number;
    infants: number;
  };
  tripType: 'one-way' | 'round-trip';
  cabin: 'economy' | 'premium-economy' | 'business' | 'first';
}

export default function FlightSearchForm({ onSearch, isLoading }: FlightSearchFormProps) {
  const [searchCriteria, setSearchCriteria] = useState<SearchCriteria>({
    from: '',
    to: '',
    departure: '',
    return: '',
    passengers: {
      adults: 1,
      children: 0,
      infants: 0
    },
    tripType: 'round-trip',
    cabin: 'economy'
  });

  const [showPassengerDropdown, setShowPassengerDropdown] = useState(false);
  const [errors, setErrors] = useState<Record<string, string>>({});

  // Popular airports for quick selection
  const popularAirports = [
    { code: 'JFK', name: 'New York JFK', city: 'New York' },
    { code: 'LAX', name: 'Los Angeles', city: 'Los Angeles' },
    { code: 'ORD', name: 'Chicago O\'Hare', city: 'Chicago' },
    { code: 'MIA', name: 'Miami International', city: 'Miami' },
    { code: 'SFO', name: 'San Francisco', city: 'San Francisco' },
    { code: 'LAS', name: 'Las Vegas McCarran', city: 'Las Vegas' },
    { code: 'SEA', name: 'Seattle-Tacoma', city: 'Seattle' },
    { code: 'DEN', name: 'Denver International', city: 'Denver' }
  ];

  const validateForm = (): boolean => {
    const newErrors: Record<string, string> = {};

    if (!searchCriteria.from) {
      newErrors.from = 'Please select departure city';
    }
    if (!searchCriteria.to) {
      newErrors.to = 'Please select destination city';
    }
    if (searchCriteria.from === searchCriteria.to) {
      newErrors.to = 'Departure and destination must be different';
    }
    if (!searchCriteria.departure) {
      newErrors.departure = 'Please select departure date';
    }
    if (searchCriteria.tripType === 'round-trip' && !searchCriteria.return) {
      newErrors.return = 'Please select return date';
    }
    
    // Check if departure date is in the future
    const departureDate = new Date(searchCriteria.departure);
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    
    if (departureDate < today) {
      newErrors.departure = 'Departure date must be today or in the future';
    }

    // Check if return date is after departure date
    if (searchCriteria.tripType === 'round-trip' && searchCriteria.return) {
      const returnDate = new Date(searchCriteria.return);
      if (returnDate <= departureDate) {
        newErrors.return = 'Return date must be after departure date';
      }
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    
    if (validateForm()) {
      onSearch(searchCriteria);
    }
  };

  const handleSwapCities = () => {
    setSearchCriteria(prev => ({
      ...prev,
      from: prev.to,
      to: prev.from
    }));
  };

  const updatePassengerCount = (type: 'adults' | 'children' | 'infants', change: number) => {
    setSearchCriteria(prev => ({
      ...prev,
      passengers: {
        ...prev.passengers,
        [type]: Math.max(0, prev.passengers[type] + change)
      }
    }));
  };

  const getTotalPassengers = () => {
    return searchCriteria.passengers.adults + searchCriteria.passengers.children + searchCriteria.passengers.infants;
  };

  const getMinDate = () => {
    const today = new Date();
    return today.toISOString().split('T')[0];
  };

  const getMinReturnDate = () => {
    if (!searchCriteria.departure) return getMinDate();
    return searchCriteria.departure;
  };

  return (
    <div className="bg-white rounded-2xl shadow-xl p-8 max-w-4xl mx-auto">
      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Trip Type Selection */}
        <div className="flex space-x-4">
          <label className="flex items-center">
            <input
              type="radio"
              value="round-trip"
              checked={searchCriteria.tripType === 'round-trip'}
              onChange={(e) => setSearchCriteria(prev => ({ ...prev, tripType: 'round-trip' }))}
              className="mr-2 text-blue-600"
            />
            <span className="text-gray-700">Round Trip</span>
          </label>
          <label className="flex items-center">
            <input
              type="radio"
              value="one-way"
              checked={searchCriteria.tripType === 'one-way'}
              onChange={(e) => setSearchCriteria(prev => ({ ...prev, tripType: 'one-way' }))}
              className="mr-2 text-blue-600"
            />
            <span className="text-gray-700">One Way</span>
          </label>
        </div>

        {/* From/To Section */}
        <div className="grid md:grid-cols-3 gap-4 items-end">
          <div className="space-y-2">
            <label className="block text-sm font-medium text-gray-700">
              <MapPin className="inline h-4 w-4 mr-1" />
              From
            </label>
            <select
              value={searchCriteria.from}
              onChange={(e) => setSearchCriteria(prev => ({ ...prev, from: e.target.value }))}
              className={`w-full p-3 border rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 ${
                errors.from ? 'border-red-500' : 'border-gray-300'
              }`}
            >
              <option value="">Select departure city</option>
              {popularAirports.map(airport => (
                <option key={airport.code} value={airport.code}>
                  {airport.code} - {airport.name}
                </option>
              ))}
            </select>
            {errors.from && <p className="text-red-500 text-sm">{errors.from}</p>}
          </div>

          <div className="flex justify-center">
            <button
              type="button"
              onClick={handleSwapCities}
              className="p-2 text-blue-600 hover:bg-blue-50 rounded-full transition-colors"
            >
              <ArrowRightLeft className="h-5 w-5" />
            </button>
          </div>

          <div className="space-y-2">
            <label className="block text-sm font-medium text-gray-700">
              <MapPin className="inline h-4 w-4 mr-1" />
              To
            </label>
            <select
              value={searchCriteria.to}
              onChange={(e) => setSearchCriteria(prev => ({ ...prev, to: e.target.value }))}
              className={`w-full p-3 border rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 ${
                errors.to ? 'border-red-500' : 'border-gray-300'
              }`}
            >
              <option value="">Select destination city</option>
              {popularAirports.map(airport => (
                <option key={airport.code} value={airport.code}>
                  {airport.code} - {airport.name}
                </option>
              ))}
            </select>
            {errors.to && <p className="text-red-500 text-sm">{errors.to}</p>}
          </div>
        </div>

        {/* Dates Section */}
        <div className={`grid gap-4 ${searchCriteria.tripType === 'round-trip' ? 'md:grid-cols-2' : 'md:grid-cols-1'}`}>
          <div className="space-y-2">
            <label className="block text-sm font-medium text-gray-700">
              <Calendar className="inline h-4 w-4 mr-1" />
              Departure Date
            </label>
            <input
              type="date"
              value={searchCriteria.departure}
              min={getMinDate()}
              onChange={(e) => setSearchCriteria(prev => ({ ...prev, departure: e.target.value }))}
              className={`w-full p-3 border rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 ${
                errors.departure ? 'border-red-500' : 'border-gray-300'
              }`}
            />
            {errors.departure && <p className="text-red-500 text-sm">{errors.departure}</p>}
          </div>

          {searchCriteria.tripType === 'round-trip' && (
            <div className="space-y-2">
              <label className="block text-sm font-medium text-gray-700">
                <Calendar className="inline h-4 w-4 mr-1" />
                Return Date
              </label>
              <input
                type="date"
                value={searchCriteria.return || ''}
                min={getMinReturnDate()}
                onChange={(e) => setSearchCriteria(prev => ({ ...prev, return: e.target.value }))}
                className={`w-full p-3 border rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 ${
                  errors.return ? 'border-red-500' : 'border-gray-300'
                }`}
              />
              {errors.return && <p className="text-red-500 text-sm">{errors.return}</p>}
            </div>
          )}
        </div>

        {/* Passengers and Cabin */}
        <div className="grid md:grid-cols-2 gap-4">
          <div className="space-y-2 relative">
            <label className="block text-sm font-medium text-gray-700">
              <Users className="inline h-4 w-4 mr-1" />
              Passengers
            </label>
            <button
              type="button"
              onClick={() => setShowPassengerDropdown(!showPassengerDropdown)}
              className="w-full p-3 border border-gray-300 rounded-lg text-left focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            >
              {getTotalPassengers()} {getTotalPassengers() === 1 ? 'Passenger' : 'Passengers'}
            </button>
            
            {showPassengerDropdown && (
              <div className="absolute top-full left-0 right-0 bg-white border border-gray-300 rounded-lg shadow-lg p-4 z-10">
                <div className="space-y-3">
                  <div className="flex justify-between items-center">
                    <span>Adults (12+)</span>
                    <div className="flex items-center space-x-2">
                      <button
                        type="button"
                        onClick={() => updatePassengerCount('adults', -1)}
                        disabled={searchCriteria.passengers.adults <= 1}
                        className="w-8 h-8 rounded-full border border-gray-300 flex items-center justify-center disabled:opacity-50"
                      >
                        -
                      </button>
                      <span className="w-8 text-center">{searchCriteria.passengers.adults}</span>
                      <button
                        type="button"
                        onClick={() => updatePassengerCount('adults', 1)}
                        className="w-8 h-8 rounded-full border border-gray-300 flex items-center justify-center"
                      >
                        +
                      </button>
                    </div>
                  </div>
                  
                  <div className="flex justify-between items-center">
                    <span>Children (2-11)</span>
                    <div className="flex items-center space-x-2">
                      <button
                        type="button"
                        onClick={() => updatePassengerCount('children', -1)}
                        disabled={searchCriteria.passengers.children <= 0}
                        className="w-8 h-8 rounded-full border border-gray-300 flex items-center justify-center disabled:opacity-50"
                      >
                        -
                      </button>
                      <span className="w-8 text-center">{searchCriteria.passengers.children}</span>
                      <button
                        type="button"
                        onClick={() => updatePassengerCount('children', 1)}
                        className="w-8 h-8 rounded-full border border-gray-300 flex items-center justify-center"
                      >
                        +
                      </button>
                    </div>
                  </div>
                  
                  <div className="flex justify-between items-center">
                    <span>Infants (0-2)</span>
                    <div className="flex items-center space-x-2">
                      <button
                        type="button"
                        onClick={() => updatePassengerCount('infants', -1)}
                        disabled={searchCriteria.passengers.infants <= 0}
                        className="w-8 h-8 rounded-full border border-gray-300 flex items-center justify-center disabled:opacity-50"
                      >
                        -
                      </button>
                      <span className="w-8 text-center">{searchCriteria.passengers.infants}</span>
                      <button
                        type="button"
                        onClick={() => updatePassengerCount('infants', 1)}
                        disabled={searchCriteria.passengers.infants >= searchCriteria.passengers.adults}
                        className="w-8 h-8 rounded-full border border-gray-300 flex items-center justify-center disabled:opacity-50"
                      >
                        +
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>

          <div className="space-y-2">
            <label className="block text-sm font-medium text-gray-700">
              Cabin Class
            </label>
            <select
              value={searchCriteria.cabin}
              onChange={(e) => setSearchCriteria(prev => ({ ...prev, cabin: e.target.value as any }))}
              className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            >
              <option value="economy">Economy</option>
              <option value="premium-economy">Premium Economy</option>
              <option value="business">Business</option>
              <option value="first">First Class</option>
            </select>
          </div>
        </div>

        {/* Search Button */}
        <div className="text-center">
          <button
            type="submit"
            disabled={isLoading}
            className="bg-blue-600 text-white px-12 py-4 rounded-xl text-lg font-semibold hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            {isLoading ? (
              <span className="flex items-center">
                <svg className="animate-spin -ml-1 mr-3 h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                Searching Flights...
              </span>
            ) : (
              <span className="flex items-center">
                <Search className="mr-2 h-5 w-5" />
                Search Flights
              </span>
            )}
          </button>
        </div>
      </form>
    </div>
  );
}