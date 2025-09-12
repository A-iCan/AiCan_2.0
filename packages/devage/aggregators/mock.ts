import { FlightSearchProvider, ArrivalWindowQuery, Itin } from './types.js';

export const MockProvider: FlightSearchProvider = { 
  name: 'mock', 
  async searchByArrivalWindow(q) { 
    return [ 
      { 
        id: 'M1', 
        carrier: 'VN', 
        price: 320, 
        slices: [ 
          { 
            origin: q.origin, 
            destination: q.destination, 
            departUtc: new Date(Date.parse(q.windowUtc.earliest) - 3 * 3600e3).toISOString(), 
            arriveUtc: new Date(Date.parse(q.windowUtc.latest) - 1 * 3600e3).toISOString() 
          } 
        ] 
      }, 
      { 
        id: 'M2', 
        carrier: 'JL', 
        price: 410, 
        slices: [ 
          {
            origin: q.origin,
            destination: 'HND',
            departUtc: q.windowUtc.earliest,
            arriveUtc: q.windowUtc.earliest
          }, 
          {
            origin: 'HND',
            destination: q.destination,
            departUtc: q.windowUtc.latest,
            arriveUtc: q.windowUtc.latest
          } 
        ] 
      } 
    ]; 
  } 
};