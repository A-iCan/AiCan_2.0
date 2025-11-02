/**
 * Authentication system for AiCan Fly
 * Implements secure token-based authentication for Vercel deployment
 */

import { NextRequest, NextResponse } from 'next/server'
import { monitoring } from './monitoring'

interface AuthConfig {
  sessionTimeout: number // in milliseconds
  maxFailedAttempts: number
  lockoutDuration: number // in milliseconds
}

interface Session {
  id: string
  userId: string
  createdAt: string
  lastActivity: string
  ip: string
  userAgent: string
}

interface FailedAttempt {
  ip: string
  timestamp: string
  attempts: number
}

class AuthenticationSystem {
  private config: AuthConfig
  private sessions: Map<string, Session> = new Map()
  private failedAttempts: Map<string, FailedAttempt> = new Map()
  
  constructor() {
    this.config = {
      sessionTimeout: 24 * 60 * 60 * 1000, // 24 hours
      maxFailedAttempts: 5,
      lockoutDuration: 15 * 60 * 1000 // 15 minutes
    }
    
    // Cleanup expired sessions and failed attempts every hour
    setInterval(() => {
      this.cleanupExpiredData()
    }, 60 * 60 * 1000)
  }

  // Generate secure session ID
  private generateSessionId(): string {
    return crypto.randomUUID()
  }

  // Get client IP address
  private getClientIP(request: NextRequest): string {
    const forwardedFor = request.headers.get('x-forwarded-for')
    return forwardedFor?.split(',')[0]?.trim() || 
           request.headers.get('x-real-ip') || 
           'unknown'
  }

  // Check if IP is locked out due to failed attempts
  isIPLockedOut(ip: string): boolean {
    const failedAttempt = this.failedAttempts.get(ip)
    
    if (!failedAttempt) {
      return false
    }
    
    const timeSinceLastAttempt = Date.now() - new Date(failedAttempt.timestamp).getTime()
    
    // Reset attempts if lockout duration has passed
    if (timeSinceLastAttempt > this.config.lockoutDuration) {
      this.failedAttempts.delete(ip)
      return false
    }
    
    return failedAttempt.attempts >= this.config.maxFailedAttempts
  }

  // Record failed authentication attempt
  recordFailedAttempt(ip: string) {
    const existing = this.failedAttempts.get(ip)
    const now = new Date().toISOString()
    
    if (existing) {
      const timeSinceLastAttempt = Date.now() - new Date(existing.timestamp).getTime()
      
      // Reset attempts if more than lockout duration has passed
      if (timeSinceLastAttempt > this.config.lockoutDuration) {
        this.failedAttempts.set(ip, {
          ip,
          timestamp: now,
          attempts: 1
        })
      } else {
        existing.attempts += 1
        existing.timestamp = now
      }
    } else {
      this.failedAttempts.set(ip, {
        ip,
        timestamp: now,
        attempts: 1
      })
    }
    
    const currentAttempts = this.failedAttempts.get(ip)!
    
    monitoring.recordSecurityEvent({
      type: 'authentication_failure',
      severity: currentAttempts.attempts >= this.config.maxFailedAttempts ? 'high' : 'medium',
      ip,
      userAgent: 'unknown',
      details: {
        attempts: currentAttempts.attempts,
        lockout_active: currentAttempts.attempts >= this.config.maxFailedAttempts
      }
    })
  }

  // Clear failed attempts for IP (on successful auth)
  clearFailedAttempts(ip: string) {
    this.failedAttempts.delete(ip)
  }

  // Create new session
  createSession(userId: string, request: NextRequest): Session {
    const sessionId = this.generateSessionId()
    const ip = this.getClientIP(request)
    const userAgent = request.headers.get('user-agent') || 'unknown'
    const now = new Date().toISOString()
    
    const session: Session = {
      id: sessionId,
      userId,
      createdAt: now,
      lastActivity: now,
      ip,
      userAgent
    }
    
    this.sessions.set(sessionId, session)
    
    monitoring.info('Session created', {
      session_id: sessionId,
      user_id: userId,
      ip,
      user_agent: userAgent
    })
    
    monitoring.recordMetric('sessions_created', 1, 'count')
    
    return session
  }

  // Validate session
  validateSession(sessionId: string, request: NextRequest): Session | null {
    const session = this.sessions.get(sessionId)
    
    if (!session) {
      return null
    }
    
    const now = Date.now()
    const lastActivity = new Date(session.lastActivity).getTime()
    
    // Check if session has expired
    if (now - lastActivity > this.config.sessionTimeout) {
      this.sessions.delete(sessionId)
      
      monitoring.info('Session expired', {
        session_id: sessionId,
        user_id: session.userId
      })
      
      return null
    }
    
    // Validate IP consistency (optional security measure)
    const currentIP = this.getClientIP(request)
    if (session.ip !== currentIP && process.env.NODE_ENV === 'production') {
      monitoring.recordSecurityEvent({
        type: 'suspicious_activity',
        severity: 'medium',
        ip: currentIP,
        userAgent: request.headers.get('user-agent') || 'unknown',
        details: {
          session_id: sessionId,
          original_ip: session.ip,
          current_ip: currentIP,
          reason: 'IP_MISMATCH'
        }
      })
      
      // For now, just log but don't invalidate session
      // In stricter security mode, you might want to invalidate
    }
    
    // Update last activity
    session.lastActivity = new Date().toISOString()
    
    return session
  }

