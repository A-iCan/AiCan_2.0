// import { google } from '@google-ai/generative-ai'; // adjust when switching providers

interface Prefs { minLayoverMins: number; }
export async function getArrivals({ origin, destination, arriveByLocal, prefs }:
  { origin: string; destination: string; arriveByLocal: string; prefs: Prefs; }) {
  // TODO: integrate Google Gemini 2.5 Pro or other LLM here
  // For now, return a static result
  return [{
    origin,
    destination,
    arriveByLocal,
    suggestedDeparture: new Date().toISOString(),
    carrier: 'DemoAir',
    price: '0.00',
    currency: 'USD',
    layoverMins: prefs.minLayoverMins,
  }];
}
