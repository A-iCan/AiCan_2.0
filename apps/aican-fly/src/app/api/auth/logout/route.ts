export const runtime = 'nodejs';

import { NextRequest, NextResponse } from 'next/server'
import { auth } from '@/lib/auth'
import { monitoring } from '@/lib/monitoring'

/**
 * Authentication logout endpoint
 * Destroys session and clears cookies
 */
export async function POST(request: NextRequest) {
  try {
    const sessionId = request.cookies.get('session')?.value ||
                     request.headers.get('x-session-id')
    
    if (sessionId) {
      auth.destroySession(sessionId)
      monitoring.info('User logged out', { session_id: sessionId })
      monitoring.recordMetric('logouts', 1, 'count')
    }
    
    const response = NextResponse.json({
      success: true,
      message: 'Logged out successfully'
    })
    
    // Clear session cookie
    response.cookies.delete('session')
    
    return response
    
  } catch (error) {
    monitoring.error('Logout endpoint error', error as Error)
    
    return NextResponse.json({
      error: 'Internal server error'
    }, { status: 500 })
  }
}

export async function GET(request: NextRequest) {
  // Allow GET for convenience (logout links)
  return POST(request)
}