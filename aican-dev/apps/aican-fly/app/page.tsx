/**
 * AiCan Fly - Enterprise Flight Search Home Page
 * Following Google Material Design & AWS Lambda serverless patterns
 */

'use client'

import { useState, useEffect } from 'react'
import { FlightSearchForm } from '@/components/FlightSearchForm'
import { FlightResults } from '@/components/FlightResults'
import { EnterpriseHeader } from '@/components/EnterpriseHeader'
import { EnterpriseFooter } from '@/components/EnterpriseFooter'
import { LoadingSpinner } from '@/components/LoadingSpinner'
import { ErrorBoundary } from '@/components/ErrorBoundary'

// Enterprise types following Microsoft TypeScript patterns
interface FlightSearchParams {
  origin: string
  destination: string  
  departureDate: string
  returnDate?: string
  passengers: number
  cabinClass: 'economy' | 'premium_economy' | 'business' | 'first'
}

interface FlightOffer {
  id: string
  price: {
    amount: string
    currency: string
  }
  segments: Array<{
    origin: { iata_code: string; name: string }
    destination: { iata_code: string; name: string }
    departure_time: string
    arrival_time: string
    airline: { name: string; iata_code: string }
    duration: string
  }>
}

// Salesforce-style enterprise state management
export default function HomePage() {
  const [searchParams, setSearchParams] = useState<FlightSearchParams | null>(null)
  const [flightOffers, setFlightOffers] = useState<FlightOffer[]>([])
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [searchHistory, setSearchHistory] = useState<FlightSearchParams[]>([])

  // Google Analytics & enterprise monitoring
  useEffect(() => {
    // Enterprise page view tracking
    if (typeof window !== 'undefined') {
      console.log('[AiCan Fly] Page loaded:', {
        timestamp: new Date().toISOString(),
        userAgent: navigator.userAgent,
        env: process.env.NEXT_PUBLIC_ENV || 'development'
      })
    }
  }, [])

  // AWS Lambda-style async flight search
  const handleFlightSearch = async (params: FlightSearchParams) => {
    setIsLoading(true)
    setError(null)
    setSearchParams(params)

    try {
      // Enterprise logging (Salesforce-style structured logging)
      console.log('[Flight Search] Initiating search:', {
        searchId: generateSearchId(),
        params,
        timestamp: new Date().toISOString(),
        s2Project: process.env.NEXT_PUBLIC_S2_PROJECT || 'aican'
      })

      // Microsoft-style API call with proper error handling
      const response = await fetch('/api/flight-search', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Search-ID': generateSearchId(),
          'X-Client-Version': '1.0.0',
        },
        body: JSON.stringify(params),
      })

      if (!response.ok) {
        throw new Error(`Flight search failed: ${response.status} ${response.statusText}`)
      }

      const data = await response.json()
      
      // AWS Well-Architected Framework - Performance validation
      if (!data.offers || !Array.isArray(data.offers)) {
        throw new Error('Invalid flight search response format')
      }

      setFlightOffers(data.offers)
      
      // Enterprise search history (Google-style user experience)
      setSearchHistory(prev => [params, ...prev.slice(0, 4)]) // Keep last 5 searches

      // Salesforce-style success tracking
      console.log('[Flight Search] Search completed successfully:', {
        resultCount: data.offers.length,
        searchTime: data.searchTime || 'unknown',
        timestamp: new Date().toISOString()
      })

    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Unknown flight search error'
      setError(errorMessage)
      
      // Enterprise error tracking (Microsoft Application Insights style)
      console.error('[Flight Search] Search failed:', {
        error: errorMessage,
        params,
        timestamp: new Date().toISOString(),
        userAgent: typeof window !== 'undefined' ? navigator.userAgent : 'server'
      })
    } finally {
      setIsLoading(false)
    }
  }

  // Enterprise utility functions
  const generateSearchId = () => {
    return `search_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`
  }

  const clearResults = () => {
    setFlightOffers([])
    setSearchParams(null)
    setError(null)
  }

  return (
    <ErrorBoundary>
      <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
        {/* Enterprise Header */}
        <EnterpriseHeader />

        <main className="container mx-auto px-4 py-8">
          {/* Hero Section - Google Material Design inspired */}
          <div className="text-center mb-12">
            <h1 className="heading-1 text-gray-900 mb-4">
              AI-Powered Flight Search
            </h1>
            <p className="body-large max-w-2xl mx-auto">
              Find the best flights with our enterprise-grade AI search engine. 
              Powered by Duffel API and built following Google, AWS, and Microsoft best practices.
            </p>
            
            {/* Enterprise status indicators */}
            <div className="flex justify-center space-x-4 mt-6">
              <div className="status-success px-3 py-1 rounded-full text-sm">
                ✅ Enterprise Grade
              </div>
              <div className="status-info px-3 py-1 rounded-full text-sm">
                🔒 S² Secure
              </div>
              <div className="status-success px-3 py-1 rounded-full text-sm">
                ⚡ AI-Powered
              </div>
            </div>
          </div>

          {/* Flight Search Form */}
          <div className="max-w-4xl mx-auto mb-8">
            <FlightSearchForm 
              onSearch={handleFlightSearch}
              isLoading={isLoading}
              searchHistory={searchHistory}
            />
          </div>

          {/* Loading State - Microsoft Fluent Design */}
          {isLoading && (
            <div className="flex justify-center py-12">
              <LoadingSpinner size="large" />
              <div className="ml-4">
                <p className="body-base font-medium">Searching flights...</p>
                <p className="body-small">Using AI to find the best options</p>
              </div>
            </div>
          )}

          {/* Error State - Enterprise error handling */}
          {error && (
            <div className="max-w-4xl mx-auto mb-8">
              <div className="status-error p-4 rounded-lg">
                <h3 className="font-medium mb-2">Flight Search Error</h3>
                <p className="body-small">{error}</p>
                <button 
                  onClick={clearResults}
                  className="btn-secondary mt-3"
                >
                  Try Again
                </button>
              </div>
            </div>
          )}

          {/* Flight Results - AWS Well-Architected performance */}
          {flightOffers.length > 0 && !isLoading && (
            <div className="max-w-6xl mx-auto">
              <div className="flex justify-between items-center mb-6">
                <h2 className="heading-2">
                  Flight Results ({flightOffers.length} found)
                </h2>
                <button 
                  onClick={clearResults}
                  className="btn-secondary"
                >
                  New Search
                </button>
              </div>
              
              <FlightResults 
                offers={flightOffers}
                searchParams={searchParams}
              />
            </div>
          )}

          {/* Enterprise Features Section */}
          {!isLoading && flightOffers.length === 0 && !error && (
            <div className="max-w-4xl mx-auto mt-16">
              <h2 className="heading-2 text-center mb-8">Enterprise Features</h2>
              <div className="grid-row">
                <div className="elevation-1 p-6 rounded-lg bg-white">
                  <h3 className="heading-3 mb-3">🚀 Google-Speed Search</h3>
                  <p className="body-base">Lightning-fast flight search powered by Google Cloud infrastructure</p>
                </div>
                <div className="elevation-1 p-6 rounded-lg bg-white">
                  <h3 className="heading-3 mb-3">🔒 AWS Security</h3>
                  <p className="body-base">Enterprise-grade security following AWS Well-Architected Framework</p>
                </div>
                <div className="elevation-1 p-6 rounded-lg bg-white">
                  <h3 className="heading-3 mb-3">🤖 AI-Optimized</h3>
                  <p className="body-base">Microsoft AI-powered route optimization and price predictions</p>
                </div>
              </div>
            </div>
          )}
        </main>

        {/* Enterprise Footer */}
        <EnterpriseFooter />
      </div>
    </ErrorBoundary>
  )
}