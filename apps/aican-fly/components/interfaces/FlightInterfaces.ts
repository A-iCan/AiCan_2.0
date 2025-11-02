// Flight domain interfaces following Interface Segregation Principle
export interface Flight {
  id?: string
  airline: string
  flightNumber: string
  departure: string
  arrival: string
  departureTime: string
  arrivalTime: string
  duration?: string
  price: number
  confidence?: number
  layovers?: Layover[]
}

export interface Layover {
  airport: string
  duration: string
}

// Separated interfaces for different concerns
export interface FlightDisplayProps {
  flight: Flight
  onSelect?: (flight: Flight) => void
  isSelected?: boolean
}

export interface PriceComparisonData {
  platform: string
  price: number
  url: string
  color: string
}

export interface FlightRenderer {
  renderFlight(flight: Flight): JSX.Element
}

export interface PriceComparator {
  getComparisons(flight: Flight): PriceComparisonData[]
}

export interface FlightSelector {
  handleSelection(flight: Flight): void
}