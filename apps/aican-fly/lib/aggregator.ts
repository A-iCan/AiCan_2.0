import { computeDepartureWindow } from './arrivals'
import { CircuitBreaker } from './circuit'
import { withRetry } from './retry'
import type { Provider, SearchQuery, Itinerary } from './providers/types'
import { scoreItinerary } from './score'

export type PlanByArrivalInput = {
  origin: string; destination: string;
  arriveByLocal: string; destinationTz: string;
  minDurationMins: number; maxDurationMins: number; bufferMins?: number;
  pax?: { adults:number, children?:number, infants?:number };
  prefs?: { minLayoverMins?:number; maxStops?:number; }
}

export class AggregatorAgent {
  private breaker = new CircuitBreaker();
  constructor(private providers: Provider[]){}

  async planByArrival(input: PlanByArrivalInput){
    const win = computeDepartureWindow({
      arriveByLocal: input.arriveByLocal,
      destinationTz: input.destinationTz,
      minDurationMins: input.minDurationMins,
      maxDurationMins: input.maxDurationMins,
      bufferMins: input.bufferMins ?? 45
    });

    const q: SearchQuery = {
      origin: input.origin,
      destination: input.destination,
      departEarliestUTC: win.departWindowUTC.earliest!,
      departLatestUTC:  win.departWindowUTC.latest!,
      pax: input.pax,
      prefs: input.prefs
    };

    const results: Itinerary[][] = await Promise.all(
      this.providers.map(p => withRetry(
        () => this.breaker.exec(() => p.search(q)).catch(e=>{
          // tag provider failure without failing whole search
          return [] as Itinerary[]
        }),
        { retries: 2, baseMs: 300 }
      ))
    );

    const merged = results.flat();
    // Score + sort
    for (const it of merged) it.score = scoreItinerary(it, q.prefs);
    merged.sort((a,b)=>(b.score??0)-(a.score??0));

    return {
      ok: true,
      query: q,
      window: win,
      count: merged.length,
      itineraries: merged.slice(0, 20)
    }
  }
}