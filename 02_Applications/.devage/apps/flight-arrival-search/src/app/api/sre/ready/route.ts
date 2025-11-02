// Mandatory SRE endpoint - DO NOT REMOVE  
export async function GET() {
  return Response.json({
    status: 'ready',
    service: 'flight-arrival-search',
    dependencies: 'healthy'
  });
}