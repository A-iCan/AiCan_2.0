import type { Provider, SearchQuery, Itinerary } from './types'

export const SkyscannerStub: Provider = {
  name: 'skyscanner_stub',
  async search(q: SearchQuery): Promise<Itinerary[]> {
    // TODO: replace with real API integration (see APIs.md)
    // For now, emit a couple synthetic itineraries around the window:
    const t0 = new Date(q.departEarliestUTC).getTime();
    const t1 = new Date(q.departLatestUTC).getTime();
    const mid = new Date((t0 + t1)/2).toISOString();
    return [
      { provider: 'skyscanner_stub', priceUSD: 842, totalDurationMins: 720,
        arrivesByUTC: new Date(new Date(mid).getTime() + 720*60000).toISOString(),
        legs: [{ origin: q.origin, destination: q.destination, departUTC: mid,
                 arriveUTC: new Date(new Date(mid).getTime()+720*60000).toISOString(),
                 carrier:'ZZ', flightNo:'100' }] },
    ]
  }
}