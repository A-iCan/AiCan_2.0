import { NextResponse } from 'next/server';

export const dynamic = 'force-dynamic';

export async function GET() {
  return NextResponse.json({
    status: 'live',
    service: 'AiCan-S2-Sample-App',
    timestamp: new Date().toISOString(),
    platform: 'Next.js 14 + AiCan S2 Enhanced',
    deployment: process.env.VERCEL_ENV || 'local'
  });
}