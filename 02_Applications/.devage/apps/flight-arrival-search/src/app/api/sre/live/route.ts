// Mandatory SRE endpoint - DO NOT REMOVE
export async function GET() {
  return Response.json({ 
    status: 'live',
    service: 'flight-arrival-search',
    timestamp: new Date().toISOString()
  });
}