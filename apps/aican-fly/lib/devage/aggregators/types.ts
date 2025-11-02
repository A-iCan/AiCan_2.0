export type Slice = { 
  origin: string; 
  destination: string; 
  departUtc: string; 
  arriveUtc: string; 
};

export type Itin = { 
  id: string; 
  slices: Slice[]; 
  price: number; 
  carrier: string; 
  score?: number; 
};

export type ArrivalWindowQuery = { 
  origin: string; 
  destination: string; 
  windowUtc: { earliest: string; latest: string }; 
  pax: { adults: number }; 
  constraints?: { 
    maxStops?: number; 
    minConnectionMin?: number; 
  }; 
};

export interface FlightSearchProvider { 
  name: string; 
  searchByArrivalWindow(q: ArrivalWindowQuery): Promise<Itin[]>; 
}