export type SearchQuery = {
  origin: string; destination: string;
  departEarliestUTC: string; departLatestUTC: string;
  arriveByUTC?: string;
  minDurationMins?: number;
  maxDurationMins?: number;
  pax?: { adults:number, children?:number, infants?:number };
  prefs?: { minLayoverMins?: number; maxStops?: number; };
};

export type Leg = {
  origin: string; destination: string;
  departUTC: string; arriveUTC: string; carrier: string; flightNo: string;
  layoverMins?: number;
};

export type Itinerary = {
  provider: string; priceUSD?: number; score?: number;
  legs: Leg[]; totalDurationMins: number; arrivesByUTC: string;
};

export interface Provider {
  name: string;
  search(q: SearchQuery): Promise<Itinerary[]>;
}