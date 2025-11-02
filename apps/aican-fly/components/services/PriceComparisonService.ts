import { Flight, PriceComparisonData, PriceComparator } from '../interfaces/FlightInterfaces'
import { generateAffiliateUrl } from '../AffiliateTracker'

// Single Responsibility: Handle price comparison logic only
export class PriceComparisonService implements PriceComparator {
  private platforms = [
    { name: 'kayak', price: 515, color: 'blue' },
    { name: 'expedia', price: 369, color: 'orange' },
    { name: 'skyscanner', price: 500, color: 'purple' }
  ]

  getComparisons(flight: Flight): PriceComparisonData[] {
    return this.platforms.map(platform => ({
      platform: platform.name,
      price: platform.price,
      url: generateAffiliateUrl(platform.name, flight.departure, flight.arrival),
      color: platform.color
    }))
  }

  calculateSavings(originalPrice: number, comparisons: PriceComparisonData[]): number {
    const lowestPrice = Math.min(...comparisons.map(c => c.price))
    return Math.round(((originalPrice - lowestPrice) / originalPrice) * 100)
  }
}

// Factory pattern for creating price comparison services
export class PriceComparisonFactory {
  static createStandardComparison(): PriceComparator {
    return new PriceComparisonService()
  }
  
  static createPremiumComparison(): PriceComparator {
    // Could return enhanced version with more platforms
    return new PriceComparisonService()
  }
}