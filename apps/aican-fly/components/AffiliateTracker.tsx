import { useEffect } from 'react'

interface AffiliateTrackerProps {
  platform: 'kayak' | 'expedia' | 'skyscanner'
  route: string
  price?: number
  userId?: string
}

export default function AffiliateTracker({ platform, route, price, userId }: AffiliateTrackerProps) {
  useEffect(() => {
    // Track affiliate link clicks
    const trackClick = async () => {
      try {
        await fetch('/api/affiliate/track-click', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            platform,
            route,
            price,
            userId,
            timestamp: new Date().toISOString(),
            referrer: window.location.href,
          }),
        })
      } catch (error) {
        console.log('Affiliate tracking failed:', error)
      }
    }

    trackClick()
  }, [platform, route, price, userId])

  return null // This is a tracking component, no UI
}

// Utility function to generate affiliate URLs with tracking
export function generateAffiliateUrl(platform: string, departure: string, arrival: string): string {
  const baseUrls = {
    kayak: `https://www.kayak.com/flights/${departure}-${arrival}?sort=price_a&aid=aican-fly`,
    expedia: `https://www.expedia.com/lp/flights/${departure.toLowerCase()}/${arrival.toLowerCase()}?referrer=aican-fly`,
    skyscanner: `https://www.skyscanner.com/transport/flights/${departure}/${arrival}/?associateid=AIC_US_AF_CPA_CL`,
  }

  const trackingParams = '&utm_source=aican-fly&utm_medium=affiliate&utm_campaign=flight-search'
  
  return (baseUrls[platform as keyof typeof baseUrls] || '#') + trackingParams
}

// Revenue calculation utilities
export const affiliateCommissionRates = {
  kayak: 0.20,     // 20% commission
  expedia: 0.25,   // 25% commission  
  skyscanner: 0.15, // 15% commission
}

export function calculatePotentialRevenue(bookingPrice: number, platform: string): number {
  const rate = affiliateCommissionRates[platform as keyof typeof affiliateCommissionRates] || 0.20
  return bookingPrice * rate
}