  // Destroy session
  destroySession(sessionId: string) {
    const session = this.sessions.get(sessionId)
    
    if (session) {
      this.sessions.delete(sessionId)
      
      monitoring.info('Session destroyed', {
        session_id: sessionId,
        user_id: session.userId
      })
      
      monitoring.recordMetric('sessions_destroyed', 1, 'count')
    }
  }

  // Authenticate with simple token (for API access)
  authenticateWithToken(token: string): boolean {
    const validTokens = [
      process.env.API_TOKEN,
      process.env.WEBHOOK_TOKEN,
      process.env.INTERNAL_API_TOKEN
    ].filter(Boolean)
    
    return validTokens.includes(token)
  }

  // Generate API response with authentication
  requireAuth(handler: (request: NextRequest, session: Session) => Promise<Response>) {
    return async (request: NextRequest) => {
      const ip = this.getClientIP(request)
      
      // Check IP lockout
      if (this.isIPLockedOut(ip)) {
        monitoring.recordSecurityEvent({
          type: 'rate_limit_exceeded',
          severity: 'high',
          ip,
          userAgent: request.headers.get('user-agent') || 'unknown',
          details: {
            reason: 'IP_LOCKED_OUT',
            max_attempts: this.config.maxFailedAttempts
          }
        })
        
        return NextResponse.json(
          { error: 'Too many failed attempts. Please try again later.' },
          { status: 429 }
        )
      }
      
      // Try session authentication first
      const sessionId = request.cookies.get('session')?.value ||
                       request.headers.get('x-session-id')
      
      if (sessionId) {
        const session = this.validateSession(sessionId, request)
        
        if (session) {
          return handler(request, session)
        }
      }
      
      // Try token authentication
      const authHeader = request.headers.get('authorization')
      const token = authHeader?.replace('Bearer ', '')
      
      if (token && this.authenticateWithToken(token)) {
        // Create temporary session for token auth
        const tempSession: Session = {
          id: 'token-auth',
          userId: 'api-user',
          createdAt: new Date().toISOString(),
          lastActivity: new Date().toISOString(),
          ip,
          userAgent: request.headers.get('user-agent') || 'unknown'
        }
        
        return handler(request, tempSession)
      }
      
      // Authentication failed
      this.recordFailedAttempt(ip)
      
      return NextResponse.json(
        { error: 'Authentication required' },
        { status: 401 }
      )
    }
  }

  // Cleanup expired sessions and failed attempts
  private cleanupExpiredData() {
    const now = Date.now()
    let expiredSessions = 0
    let clearedAttempts = 0
    
    // Clean expired sessions
    for (const [sessionId, session] of this.sessions.entries()) {
      const lastActivity = new Date(session.lastActivity).getTime()
      
      if (now - lastActivity > this.config.sessionTimeout) {
        this.sessions.delete(sessionId)
        expiredSessions++
      }
    }
    
    // Clean old failed attempts
    for (const [ip, attempt] of this.failedAttempts.entries()) {
      const attemptTime = new Date(attempt.timestamp).getTime()
      
      if (now - attemptTime > this.config.lockoutDuration) {
        this.failedAttempts.delete(ip)
        clearedAttempts++
      }
    }
    
    if (expiredSessions > 0 || clearedAttempts > 0) {
      monitoring.info('Authentication cleanup completed', {
        expired_sessions: expiredSessions,
        cleared_failed_attempts: clearedAttempts,
        active_sessions: this.sessions.size,
        locked_ips: this.failedAttempts.size
      })
    }
  }

  // Get authentication status
  getAuthStatus() {
    return {
      active_sessions: this.sessions.size,
      locked_ips: Array.from(this.failedAttempts.values()).filter(
        attempt => attempt.attempts >= this.config.maxFailedAttempts
      ).length,
      total_failed_attempts: this.failedAttempts.size,
      config: this.config
    }
  }
}

// Singleton instance
export const auth = new AuthenticationSystem()

// Middleware helper for protecting routes
export function withAuth<T extends (request: NextRequest, ...args: any[]) => any>(
  handler: T
): (request: NextRequest, ...args: any[]) => Promise<Response> {
  return auth.requireAuth(handler as any) as any
}

export default auth