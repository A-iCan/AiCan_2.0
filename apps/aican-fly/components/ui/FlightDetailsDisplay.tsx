import { Flight } from '../interfaces/FlightInterfaces'
import PriceBadge from '../PriceBadge'

// Single Responsibility: Display flight information only
interface FlightDetailsDisplayProps {
  flight: Flight
  isSelected?: boolean
  onSelect?: (flight: Flight) => void
}

export default function FlightDetailsDisplay({ 
  flight, 
  isSelected = false, 
  onSelect 
}: FlightDetailsDisplayProps) {
  return (
    <div 
      className={`border rounded-lg p-4 cursor-pointer transition-all hover:shadow-md ${
        isSelected ? 'border-blue-500 bg-blue-50' : 'border-gray-200 hover:border-gray-300'
      }`}
      onClick={() => onSelect?.(flight)}
    >
      <div className="flex justify-between items-start mb-3">
        <div className="flex-1">
          <div className="font-semibold text-gray-900">
            {flight.airline} {flight.flightNumber}
          </div>
          <div className="text-sm text-gray-600">
            {flight.departure} → {flight.arrival}
          </div>
        </div>
        <PriceBadge price={flight.price} conf={flight.confidence} />
      </div>

      <div className="flex justify-between items-center text-sm text-gray-600 mb-2">
        <span>{flight.departureTime}</span>
        <span className="px-2 py-1 bg-gray-100 rounded text-xs">
          {flight.duration || 'Duration N/A'}
        </span>
        <span>{flight.arrivalTime}</span>
      </div>

      {flight.layovers && flight.layovers.length > 0 && (
        <div className="mt-2 pt-2 border-t border-gray-100">
          <div className="text-xs text-gray-500 mb-1">Layovers:</div>
          <div className="flex flex-wrap gap-1">
            {flight.layovers.map((layover, idx) => (
              <span key={idx} className="text-xs bg-gray-100 px-2 py-1 rounded">
                {layover.airport} ({layover.duration})
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}