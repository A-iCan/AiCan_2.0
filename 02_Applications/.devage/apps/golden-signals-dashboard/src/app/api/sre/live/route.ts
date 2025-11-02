// Mandatory SRE endpoint - DO NOT REMOVE
export async function GET() {
  return Response.json({ 
    status: 'live',
    service: 'golden-signals-dashboard',
    timestamp: new Date().toISOString()
  });
}