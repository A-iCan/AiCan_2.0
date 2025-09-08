import React, { useState } from 'react';
import { Flight } from '../types';

interface PriceAlertModalProps {
  flight: Flight;
  onClose: () => void;
  onSetAlert: (details: { email: string; price: number }) => void;
}

const PriceAlertModal: React.FC<PriceAlertModalProps> = ({ flight, onClose, onSetAlert }) => {
  const [email, setEmail] = useState('');
  const [price, setPrice] = useState(Math.floor(flight.price * 0.9)); // Default to 10% lower, rounded down
  const [error, setError] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!email.match(/^[\w-\.]+@([\w-]+\.)+[\w-]{2,4}$/)) {
      setError('Please enter a valid email address.');
      return;
    }
    if (price <= 0) {
      setError('Please enter a valid price.');
      return;
    }
    setError('');
    onSetAlert({ email, price });
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-40 z-50 flex justify-center items-center p-4 backdrop-blur-sm" onClick={onClose} role="dialog" aria-modal="true" aria-labelledby="modal-title">
      <div className="bg-white/80 backdrop-blur-2xl rounded-2xl shadow-xl w-full max-w-sm" onClick={e => e.stopPropagation()}>
        <div className="p-5 text-center">
            <h2 id="modal-title" className="text-lg font-bold text-slate-900">Price Alert</h2>
            <p className="mt-1 text-sm text-slate-600">
                Notify me when the {flight.airline} flight to {flight.to.code} is less than your desired price.
            </p>
        </div>

        <form onSubmit={handleSubmit} className="px-4 pb-4 space-y-2">
            <input
              id="price"
              type="number"
              value={price}
              onChange={(e) => setPrice(Number(e.target.value))}
              className="w-full p-2 border border-gray-300/80 rounded-lg focus:ring-2 focus:ring-blue-500 focus:outline-none bg-white/50 text-center"
              placeholder="Desired Price ($)"
              required
              aria-required="true"
            />
            <input
              id="email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full p-2 border border-gray-300/80 rounded-lg focus:ring-2 focus:ring-blue-500 focus:outline-none bg-white/50 text-center"
              placeholder="you@example.com"
              required
              aria-required="true"
            />
          {error && <p className="text-xs text-red-500 text-center pt-1" role="alert">{error}</p>}

          <div className="border-t border-gray-300/70 mt-4 !-mx-4"></div>

          <div className="flex items-center pt-0.5">
            <button
              type="button"
              onClick={onClose}
              className="w-1/2 text-center py-3 text-blue-600 hover:bg-gray-400/20 rounded-bl-2xl transition-colors text-base"
            >
              Cancel
            </button>
            <div className="w-px h-6 bg-gray-300/70"></div>
            <button
              type="submit"
              className="w-1/2 text-center py-3 text-blue-600 font-semibold hover:bg-gray-400/20 rounded-br-2xl transition-colors text-base"
            >
              Set Alert
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default PriceAlertModal;
