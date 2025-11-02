'use client'

import React from 'react'
import { PlaneIcon, ClockIcon, MapPinIcon } from '@heroicons/react/24/outline'
import AffiliateTracker, { generateAffiliateUrl } from './AffiliateTracker'

interface SearchResultCardProps {
  flight: {
    id: string
    airline: string
    flightNumber: string
    departure: string
    arrival: string
    price: number
    departureTime: string
    arrivalTime: string
    duration?: string
    confidence?: number
    layovers?: Array<{
      airport: string
      duration: string
    }>
  }
  onClick?: () => void
  onSelect?: (flight: any) => void
  isSelected?: boolean
  variant?: 'default' | 'premium' | 'compact'
}

export default function SearchResultCard({ 
  flight, 
  onClick, 
  onSelect, 
  isSelected, 
  variant = 'default' 
}: SearchResultCardProps) {
  const handleClick = () => {
    onClick?.()
    onSelect?.(flight)
  }

  // V0 Optimized: Extract time formatting for better visual editing
  const formatTime = (timeString: string) => {
    try {
      return new Date(timeString).toLocaleTimeString('en-US', {
        hour: '2-digit',
        minute: '2-digit',
        hour12: false
      })
    } catch {
      return timeString
    }
  }

  // V0 Optimized: Confidence indicator for better visual feedback
  const getConfidenceColor = (confidence?: number) => {
    if (!confidence) return 'bg-gray-400'
    if (confidence > 0.8) return 'bg-green-500'
    if (confidence > 0.6) return 'bg-yellow-500'
    return 'bg-red-500'
  }

  // V0 Optimized: Dynamic card styling based on selection and variant
  const getCardClasses = () => {
    const baseClasses = "bg-white rounded-xl shadow-lg hover:shadow-xl transition-all duration-300 cursor-pointer border-2 transform hover:scale-[1.02]"
    const variantClasses = {
      default: "p-6",
      premium: "p-8 bg-gradient-to-br from-white to-blue-50",
      compact: "p-4"
    }
    const selectionClasses = isSelected 
      ? 'border-blue-500 bg-blue-50 shadow-blue-200/50' 
      : 'border-gray-200 hover:border-blue-300'
    
    return `${baseClasses} ${variantClasses[variant]} ${selectionClasses}`
  }

  return (
    <div className={getCardClasses()} onClick={handleClick}>
      {/* V0 Optimized: Header with airline branding area and price badge */}
      <div className="flex justify-between items-start mb-6">
        <div className="flex items-center space-x-3">
          {/* V0 Optimized: Airline logo placeholder for visual customization */}
          <div className="w-12 h-12 bg-gradient-to-br from-blue-500 to-purple-600 rounded-lg flex items-center justify-center">
            <PlaneIcon className="w-6 h-6 text-white" />
          </div>
          <div>
            <h3 className="text-lg font-bold text-gray-900">{flight.airline}</h3>
            <p className="text-sm text-gray-600 font-medium">Flight {flight.flightNumber}</p>
          </div>
        </div>
        
        {/* V0 Optimized: Enhanced price display with confidence indicator */}
        <div className="text-right">
          <div className="bg-gradient-to-r from-blue-600 to-purple-600 text-white px-4 py-2 rounded-xl shadow-lg">
            <p className="text-2xl font-bold">${flight.price}</p>
            <p className="text-xs opacity-90">per person</p>
          </div>
          {flight.confidence && (
            <div className="flex items-center justify-end mt-2 space-x-1">
              <div className={`w-2 h-2 rounded-full ${getConfidenceColor(flight.confidence)}`} />
              <span className="text-xs text-gray-500">
                {Math.round(flight.confidence * 100)}% match
              </span>
            </div>
          )}
        </div>
      </div>
      
      {/* V0 Optimized: Enhanced flight path visualization */}
      <div className="flex items-center justify-between mb-6">
        {/* Departure */}
        <div className="flex flex-col items-center text-center">
          <div className="flex items-center space-x-2 mb-2">
            <MapPinIcon className="w-4 h-4 text-blue-500" />
            <p className="text-lg font-bold text-gray-900">{flight.departure}</p>
          </div>
          <p className="text-sm font-semibold text-gray-800">{formatTime(flight.departureTime)}</p>
          <p className="text-xs text-gray-500">Departure</p>
        </div>
        
        {/* V0 Optimized: Enhanced flight path with visual elements */}
        <div className="flex-1 mx-6 relative">
          <div className="border-t-2 border-dashed border-blue-300 relative">
            <div className="absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2">
              <div className="bg-white border-2 border-blue-500 rounded-full p-2">
                <PlaneIcon className="w-4 h-4 text-blue-500" />
              </div>
            </div>
          </div>
          <div className="text-center mt-3">
            <div className="flex items-center justify-center space-x-1">
              <ClockIcon className="w-4 h-4 text-gray-500" />
              <p className="text-xs font-medium text-gray-600">{flight.duration || 'Direct Flight'}</p>
            </div>
          </div>
        </div>
        
        {/* Arrival */}
        <div className="flex flex-col items-center text-center">
          <div className="flex items-center space-x-2 mb-2">
            <MapPinIcon className="w-4 h-4 text-green-500" />
            <p className="text-lg font-bold text-gray-900">{flight.arrival}</p>
          </div>
          <p className="text-sm font-semibold text-gray-800">{formatTime(flight.arrivalTime)}</p>
          <p className="text-xs text-gray-500">Arrival</p>
        </div>
      </div>
      
      {/* V0 Optimized: Enhanced layover information with better visual hierarchy */}
      {flight.layovers && flight.layovers.length > 0 && (
        <div className="bg-gray-50 rounded-lg p-4 border-l-4 border-yellow-400">
          <div className="flex items-start space-x-2">
            <div className="w-5 h-5 bg-yellow-400 rounded-full flex items-center justify-center mt-0.5">
              <span className="text-xs font-bold text-white">{flight.layovers.length}</span>
            </div>
            <div>
              <p className="text-sm font-semibold text-gray-800 mb-1">
                {flight.layovers.length} Stop{flight.layovers.length > 1 ? 's' : ''}
              </p>
              <div className="space-y-1">
                {flight.layovers.map((layover, index) => (
                  <div key={index} className="flex items-center space-x-2">
                    <span className="text-sm font-medium text-gray-700">{layover.airport}</span>
                    <span className="text-xs text-gray-500">•</span>
                    <span className="text-xs text-gray-600">{layover.duration} layover</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
      
      {/* Price Comparison Section */}
      <div className="mt-6 pt-4 border-t border-gray-100">
        <div className="flex justify-between items-center mb-3">
          <span className="text-sm font-semibold text-gray-800">Compare Prices & Save:</span>
          <span className="text-sm text-green-600 font-bold bg-green-50 px-2 py-1 rounded-full">Save up to 68%</span>
        </div>
        <div className="grid grid-cols-3 gap-2">
          <button
            className="text-xs bg-gradient-to-r from-blue-50 to-blue-100 hover:from-blue-100 hover:to-blue-200 text-blue-700 px-3 py-2 rounded-lg font-medium transition-all duration-200 flex flex-col items-center gap-1 border border-blue-200 hover:border-blue-300"
            onClick={(e) => {
              e.stopPropagation();
              const url = generateAffiliateUrl('kayak', flight.departure, flight.arrival);
              window.open(url, '_blank', 'noopener,noreferrer');
            }}
          >
            <span className="text-lg">🔍</span>
            <span className="font-bold">Kayak</span>
            <span className="text-blue-600">~$515</span>
            <AffiliateTracker platform="kayak" route={`${flight.departure}-${flight.arrival}`} price={515} />
          </button>
          <button
            className="text-xs bg-gradient-to-r from-orange-50 to-orange-100 hover:from-orange-100 hover:to-orange-200 text-orange-700 px-3 py-2 rounded-lg font-medium transition-all duration-200 flex flex-col items-center gap-1 border border-orange-200 hover:border-orange-300"
            onClick={(e) => {
              e.stopPropagation();
              const url = generateAffiliateUrl('expedia', flight.departure, flight.arrival);
              window.open(url, '_blank', 'noopener,noreferrer');
            }}
          >
            <span className="text-lg">✈️</span>
            <span className="font-bold">Expedia</span>
            <span className="text-orange-600">~$369</span>
            <AffiliateTracker platform="expedia" route={`${flight.departure}-${flight.arrival}`} price={369} />
          </button>
          <button
            className="text-xs bg-gradient-to-r from-purple-50 to-purple-100 hover:from-purple-100 hover:to-purple-200 text-purple-700 px-3 py-2 rounded-lg font-medium transition-all duration-200 flex flex-col items-center gap-1 border border-purple-200 hover:border-purple-300"
            onClick={(e) => {
              e.stopPropagation();
              const url = generateAffiliateUrl('skyscanner', flight.departure, flight.arrival);
              window.open(url, '_blank', 'noopener,noreferrer');
            }}
          >
            <span className="text-lg">🌟</span>
            <span className="font-bold">Skyscanner</span>
            <span className="text-purple-600">Best Price</span>
            <AffiliateTracker platform="skyscanner" route={`${flight.departure}-${flight.arrival}`} price={500} />
          </button>
        </div>
        <div className="mt-3 text-xs text-gray-500 bg-gray-50 rounded-lg p-2">
          <span className="font-medium">💡 AiCan Fly Smart Tip:</span> Check multiple platforms for the best deals. We earn a small commission when you book through our partners at no extra cost to you.
        </div>
      </div>

      {/* V0 Optimized: Action area with quick selection indicator */}
      {isSelected && (
        <div className="mt-4 pt-4 border-t border-blue-200">
          <div className="flex items-center justify-center space-x-2 text-blue-600">
            <div className="w-2 h-2 bg-blue-500 rounded-full animate-pulse" />
            <span className="text-sm font-medium">Selected for booking</span>
          </div>
        </div>
      )}
    </div>
  )
}
