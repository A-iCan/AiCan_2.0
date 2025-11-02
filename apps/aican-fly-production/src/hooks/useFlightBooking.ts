import { useState, useCallback } from 'react';

interface FlightResult {
  id: string;
  airline: string;
  flightNumber: string;
  origin: string;
  destination: string;
  departureTime: string;
  arrivalTime: string;
  duration: string;
  price: number;
  currency: string;
  class: string;
  stops: number;
}

interface BookingData {
  confirmationCode: string;
  status: string;
  passenger: any;
  flight: FlightResult;
  totalPrice: number;
}

interface SearchCriteria {
  origin: string;
  destination: string;
  departureDate: string;
  returnDate?: string;
  passengers: number;
  class: string;
}

export function useFlightBooking() {
  const [searchResults, setSearchResults] = useState<FlightResult[]>([]);
  const [selectedFlight, setSelectedFlight] = useState<FlightResult | null>(null);
  const [bookingData, setBookingData] = useState<BookingData | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const searchFlights = useCallback(async (criteria: SearchCriteria) => {
    setIsLoading(true);
    setError(null);
    
    try {
      // Call Amadeus API through S² Lane 2 (Backend Coordination)
      const response = await fetch('/api/flights/search', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-S2-Lane': 'coordination'
        },
        body: JSON.stringify(criteria)
      });

      if (!response.ok) {
        throw new Error('Flight search failed');
      }

      const data = await response.json();
      setSearchResults(data.flights || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Search failed');
      setSearchResults([]);
    } finally {
      setIsLoading(false);
    }
  }, []);

  const selectFlight = useCallback((flight: FlightResult) => {
    setSelectedFlight(flight);
  }, []);

  const createBooking = useCallback(async (passengerData: any, paymentData: any) => {
    if (!selectedFlight) {
      throw new Error('No flight selected');
    }

    setIsLoading(true);
    setError(null);

    try {
      // Process booking through Stripe and Amadeus via S² Lane 3 (Security)
      const response = await fetch('/api/booking/create', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-S2-Lane': 'security'
        },
        body: JSON.stringify({
          flight: selectedFlight,
          passenger: passengerData,
          payment: paymentData
        })
      });

      if (!response.ok) {
        throw new Error('Booking failed');
      }

      const data = await response.json();
      setBookingData(data.booking);
      return data.booking;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Booking failed');
      throw err;
    } finally {
      setIsLoading(false);
    }
  }, [selectedFlight]);

  const resetSearch = useCallback(() => {
    setSearchResults([]);
    setSelectedFlight(null);
    setBookingData(null);
    setError(null);
  }, []);

  return {
    searchResults,
    selectedFlight,
    bookingData,
    isLoading,
    error,
    searchFlights,
    selectFlight,
    createBooking,
    resetSearch
  };
}