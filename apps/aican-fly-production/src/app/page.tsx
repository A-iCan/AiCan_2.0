'use client';

import React, { useState, useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { PaperAirplaneIcon, ChatBubbleLeftRightIcon } from '@heroicons/react/24/outline';
import FlightChat from '@/components/FlightChat';
import FlightResults from '@/components/FlightResults';
import BookingFlow from '@/components/BookingFlow';
import { useFlightBooking } from '@/hooks/useFlightBooking';

export default function AiCanFlyHomePage() {
  const [currentStep, setCurrentStep] = useState<'chat' | 'results' | 'booking'>('chat');
  const [sessionId, setSessionId] = useState<string | null>(null);
  const {
    searchResults,
    selectedFlight,
    bookingData,
    isLoading,
    error,
    searchFlights,
    selectFlight,
    createBooking
  } = useFlightBooking();

  useEffect(() => {
    // Initialize conversation session
    initializeSession();
  }, []);

  const initializeSession = async () => {
    try {
      const response = await fetch('/api/ai/session', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
      });
      const data = await response.json();
      setSessionId(data.sessionId);
    } catch (error) {
      console.error('Failed to initialize session:', error);
    }
  };

  const handleFlightSearch = (criteria: any) => {
    searchFlights(criteria);
    setCurrentStep('results');
  };

  const handleFlightSelection = (flight: any) => {
    selectFlight(flight);
    setCurrentStep('booking');
  };

  const handleBookingComplete = (booking: any) => {
    // Handle successful booking
    console.log('Booking completed:', booking);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-indigo-50">
      {/* Header */}
      <header className="bg-white/80 backdrop-blur-sm border-b border-gray-200 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-4">
            <div className="flex items-center space-x-3">
              <div className="bg-gradient-to-r from-blue-600 to-indigo-600 p-2 rounded-xl">
                <PaperAirplaneIcon className="h-8 w-8 text-white" />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-gray-900">AiCan Fly</h1>
                <p className="text-sm text-gray-500">AI-Powered Flight Booking</p>
              </div>
            </div>
            
            {/* Status Indicators */}
            <div className="flex items-center space-x-4">
              <div className="flex items-center space-x-2 text-sm">
                <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
                <span className="text-gray-600">S² Lanes Active</span>
              </div>
              <div className="flex items-center space-x-2 text-sm">
                <div className="w-2 h-2 bg-blue-500 rounded-full animate-pulse"></div>
                <span className="text-gray-600">AI Assistant Ready</span>
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <AnimatePresence mode="wait">
          {currentStep === 'chat' && (
            <motion.div
              key="chat"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              transition={{ duration: 0.3 }}
            >
              <div className="max-w-4xl mx-auto">
                {/* Welcome Section */}
                <div className="text-center mb-8">
                  <motion.div
                    initial={{ scale: 0.8, opacity: 0 }}
                    animate={{ scale: 1, opacity: 1 }}
                    transition={{ delay: 0.2, duration: 0.5 }}
                    className="inline-flex items-center justify-center p-6 bg-gradient-to-r from-blue-600 to-indigo-600 rounded-2xl mb-6"
                  >
                    <ChatBubbleLeftRightIcon className="h-16 w-16 text-white" />
                  </motion.div>
                  
                  <motion.h2
                    initial={{ y: 20, opacity: 0 }}
                    animate={{ y: 0, opacity: 1 }}
                    transition={{ delay: 0.4, duration: 0.5 }}
                    className="text-4xl font-bold text-gray-900 mb-4"
                  >
                    Find Your Perfect Flight
                  </motion.h2>
                  
                  <motion.p
                    initial={{ y: 20, opacity: 0 }}
                    animate={{ y: 0, opacity: 1 }}
                    transition={{ delay: 0.6, duration: 0.5 }}
                    className="text-xl text-gray-600 mb-8"
                  >
                    Chat with our AI assistant to search, compare, and book flights with real-time pricing
                  </motion.p>
                </div>

                {/* Flight Chat Component */}
                <FlightChat
                  sessionId={sessionId}
                  onFlightSearch={handleFlightSearch}
                  onStepChange={setCurrentStep}
                />
              </div>
            </motion.div>
          )}

          {currentStep === 'results' && (
            <motion.div
              key="results"
              initial={{ opacity: 0, x: 100 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -100 }}
              transition={{ duration: 0.4 }}
            >
              <FlightResults
                results={searchResults}
                onFlightSelect={handleFlightSelection}
                onBackToSearch={() => setCurrentStep('chat')}
                isLoading={isLoading}
                error={error}
              />
            </motion.div>
          )}

          {currentStep === 'booking' && selectedFlight && (
            <motion.div
              key="booking"
              initial={{ opacity: 0, x: 100 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -100 }}
              transition={{ duration: 0.4 }}
            >
              <BookingFlow
                selectedFlight={selectedFlight}
                onBookingComplete={handleBookingComplete}
                onBackToResults={() => setCurrentStep('results')}
              />
            </motion.div>
          )}
        </AnimatePresence>
      </main>

      {/* Footer */}
      <footer className="bg-white border-t border-gray-200 mt-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="text-center">
            <p className="text-gray-500 text-sm">
              Powered by AiCan S² Architecture | Secure booking with Stripe | Real-time flights via Amadeus
            </p>
            <div className="mt-4 flex justify-center space-x-6 text-xs text-gray-400">
              <span>✅ PCI Compliant</span>
              <span>🔒 256-bit SSL</span>
              <span>🛡️ GDPR Compliant</span>
              <span>⚡ 24/7 Support</span>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}