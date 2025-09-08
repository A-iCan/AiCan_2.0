# Arrival-Based & Depart-Based Search (MVP)
- `POST /api/flights/search` with body:
  - `mode`: "arrive_by" | "depart_at"
  - `origin`, `destination`, `date` (YYYY-MM-DD)
  - `arrive_by` (ISO) OR `depart_at` (ISO)
  - `allowVirtualInterlining`, `maxLayovers`, `minLayoverMins`, `buffer_minutes`
- Env keys (optional): `DUFFEL_API_KEY`, `AMADEUS_API_KEY`, `AMADEUS_API_SECRET`, `TEQUILA_API_KEY`
- Results include `missedConnectionBufferMins` and `virtualInterlined`.

When provider keys are absent, the route returns safe sample itineraries so the UX dev loop can proceed.
