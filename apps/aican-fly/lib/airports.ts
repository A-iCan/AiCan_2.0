export const IATA: {[k: string]: {lat: number; lon: number; city: string}} = {
  SGN: {lat: 10.8188, lon: 106.6519, city: 'Ho Chi Minh City'},
  PDX: {lat: 45.5898, lon: -122.5951, city: 'Portland'},
  NRT: {lat: 35.7647, lon: 140.3864, city: 'Tokyo'},
  LAX: {lat: 33.9425, lon: -118.4081, city: 'Los Angeles'},
  LHR: {lat: 51.4700, lon: -0.4543, city: 'London'},
  CDG: {lat: 49.0097, lon: 2.5479, city: 'Paris'}
}

export function locate(iata: string) {
  return IATA[iata.toUpperCase()]
}