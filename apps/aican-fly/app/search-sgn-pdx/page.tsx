'use client';

import React, { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { Calendar, Plane, Users, DollarSign, Clock, AlertCircle } from 'lucide-react';

interface Flight {
  id: string;
  airline: string;
  price: {
    total: number;
    currency: string;
  };
  departure: {
    airport: string;
    at: string;
  };
  arrival: {
    airport: string;
    at: string;
  };
  duration: string;
  stops: number;
}

export default function SGNtoPDXSearch() {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [flights, setFlights] = useState<Flight[]>([]);
  const [cheapest, setCheapest] = useState<any>(null);
  const [departureDate, setDepartureDate] = useState('');
  const [returnDate, setReturnDate] = useState('');
  const [passengers, setPassengers] = useState(1);
  const [tripType, setTripType] = useState<'oneway' | 'roundtrip'>('oneway');

  // Auto-search on load with default date (tomorrow)
  useEffect(() => {
    const tomorrow = new Date();
    tomorrow.setDate(tomorrow.getDate() + 1);
    const defaultDate = tomorrow.toISOString().split('T')[0];
    setDepartureDate(defaultDate);

    // Auto-search after setting date
    setTimeout(() => searchFlights(defaultDate), 500);
  }, []);

  const searchFlights = async (date?: string) => {
    setLoading(true);
    try {
      const response = await fetch('/api/search/cheapest', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          origin: 'SGN',
          destination: 'PDX',
          departureDate: date || departureDate,
          returnDate: tripType === 'roundtrip' ? returnDate : null,
          passengers
        })
      });

      const data = await response.json();
      if (data.success) {
        setFlights(data.data.outbound);
        setCheapest(data.data.cheapest);
      }
    } catch (error) {
      console.error('Search failed:', error);
    } finally {
      setLoading(false);
    }
  };

  const bookFlight = (flight: Flight) => {
    // Navigate to checkout with flight details
    const params = new URLSearchParams({
      flightId: flight.id,
      price: flight.price.total.toString(),
      origin: 'SGN',
      destination: 'PDX',
      date: departureDate,
      airline: flight.airline
    });

    router.push(`/checkout?${params.toString()}`);
  };

  const formatTime = (datetime: string) => {
    return new Date(datetime).toLocaleTimeString('en-US', {
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const formatDuration = (duration: string) => {
    const match = duration.match(/PT(\d+)H(\d+)M/);
    if (match) {
      return `${match[1]}h ${match[2]}m`;
    }
    return duration;
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      <div className="container mx-auto px-4 py-8">
        {/* Header */}
        <div className="text-center mb-8">
          <h1 className="text-4xl font-bold text-gray-800 mb-2">
            Ho Chi Minh City → Portland
          </h1>
          <p className="text-gray-600">Find the cheapest flights from SGN to PDX</p>
        </div>

        {/* Search Form */}
        <div className="bg-white rounded-2xl shadow-xl p-6 mb-8">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            {/* Trip Type */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Trip Type
              </label>
              <select
                value={tripType}
                onChange={(e) => setTripType(e.target.value as 'oneway' | 'roundtrip')}
                className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500"
              >
                <option value="oneway">One Way</option>
                <option value="roundtrip">Round Trip</option>
              </select>
            </div>

            {/* Departure Date */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                <Calendar className="inline w-4 h-4 mr-1" />
                Departure Date
              </label>
              <input
                type="date"
                value={departureDate}
                onChange={(e) => setDepartureDate(e.target.value)}
                className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500"
                min={new Date().toISOString().split('T')[0]}
              />
            </div>

            {/* Return Date */}
            {tripType === 'roundtrip' && (
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  <Calendar className="inline w-4 h-4 mr-1" />
                  Return Date
                </label>
                <input
                  type="date"
                  value={returnDate}
                  onChange={(e) => setReturnDate(e.target.value)}
                  className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500"
                  min={departureDate}
                />
              </div>
            )}

            {/* Passengers */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                <Users className="inline w-4 h-4 mr-1" />
                Passengers
              </label>
              <input
                type="number"
                value={passengers}
                onChange={(e) => setPassengers(parseInt(e.target.value))}
                className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500"
                min="1"
                max="9"
              />
            </div>
          </div>

          <button
            onClick={() => searchFlights()}
            disabled={loading}
            className="mt-4 w-full bg-blue-600 text-white py-3 rounded-lg hover:bg-blue-700 disabled:bg-gray-400 transition-colors font-semibold"
          >
            {loading ? 'Searching...' : 'Search Flights'}
          </button>
        </div>

        {/* Cheapest Flight Alert */}
        {cheapest && (
          <div className="bg-green-50 border-2 border-green-200 rounded-xl p-6 mb-6">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-lg font-semibold text-green-800 mb-2">
                  <DollarSign className="inline w-5 h-5 mr-1" />
                  Cheapest Option Found!
                </h3>
                <p className="text-gray-700">
                  {cheapest.outbound.airline} • {formatTime(cheapest.outbound.departure.at)} → {formatTime(cheapest.outbound.arrival.at)}
                </p>
                <p className="text-sm text-gray-600">
                  {cheapest.outbound.stops === 0 ? 'Direct' : `${cheapest.outbound.stops} stop${cheapest.outbound.stops > 1 ? 's' : ''}`} •
                  {' '}{formatDuration(cheapest.outbound.duration)}
                </p>
              </div>
              <div className="text-right">
                <p className="text-3xl font-bold text-green-700">
                  ${cheapest.outbound.price.total}
                </p>
                <button
                  onClick={() => bookFlight(cheapest.outbound)}
                  className="mt-2 bg-green-600 text-white px-6 py-2 rounded-lg hover:bg-green-700 transition-colors"
                >
                  Book This Flight
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Flight Results */}
        {flights.length > 0 && (
          <div className="bg-white rounded-2xl shadow-xl p-6">
            <h2 className="text-2xl font-bold mb-4">Available Flights</h2>
            <div className="space-y-4">
              {flights.map((flight) => (
                <div key={flight.id} className="border rounded-lg p-4 hover:shadow-lg transition-shadow">
                  <div className="flex items-center justify-between">
                    <div className="flex-1">
                      <div className="flex items-center gap-4 mb-2">
                        <Plane className="w-5 h-5 text-gray-500" />
                        <span className="font-semibold">{flight.airline}</span>
                        <span className="text-sm text-gray-500">Flight {flight.id}</span>
                      </div>
                      <div className="flex items-center gap-6">
                        <div>
                          <p className="text-2xl font-bold">{formatTime(flight.departure.at)}</p>
                          <p className="text-sm text-gray-600">{flight.departure.airport}</p>
                        </div>
                        <div className="flex-1 text-center">
                          <div className="border-t-2 border-gray-300 relative">
                            <Clock className="absolute -top-3 left-1/2 transform -translate-x-1/2 w-5 h-5 bg-white text-gray-500" />
                          </div>
                          <p className="text-sm text-gray-600 mt-2">{formatDuration(flight.duration)}</p>
                          <p className="text-xs text-gray-500">
                            {flight.stops === 0 ? 'Direct' : `${flight.stops} stop${flight.stops > 1 ? 's' : ''}`}
                          </p>
                        </div>
                        <div>
                          <p className="text-2xl font-bold">{formatTime(flight.arrival.at)}</p>
                          <p className="text-sm text-gray-600">{flight.arrival.airport}</p>
                        </div>
                      </div>
                    </div>
                    <div className="ml-8 text-right">
                      <p className="text-2xl font-bold text-blue-600">
                        ${flight.price.total}
                      </p>
                      <p className="text-sm text-gray-600 mb-2">per person</p>
                      <button
                        onClick={() => bookFlight(flight)}
                        className="bg-blue-600 text-white px-6 py-2 rounded-lg hover:bg-blue-700 transition-colors"
                      >
                        Select
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Loading State */}
        {loading && (
          <div className="text-center py-12">
            <div className="inline-flex items-center gap-2 text-gray-600">
              <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-gray-900"></div>
              Searching for the best deals...
            </div>
          </div>
        )}

        {/* Info Box */}
        <div className="mt-8 bg-blue-50 border border-blue-200 rounded-lg p-4">
          <div className="flex items-start gap-2">
            <AlertCircle className="w-5 h-5 text-blue-600 mt-0.5" />
            <div>
              <p className="text-sm text-blue-800 font-semibold">Ready for Real Booking!</p>
              <p className="text-sm text-blue-700">
                This system is configured with Stripe test keys and can process real transactions in test mode.
                Select any flight to proceed with a secure checkout using Stripe Elements.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}