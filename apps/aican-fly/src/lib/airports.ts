export interface Airport {
  code: string
  name: string
  city: string
  country: string
  lat: number
  lng: number
}

const airports: Record<string, Airport> = {
  SGN: {
    code: 'SGN',
    name: 'Tan Son Nhat International Airport',
    city: 'Ho Chi Minh City',
    country: 'Vietnam',
    lat: 10.8188,
    lng: 106.6519
  },
  PDX: {
    code: 'PDX',
    name: 'Portland International Airport',
    city: 'Portland',
    country: 'United States',
    lat: 45.5898,
    lng: -122.5951
  },
  LAX: {
    code: 'LAX',
    name: 'Los Angeles International Airport',
    city: 'Los Angeles',
    country: 'United States',
    lat: 33.9425,
    lng: -118.4081
  },
  JFK: {
    code: 'JFK',
    name: 'John F. Kennedy International Airport',
    city: 'New York',
    country: 'United States',
    lat: 40.6413,
    lng: -73.7781
  }
}

export function locate(code: string): Airport | undefined {
  return airports[code.toUpperCase()]
}

export function search(query: string): Airport[] {
  const q = query.toLowerCase()
  return Object.values(airports).filter(
    airport => 
      airport.code.toLowerCase().includes(q) ||
      airport.name.toLowerCase().includes(q) ||
      airport.city.toLowerCase().includes(q)
  )
}

export default airports
