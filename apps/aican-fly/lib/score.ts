import type { Itinerary } from './providers/types'

export function scoreItinerary(it: Itinerary, prefs?:{minLayoverMins?:number}){
  // Start from 100, subtract penalties for too-short layovers and long total time.
  let s = 100;
  const minL = prefs?.minLayoverMins ?? 60;
  for (let i=1;i<it.legs.length;i++){
    const prev = new Date(it.legs[i-1].arriveUTC).getTime();
    const next = new Date(it.legs[i].departUTC).getTime();
    const lay = (next - prev)/60000;
    (it.legs[i] as any).layoverMins = lay;
    if (lay < minL) s -= (minL - lay); // penalize short layovers
  }
  // Penalize long itineraries (soft)
  s -= Math.max(0, (it.totalDurationMins - 480))/20;
  return Math.max(0, Math.round(s));
}