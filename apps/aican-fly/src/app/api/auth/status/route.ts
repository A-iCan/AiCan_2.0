export const runtime = 'nodejs';

import { NextRequest, NextResponse } from 'next/server'
import { auth } from '@/lib/auth'
import { monitoring } from '@/lib/monitoring'

/**
 * Authentication status endpoint
 * Returns current session information
 */
export async function GET(request: NextRequest) {
  try {
    const sessionId = request.cookies.get('session')?.value ||
                     request.headers.get('x-session-id')
    
    if (!sessionId) {
      return NextResponse.json({
        authenticated: false,
        message: 'No session found'
      })
    }
    
    const session = auth.validateSession(sessionId, request)
    
    if (!session) {
      return NextResponse.json({
        authenticated: false,
        message: 'Session invalid or expired'
      })
    }
    
    return NextResponse.json({
      authenticated: true,
      session: {
        id: session.id,
        userId: session.userId,
        createdAt: session.createdAt,
        lastActivity: session.lastActivity
      },
      authStatus: auth.getAuthStatus()
    })
    
  } catch (error) {
    monitoring.error('Auth status endpoint error', error as Error)
    
    return NextResponse.json({
      authenticated: false,
      error: 'Internal server error'
    }, { status: 500 })
  }
}