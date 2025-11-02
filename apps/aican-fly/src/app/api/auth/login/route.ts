export const runtime = 'nodejs';

import { NextRequest, NextResponse } from 'next/server'
import { auth } from '@/lib/auth'
import { monitoring } from '@/lib/monitoring'

/**
 * Authentication login endpoint
 * Supports both password and API token authentication
 */
export async function POST(request: NextRequest) {
  try {
    const body = await request.json()
    const { username, password, token } = body
    
    const ip = request.headers.get('x-forwarded-for')?.split(',')[0] || 'unknown'
    
    // Check if IP is locked out
    if (auth.isIPLockedOut(ip)) {
      monitoring.recordSecurityEvent({
        type: 'rate_limit_exceeded',
        severity: 'high',
        ip,
        userAgent: request.headers.get('user-agent') || 'unknown',
        details: {
          reason: 'LOGIN_ATTEMPT_DURING_LOCKOUT',
          username
        }
      })
      
      return NextResponse.json({
        error: 'Too many failed attempts. Please try again later.',
        lockout: true
      }, { status: 429 })
    }
    
    let authSuccess = false
    let userId = ''
    
    // Token-based authentication
    if (token) {
      authSuccess = auth.authenticateWithToken(token)
      userId = authSuccess ? 'api-user' : ''
      
      monitoring.info('Token authentication attempt', {
        success: authSuccess,
        ip,
        token_length: token.length
      })
    }
    
    // Username/password authentication
    else if (username && password) {
      // Simple demo authentication - in production, use proper password hashing
      const validCredentials = [
        { username: 'admin', password: process.env.ADMIN_PASSWORD || 'aican-fly-2024' },
        { username: 'demo', password: 'demo' },
        { username: process.env.AUTH_USERNAME, password: process.env.AUTH_PASSWORD }
      ].filter(cred => cred.username && cred.password)
      
      const credential = validCredentials.find(
        cred => cred.username === username && cred.password === password
      )
      
      authSuccess = !!credential
      userId = authSuccess ? username : ''
      
      monitoring.info('Password authentication attempt', {
        username,
        success: authSuccess,
        ip
      })
    }
    
    else {
      return NextResponse.json({
        error: 'Username/password or token required'
      }, { status: 400 })
    }
    
    if (authSuccess) {
      // Clear failed attempts on successful login
      auth.clearFailedAttempts(ip)
      
      // Create session
      const session = auth.createSession(userId, request)
      
      // Create response with session cookie
      const response = NextResponse.json({
        success: true,
        sessionId: session.id,
        userId: session.userId,
        expiresAt: new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString()
      })
      
      // Set secure session cookie
      response.cookies.set('session', session.id, {
        httpOnly: true,
        secure: process.env.NODE_ENV === 'production',
        sameSite: 'strict',
        maxAge: 24 * 60 * 60, // 24 hours
        path: '/'
      })
      
      monitoring.recordMetric('successful_logins', 1, 'count', {
        method: token ? 'token' : 'password',
        user_id: userId
      })
      
      return response
      
    } else {
      // Record failed attempt
      auth.recordFailedAttempt(ip)
      
      monitoring.recordMetric('failed_logins', 1, 'count', {
        method: token ? 'token' : 'password',
        username: username || 'token-auth'
      })
      
      return NextResponse.json({
        error: 'Invalid credentials'
      }, { status: 401 })
    }
    
  } catch (error) {
    monitoring.error('Login endpoint error', error as Error)
    
    return NextResponse.json({
      error: 'Internal server error'
    }, { status: 500 })
  }
}