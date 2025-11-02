/**
 * Flight Results Component
 * Following AWS Well-Architected performance & Google Material Design
 */

'use client'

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

interface FlightResultsProps {
  offers: FlightOffer[]
  searchParams: any
}

export function FlightResults({ offers, searchParams }: FlightResultsProps) {
  // Enterprise utility functions
  const formatPrice = (amount: string, currency: string) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: currency || 'USD'
    }).format(parseFloat(amount))
  }

  const formatTime = (isoString: string) => {
    return new Date(isoString).toLocaleTimeString('en-US', {
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  const formatDuration = (duration: string) => {
    // Convert ISO 8601 duration to readable format
    const match = duration.match(/PT(\d+H)?(\d+M)?/)
    if (!match) return duration
    
    const hours = match[1] ? match[1].replace('H', 'h ') : ''
    const minutes = match[2] ? match[2].replace('M', 'm') : ''
    return `${hours}${minutes}`.trim()
  }

  return (
    <div className="space-y-4">
      {offers.map((offer) => (
        <div key={offer.id} className="elevation-1 bg-white rounded-lg p-6 hover:elevation-2 transition-shadow">
          <div className="flex justify-between items-start mb-4">
            <div className="flex-1">
              <div className="flex items-center space-x-4 mb-2">
                <span className="heading-3 text-blue-600">
                  {formatPrice(offer.price.amount, offer.price.currency)}
                </span>
                <span className="body-small text-gray-500">per person</span>
              </div>
              
              {offer.segments.map((segment, index) => (
                <div key={index} className={`${index > 0 ? 'mt-4 pt-4 border-t border-gray-200' : ''}`}>
                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center space-x-4">
                      <span className="body-base font-medium">
                        {segment.origin.iata_code}
                      </span>
                      <span className="text-gray-400">→</span>
                      <span className="body-base font-medium">
                        {segment.destination.iata_code}
                      </span>
                    </div>
                    <span className="body-small text-gray-600">
                      {segment.airline.name} ({segment.airline.iata_code})
                    </span>
                  </div>
                  
                  <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-4">
                      <span className="body-base">
                        {formatTime(segment.departure_time)}
                      </span>
                      <span className="body-small text-gray-500">
                        {formatDuration(segment.duration)}
                      </span>
                      <span className="body-base">
                        {formatTime(segment.arrival_time)}
                      </span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
            
            <div className="ml-6">
              <button className="btn-primary">
                Select Flight
              </button>
            </div>
          </div>
        </div>
      ))}
    </div>
  )
}