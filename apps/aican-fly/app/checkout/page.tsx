'use client';

import React, { useState, useEffect, useCallback } from 'react';
import { useSearchParams } from 'next/navigation';
import { loadStripe } from '@stripe/stripe-js';
import { Elements } from '@stripe/react-stripe-js';
import { CheckoutForm } from '@/components/checkout/CheckoutForm';

const stripePromise = loadStripe(process.env.NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY!);

export default function CheckoutPage() {
  const searchParams = useSearchParams();
  const [clientSecret, setClientSecret] = useState("");
  const [paymentIntentId, setPaymentIntentId] = useState("");
  const [validatedOffer, setValidatedOffer] = useState<any>(null);
  const [status, setStatus] = useState<'loading' | 'validating' | 'ready' | 'error' | 'success' | 'processing'>('loading');
  const [error, setError] = useState<string | null>(null);
  const [bookingResult, setBookingResult] = useState<any>(null);
  const [bookingStatus, setBookingStatus] = useState<string>('');

  // Get flight data from URL params (from search page)
  const flightId = searchParams.get('flightId');
  const price = searchParams.get('price');
  const origin = searchParams.get('origin');
  const destination = searchParams.get('destination');
  const date = searchParams.get('date');
  const airline = searchParams.get('airline');

  // Build flight offer from params or use mock
  const flightOfferInput = flightId ? {
    type: 'flight-offer',
    id: flightId,
    price: { currency: "USD", total: price || "450.50" },
    origin,
    destination,
    date,
    airline
  } : {
    type: 'flight-offer',
    id: "GDS_OFFER_MOCK_1",
    price: { currency: "USD", total: "450.50" },
  };

  const mockTravelers = [{ id: "1", name: { firstName: "Test", lastName: "User" } }];

  const initializeCheckout = useCallback(async (offerToProcess: any) => {
    setStatus('validating');
    setError(null);

    try {
        // 1. Validate Price
        const validationRes = await fetch("/api/booking/validate-price", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ flightOffer: offerToProcess }),
        });

        if (!validationRes.ok) {
            const data = await validationRes.json();
            if (validationRes.status === 409 && data.status === 'PRICE_CHANGE') {
                // Handle price change: Ask user to confirm
                if (confirm(`Price changed from ${offerToProcess.price.total} to ${data.updatedOffer.price.total}. Continue?`)) {
                    initializeCheckout(data.updatedOffer); // Retry with new offer
                    return;
                } else {
                    throw new Error("Booking cancelled due to price change.");
                }
            }
            throw new Error(data.error || 'Failed to validate price.');
        }

        const validationData = await validationRes.json();
        setValidatedOffer(validationData.updatedOffer);

        // 2. Create Payment Intent
        const intentRes = await fetch("/api/booking/create-intent", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ validatedOffer: validationData.updatedOffer }),
        });

        if (!intentRes.ok) {
            const data = await intentRes.json();
            throw new Error(data.error || 'Failed to initialize payment.');
        }

        const intentData = await intentRes.json();
        setClientSecret(intentData.clientSecret);
        setPaymentIntentId(intentData.paymentIntentId);
        setStatus('ready');

    } catch (err) {
        setError((err as Error).message);
        setStatus('error');
    }
  }, []);

  useEffect(() => {
    if (process.env.NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY) {
        initializeCheckout(mockFlightOfferInput);
    } else {
        setError("Stripe configuration missing (Public Key).");
        setStatus('error');
    }
  }, [initializeCheckout]);

  // Poll for booking status after payment
  const pollBookingStatus = useCallback(async (intentId: string) => {
    let attempts = 0;
    const maxAttempts = 30; // Poll for up to 5 minutes (30 * 10s)

    const pollInterval = setInterval(async () => {
      attempts++;

      try {
        const response = await fetch(`/api/booking/status/${intentId}`);
        const data = await response.json();

        setBookingStatus(data.status);

        // Check if booking is complete or failed
        if (data.status === 'BOOKING_CONFIRMED') {
          clearInterval(pollInterval);
          setBookingResult({
            bookingDetails: { id: data.bookingReference }
          });
          setStatus('success');
        } else if (data.status === 'BOOKING_FAILED' || data.status === 'ERROR') {
          clearInterval(pollInterval);
          setError(data.error || 'Booking failed. A refund will be processed automatically.');
          setStatus('error');
        } else if (data.status === 'REFUND_COMPLETED') {
          clearInterval(pollInterval);
          setError('Booking could not be completed. Your payment has been refunded.');
          setStatus('error');
        }

        // Stop polling after max attempts
        if (attempts >= maxAttempts) {
          clearInterval(pollInterval);
          setError('Booking is taking longer than expected. Please check your email for updates.');
          setStatus('error');
        }
      } catch (err) {
        console.error('Failed to poll booking status:', err);
      }
    }, 10000); // Poll every 10 seconds

    return () => clearInterval(pollInterval);
  }, []);

  const handleSuccess = async (result: any) => {
    setStatus('processing');
    setBookingStatus('PAYMENT_SUCCEEDED');

    // Start polling for booking status
    if (paymentIntentId) {
      pollBookingStatus(paymentIntentId);
    }
  };

  const options = { clientSecret, appearance: { theme: 'stripe' as const } };

  return (
    <div className="container mx-auto p-8 max-w-lg">
      <h1 className="text-3xl font-bold mb-6">Secure Checkout</h1>

      {status === 'loading' && <p>Loading...</p>}
      {status === 'validating' && <p>Validating price and availability...</p>}

      {status === 'processing' && (
        <div className="text-blue-700 p-4 border border-blue-400 bg-blue-100 rounded">
          <h2 className="font-bold text-xl mb-2">Processing Your Booking...</h2>
          <p>Payment successful! Creating your flight reservation...</p>
          <p className="text-sm mt-2">Status: {bookingStatus}</p>
          <div className="mt-4">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-700"></div>
          </div>
        </div>
      )}

      {status === 'error' && (
        <div className="text-red-500 p-4 border border-red-400 bg-red-100 rounded">{error}</div>
      )}

      {status === 'success' && bookingResult && (
        <div className="text-green-700 p-4 border border-green-400 bg-green-100 rounded">
            <h2 className="font-bold text-xl mb-2">✈️ Booking Confirmed!</h2>
            <p>Your flight from {origin || 'SGN'} to {destination || 'PDX'} has been successfully booked.</p>
            <p className="mt-2 font-semibold">Booking Reference: {bookingResult.bookingDetails?.id || 'N/A'}</p>
            <p className="mt-2">Flight: {airline || 'Airline'} {flightId || ''}</p>
            <p>Departure: {date || 'TBD'}</p>
            <p className="text-sm mt-4">You will receive a confirmation email shortly.</p>
        </div>
      )}

      {status === 'ready' && clientSecret && validatedOffer && (
        <>
            <div className="mb-4 p-4 bg-gray-100 rounded">
                <p className="font-bold">Total Price: ${validatedOffer.price.total} {validatedOffer.price.currency}</p>
            </div>
            <Elements options={options} stripe={stripePromise}>
              <CheckoutForm
                paymentIntentId={paymentIntentId}
                validatedOffer={validatedOffer}
                travelers={mockTravelers} // Use actual traveler data
                onSuccess={handleSuccess}
              />
            </Elements>
        </>
      )}
    </div>
  );
}