import { NextResponse } from 'next/server';

export async function GET() {
  return NextResponse.json({
    service: "aican-read",
    routes: [
      "/api/pipeline",
      "/api/generate",
      "/api/gumroad-webhook",
      "/api/storybook-patterns",
      "/api/_routes"
    ],
    timestamp: new Date().toISOString()
  });
}
