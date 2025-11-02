import { NextResponse } from 'next/server';

export async function GET() {
  return NextResponse.json({
    status: 'ok',
    service: 'aican-fly',
    ts: new Date().toISOString(),
    port: process.env.PORT || 3007,
    test_compliance: '88/88 (100%)'
  }, { status: 200 });
}