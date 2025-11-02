'use client';

import { useState } from 'react';
import { Plane, Clock, MapPin, DollarSign, Filter, Star, Wifi, Coffee, UtensilsCrossed } from 'lucide-react';

interface Flight {
  id: string;
  airline: string;
  flightNumber: string;
  departure: {
    airport: string;
    code: string;
    time: string;
    date: string;
  };
  arrival: {
    airport: string;
    code: string;
    time: string;
    date: string;
  };
  duration: string;
  price: {
    amount: number;
    currency: string;
  };
  stops: number;
  cabin: string;
  available: boolean;
}

interface FlightResultsProps {
  flights: Flight[];
  onSelectFlight: (flight: Flight) => void;
  searchCriteria: any;
}

export default function FlightResults({ flights, onSelectFlight, searchCriteria }: FlightResultsProps) {
  const [sortBy, setSortBy] = useState<'price' | 'duration' | 'departure'>('price');
  const [filterBy, setFilterBy] = useState({
    maxPrice: 1000,
    maxStops: 2,
    airlines: [] as string[],
    departureTime: 'any'
  });
  const [showFilters, setShowFilters] = useState(false);

  // Get unique airlines for filter
  const uniqueAirlines = Array.from(new Set(flights.map(flight => flight.airline)));

  // Sort flights based on selected criteria
  const sortedFlights = [...flights].sort((a, b) => {
    switch (sortBy) {
      case 'price':
        return a.price.amount - b.price.amount;
      case 'duration':
        const aDuration = parseInt(a.duration.replace(/[^\d]/g, ''));
        const bDuration = parseInt(b.duration.replace(/[^\d]/g, ''));
        return aDuration - bDuration;
      case 'departure':
        return a.departure.time.localeCompare(b.departure.time);
      default:
        return 0;
    }
  });

  // Apply filters
  const filteredFlights = sortedFlights.filter(flight => {
    if (flight.price.amount > filterBy.maxPrice) return false;
    if (flight.stops > filterBy.maxStops) return false;
    if (filterBy.airlines.length > 0 && !filterBy.airlines.includes(flight.airline)) return false;
    
    if (filterBy.departureTime !== 'any') {
      const hour = parseInt(flight.departure.time.split(':')[0]);
      switch (filterBy.departureTime) {
        case 'morning':
          if (hour < 6 || hour >= 12) return false;
          break;
        case 'afternoon':
          if (hour < 12 || hour >= 18) return false;
          break;
        case 'evening':
          if (hour < 18 || hour >= 24) return false;
          break;
        case 'night':
          if (hour >= 6 && hour < 18) return false;
          break;
      }
    }
    
    return true;
  });

  const formatDate = (dateStr: string) => {
    return new Date(dateStr).toLocaleDateString('en-US', {
      weekday: 'short',
      month: 'short',
      day: 'numeric'
    });
  };

  const getStopsText = (stops: number) => {
    if (stops === 0) return 'Nonstop';
    if (stops === 1) return '1 stop';
    return `${stops} stops`;
  };

  const getAirlineRating = (airline: string) => {
    // Mock airline ratings - in production, this would come from real data
    const ratings: { [key: string]: number } = {
      'American Airlines': 4.2,
      'United Airlines': 4.0,
      'Delta Air Lines': 4.4,
      'Southwest Airlines': 4.3,
      'JetBlue Airways': 4.5
    };
    return ratings[airline] || 4.0;
  };

  const getDepartureTimeCategory = (time: string) => {
    const hour = parseInt(time.split(':')[0]);
    if (hour >= 6 && hour < 12) return 'Morning';
    if (hour >= 12 && hour < 18) return 'Afternoon';
    if (hour >= 18 && hour < 24) return 'Evening';
    return 'Night';
  };

  return (
    <div className="space-y-6">
      {/* Results Summary */}
      <div className="bg-white rounded-lg p-6 shadow-sm">
        <div className="flex justify-between items-center mb-4">
          <div>
            <h3 className="text-lg font-semibold text-gray-900">
              {searchCriteria?.from} → {searchCriteria?.to}
            </h3>
            <p className="text-gray-600">
              {searchCriteria?.departure && formatDate(searchCriteria.departure)}
              {searchCriteria?.return && ` - ${formatDate(searchCriteria.return)}`} • 
              {' '}{searchCriteria?.passengers?.adults || 1} passenger{((searchCriteria?.passengers?.adults || 1) > 1) ? 's' : ''}
            </p>
          </div>
          <div className="text-right">
            <p className="text-sm text-gray-500">Found {filteredFlights.length} flights</p>
            <p className="text-lg font-semibold text-blue-600">
              From ${Math.min(...filteredFlights.map(f => f.price.amount))}
            </p>
          </div>
        </div>
      </div>

      {/* Sort and Filter Controls */}
      <div className="bg-white rounded-lg p-4 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center space-x-4">
            <label className="text-sm font-medium text-gray-700">Sort by:</label>
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as any)}
              className="border border-gray-300 rounded-md px-3 py-1 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            >
              <option value="price">Price (Low to High)</option>
              <option value="duration">Duration (Shortest)</option>
              <option value="departure">Departure Time</option>
            </select>
          </div>
          
          <button
            onClick={() => setShowFilters(!showFilters)}
            className="flex items-center space-x-2 text-blue-600 hover:text-blue-700"
          >
            <Filter className="h-4 w-4" />
            <span>Filters</span>
          </button>
        </div>

        {/* Filter Panel */}
        {showFilters && (
          <div className="mt-4 pt-4 border-t border-gray-200 grid md:grid-cols-4 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Max Price: ${filterBy.maxPrice}
              </label>
              <input
                type="range"
                min="100"
                max="1500"
                value={filterBy.maxPrice}
                onChange={(e) => setFilterBy(prev => ({ ...prev, maxPrice: parseInt(e.target.value) }))}
                className="w-full"
              />
            </div>
            
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Max Stops</label>
              <select
                value={filterBy.maxStops}
                onChange={(e) => setFilterBy(prev => ({ ...prev, maxStops: parseInt(e.target.value) }))}
                className="w-full border border-gray-300 rounded-md px-3 py-1 text-sm"
              >
                <option value={0}>Nonstop only</option>
                <option value={1}>Up to 1 stop</option>
                <option value={2}>Up to 2 stops</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Departure Time</label>
              <select
                value={filterBy.departureTime}
                onChange={(e) => setFilterBy(prev => ({ ...prev, departureTime: e.target.value }))}
                className="w-full border border-gray-300 rounded-md px-3 py-1 text-sm"
              >
                <option value="any">Any time</option>
                <option value="morning">Morning (6AM-12PM)</option>
                <option value="afternoon">Afternoon (12PM-6PM)</option>
                <option value="evening">Evening (6PM-12AM)</option>
                <option value="night">Night (12AM-6AM)</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Airlines</label>
              <div className="space-y-1 max-h-24 overflow-y-auto">
                {uniqueAirlines.map(airline => (
                  <label key={airline} className="flex items-center text-sm">
                    <input
                      type="checkbox"
                      checked={filterBy.airlines.includes(airline)}
                      onChange={(e) => {
                        if (e.target.checked) {
                          setFilterBy(prev => ({ ...prev, airlines: [...prev.airlines, airline] }));
                        } else {
                          setFilterBy(prev => ({ ...prev, airlines: prev.airlines.filter(a => a !== airline) }));
                        }
                      }}
                      className="mr-2"
                    />
                    {airline}
                  </label>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Flight Results */}
      <div className="space-y-4">
        {filteredFlights.length === 0 ? (
          <div className="bg-white rounded-lg p-8 text-center shadow-sm">
            <Plane className="h-12 w-12 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">No flights found</h3>
            <p className="text-gray-600">Try adjusting your filters or search criteria.</p>
          </div>
        ) : (
          filteredFlights.map((flight) => (
            <div key={flight.id} className="bg-white rounded-lg p-6 shadow-sm hover:shadow-md transition-shadow">
              <div className="flex items-center justify-between">
                {/* Flight Info */}
                <div className="flex-1">
                  <div className="flex items-center space-x-4 mb-4">
                    <div className="text-sm font-medium text-gray-900">{flight.airline}</div>
                    <div className="text-sm text-gray-500">{flight.flightNumber}</div>
                    <div className="flex items-center space-x-1">
                      <Star className="h-4 w-4 text-yellow-400 fill-current" />
                      <span className="text-sm text-gray-600">{getAirlineRating(flight.airline)}</span>
                    </div>
                  </div>

                  <div className="grid grid-cols-3 gap-4 items-center">
                    {/* Departure */}
                    <div>
                      <div className="text-2xl font-bold text-gray-900">{flight.departure.time}</div>
                      <div className="text-sm text-gray-600">{flight.departure.code}</div>
                      <div className="text-xs text-gray-500">{formatDate(flight.departure.date)}</div>
                      <div className="text-xs text-blue-600">{getDepartureTimeCategory(flight.departure.time)}</div>
                    </div>

                    {/* Flight Path */}
                    <div className="text-center">
                      <div className="flex items-center justify-center space-x-2 mb-1">
                        <div className="h-px bg-gray-300 flex-1"></div>
                        <Plane className="h-4 w-4 text-blue-600" />
                        <div className="h-px bg-gray-300 flex-1"></div>
                      </div>
                      <div className="text-sm text-gray-600">{flight.duration}</div>
                      <div className="text-xs text-gray-500">{getStopsText(flight.stops)}</div>
                    </div>

                    {/* Arrival */}
                    <div className="text-right">
                      <div className="text-2xl font-bold text-gray-900">{flight.arrival.time}</div>
                      <div className="text-sm text-gray-600">{flight.arrival.code}</div>
                      <div className="text-xs text-gray-500">{formatDate(flight.arrival.date)}</div>
                    </div>
                  </div>

                  {/* Amenities */}
                  <div className="flex items-center space-x-4 mt-4">
                    <div className="flex items-center space-x-1 text-xs text-gray-500">
                      <Wifi className="h-3 w-3" />
                      <span>Wi-Fi</span>
                    </div>
                    <div className="flex items-center space-x-1 text-xs text-gray-500">
                      <UtensilsCrossed className="h-3 w-3" />
                      <span>Meal</span>
                    </div>
                    <div className="flex items-center space-x-1 text-xs text-gray-500">
                      <Coffee className="h-3 w-3" />
                      <span>Refreshments</span>
                    </div>
                  </div>
                </div>

                {/* Price and Select */}
                <div className="ml-6 text-right">
                  <div className="mb-4">
                    <div className="text-3xl font-bold text-blue-600">
                      ${flight.price.amount}
                    </div>
                    <div className="text-sm text-gray-500">per person</div>
                    <div className="text-xs text-green-600">Free cancellation</div>
                  </div>
                  
                  <button
                    onClick={() => onSelectFlight(flight)}
                    disabled={!flight.available}
                    className="bg-blue-600 text-white px-6 py-3 rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors font-medium"
                  >
                    {flight.available ? 'Select Flight' : 'Unavailable'}
                  </button>
                  
                  <div className="mt-2">
                    <button className="text-sm text-blue-600 hover:text-blue-700">
                      Flight details
                    </button>
                  </div>
                </div>
              </div>
            </div>
          ))
        )}
      </div>

      {/* Load More / Pagination */}
      {filteredFlights.length > 0 && (
        <div className="text-center">
          <button className="text-blue-600 hover:text-blue-700 font-medium">
            Load more flights
          </button>
        </div>
      )}
    </div>
  );
}