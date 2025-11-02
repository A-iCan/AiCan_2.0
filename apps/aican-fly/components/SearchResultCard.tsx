import { FlightDisplayProps, PriceComparator } from './interfaces/FlightInterfaces'
import FlightDetailsDisplay from './ui/FlightDetailsDisplay'
import PriceComparisonSection from './ui/PriceComparisonSection'
import { PriceComparisonFactory } from './services/PriceComparisonService'

// SOLID-compliant SearchResultCard using Dependency Injection
interface SearchResultCardProps extends FlightDisplayProps {
  priceComparator?: PriceComparator
}

export default function SearchResultCard({ 
  flight, 
  onSelect, 
  isSelected = false,
  priceComparator = PriceComparisonFactory.createStandardComparison()
}: SearchResultCardProps) {
  return (
    <div>
      {/* Single Responsibility: Display flight details */}
      <FlightDetailsDisplay 
        flight={flight}
        onSelect={onSelect}
        isSelected={isSelected}
      />
      
      {/* Single Responsibility: Handle price comparison */}
      <PriceComparisonSection 
        flight={flight}
        priceComparator={priceComparator}
      />
    </div>
  )
}