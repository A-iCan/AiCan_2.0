import { PriceComparator, PriceComparisonData, Flight } from '../interfaces/FlightInterfaces'
import AffiliateTracker from '../AffiliateTracker'

// Single Responsibility: Display price comparison UI only
interface PriceComparisonSectionProps {
  flight: Flight
  priceComparator: PriceComparator
}

interface PlatformButtonProps {
  comparison: PriceComparisonData
  route: string
}

function PlatformButton({ comparison, route }: PlatformButtonProps) {
  const colorClasses = {
    blue: 'bg-blue-50 hover:bg-blue-100 text-blue-700',
    orange: 'bg-orange-50 hover:bg-orange-100 text-orange-700',
    purple: 'bg-purple-50 hover:bg-purple-100 text-purple-700'
  }

  const platformIcons = {
    kayak: '🔍',
    expedia: '✈️',
    skyscanner: '🌟'
  }

  return (
    <button
      className={`text-xs ${colorClasses[comparison.color as keyof typeof colorClasses]} px-3 py-1.5 rounded-md font-medium transition-colors flex items-center gap-1`}
      onClick={(e) => {
        e.stopPropagation();
        window.open(comparison.url, '_blank', 'noopener,noreferrer');
      }}
    >
      {platformIcons[comparison.platform as keyof typeof platformIcons]} {comparison.platform} ~${comparison.price}
      <AffiliateTracker 
        platform={comparison.platform} 
        route={route} 
        price={comparison.price} 
      />
    </button>
  )
}

export default function PriceComparisonSection({ 
  flight, 
  priceComparator 
}: PriceComparisonSectionProps) {
  const comparisons = priceComparator.getComparisons(flight)
  const route = `${flight.departure}-${flight.arrival}`

  return (
    <div className="mt-3 pt-3 border-t border-gray-100">
      <div className="flex justify-between items-center mb-2">
        <span className="text-xs font-medium text-gray-700">Compare Prices & Save:</span>
        <span className="text-xs text-green-600 font-medium">Save up to 68%</span>
      </div>
      <div className="flex gap-2 flex-wrap">
        {comparisons.map((comparison) => (
          <PlatformButton 
            key={comparison.platform}
            comparison={comparison}
            route={route}
          />
        ))}
      </div>
      <div className="mt-2 text-xs text-gray-500">
        💡 <strong>AiCan Fly Smart Tip:</strong> Check multiple platforms for the best deals. 
        We earn a small commission when you book through our partners at no extra cost to you.
      </div>
    </div>
  )
}