'use client';

import React, { useState } from 'react';
import { PaymentElement, useStripe, useElements } from '@stripe/react-stripe-js';

interface CheckoutFormProps {
    paymentIntentId: string;
    validatedOffer: any;
    travelers: any[];
    onSuccess: (result: any) => void;
}

export const CheckoutForm: React.FC<CheckoutFormProps> = ({ paymentIntentId, validatedOffer, travelers, onSuccess }) => {
  const stripe = useStripe();
  const elements = useElements();
  const [message, setMessage] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();

    if (!stripe || !elements) return;

    setIsLoading(true);
    setMessage(null);

    // 1. Confirm Payment with Stripe (Client-side)
    const { error, paymentIntent } = await stripe.confirmPayment({
      elements,
      redirect: 'if_required', // Handle confirmation client-side
    });

    if (error) {
      setMessage(error.message || "An unexpected payment error occurred.");
      setIsLoading(false);
      return;
    }

    if (paymentIntent && paymentIntent.status === 'succeeded') {
        // 2. Payment Succeeded, finalize the order with the backend
        setMessage("Payment successful. Finalizing booking with airline...");

        try {
            const response = await fetch('/api/booking/create-order', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ validatedOffer, travelers, paymentIntentId }),
            });

            if (!response.ok) {
                const errorData = await response.json();
                // Display error from backend (e.g., "Booking failed. Refund initiated.")
                throw new Error(errorData.error || 'Failed to finalize booking.');
            }

            const bookingResult = await response.json();
            onSuccess(bookingResult);

        } catch (err) {
            setMessage((err as Error).message);
        }
    } else {
        setMessage(`Payment status: ${paymentIntent?.status}`);
    }

    setIsLoading(false);
  };

  return (
    <form id="payment-form" onSubmit={handleSubmit} className="space-y-6">
      <PaymentElement id="payment-element" options={{ layout: 'tabs' }} />
      <button
        disabled={isLoading || !stripe || !elements}
        className="w-full bg-blue-600 text-white py-2 px-4 rounded-md hover:bg-blue-700 disabled:opacity-50 transition"
      >
        {isLoading ? 'Processing...' : 'Confirm Payment and Book'}
      </button>
      {message && <div className="text-sm mt-2 p-3 bg-gray-100 rounded">{message}</div>}
    </form>
  );
};