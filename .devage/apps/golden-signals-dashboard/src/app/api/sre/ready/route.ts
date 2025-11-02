// Mandatory SRE endpoint - DO NOT REMOVE  
export async function GET() {
  return Response.json({
    status: 'ready',
    service: 'golden-signals-dashboard',
    dependencies: 'healthy'
  });
}