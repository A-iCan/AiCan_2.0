/**
 * JWT Authentication System for AiCan Fly Purchase Endpoints
 * Implements secure JWT signing/verification for production bookings
 */

import { NextRequest, NextResponse } from 'next/server'
import { createHmac, randomBytes } from 'crypto'

interface JWTHeader {
  alg: string
  typ: string
}

interface JWTPurchasePayload {
  sub: string // user ID
  iat: number // issued at
  exp: number // expiration
  sessionId: string
  purchaseData: {
    flightId: string
    amount: number
    currency: string
    passengerCount: number
  }
  iss: string // issuer
}

interface JWTValidationResult {
  valid: boolean
  payload?: JWTPurchasePayload
  error?: string
}

class JWTAuthenticationSystem {
  private readonly secret: string
  private readonly algorithm = 'HS256'
  private readonly issuer = 'aican-fly'
  private readonly defaultExpiration = 30 * 60 // 30 minutes for purchase operations

  constructor() {
    const secret = process.env.JWT_SECRET
    if (!secret) {
      throw new Error('JWT_SECRET environment variable is required for production security')
    }
    if (secret.length < 32) {
      throw new Error('JWT_SECRET must be at least 32 characters long for security')
    }
    this.secret = secret
  }

  /**
   * Base64 URL encode (JWT spec compliant)
   */
  private base64UrlEncode(data: string): string {
    return Buffer.from(data)
      .toString('base64')
      .replace(/\+/g, '-')
      .replace(/\//g, '_')
      .replace(/=/g, '')
  }

  /**
   * Base64 URL decode (JWT spec compliant)
   */
  private base64UrlDecode(data: string): string {
    // Add padding if necessary
    let padded = data
    while (padded.length % 4) {
      padded += '='
    }
    
    return Buffer.from(
      padded.replace(/-/g, '+').replace(/_/g, '/'),
      'base64'
    ).toString('utf8')
  }

  /**
   * Create HMAC signature for JWT
   */
  private createSignature(header: string, payload: string): string {
    const data = `${header}.${payload}`
    const signature = createHmac('sha256', this.secret)
      .update(data)
      .digest('base64')
      .replace(/\+/g, '-')
      .replace(/\//g, '_')
      .replace(/=/g, '')
    
    return signature
  }

  /**
   * Generate JWT token for purchase operations
   */
  generatePurchaseToken(
    userId: string,
    sessionId: string,
    purchaseData: {
      flightId: string
      amount: number
      currency: string
      passengerCount: number
    },
    expirationSeconds?: number
  ): string {
    const now = Math.floor(Date.now() / 1000)
    const exp = now + (expirationSeconds || this.defaultExpiration)

    const header: JWTHeader = {
      alg: this.algorithm,
      typ: 'JWT'
    }

    const payload: JWTPurchasePayload = {
      sub: userId,
      iat: now,
      exp,
      sessionId,
      purchaseData,
      iss: this.issuer
    }

    // Encode header and payload
    const encodedHeader = this.base64UrlEncode(JSON.stringify(header))
    const encodedPayload = this.base64UrlEncode(JSON.stringify(payload))

    // Create signature
    const signature = this.createSignature(encodedHeader, encodedPayload)

    return `${encodedHeader}.${encodedPayload}.${signature}`
  }

  /**
   * Verify JWT token for purchase operations
   */
  verifyPurchaseToken(token: string): JWTValidationResult {
    try {
      const parts = token.split('.')
      if (parts.length !== 3) {
        return { valid: false, error: 'Invalid JWT format' }
      }

      const [encodedHeader, encodedPayload, signature] = parts

      // Verify signature
      const expectedSignature = this.createSignature(encodedHeader, encodedPayload)
      if (signature !== expectedSignature) {
        return { valid: false, error: 'Invalid signature' }
      }

      // Decode and validate header
      const header = JSON.parse(this.base64UrlDecode(encodedHeader)) as JWTHeader
      if (header.alg !== this.algorithm || header.typ !== 'JWT') {
        return { valid: false, error: 'Invalid header' }
      }

      // Decode payload
      const payload = JSON.parse(this.base64UrlDecode(encodedPayload)) as JWTPurchasePayload

      // Validate payload structure
      if (!payload.sub || !payload.iat || !payload.exp || !payload.sessionId || !payload.purchaseData) {
        return { valid: false, error: 'Invalid payload structure' }
      }

      // Check issuer
      if (payload.iss !== this.issuer) {
        return { valid: false, error: 'Invalid issuer' }
      }

      // Check expiration
      const now = Math.floor(Date.now() / 1000)
      if (payload.exp < now) {
        return { valid: false, error: 'Token expired' }
      }

      // Check issued at time (not in future)
      if (payload.iat > now + 60) { // Allow 1 minute clock skew
        return { valid: false, error: 'Token issued in future' }
      }

      // Validate purchase data structure
      const { flightId, amount, currency, passengerCount } = payload.purchaseData
      if (!flightId || typeof amount !== 'number' || !currency || typeof passengerCount !== 'number') {
        return { valid: false, error: 'Invalid purchase data' }
      }

      // Additional business logic validations
      if (amount <= 0 || amount > 50000) { // Max $50k per transaction
        return { valid: false, error: 'Invalid transaction amount' }
      }

      if (passengerCount < 1 || passengerCount > 9) { // Max 9 passengers
        return { valid: false, error: 'Invalid passenger count' }
      }

      if (!['USD', 'EUR', 'GBP', 'CAD'].includes(currency)) {
        return { valid: false, error: 'Unsupported currency' }
      }

      return { valid: true, payload }

    } catch (error) {
      return { 
        valid: false, 
        error: `Token validation error: ${error instanceof Error ? error.message : 'Unknown error'}` 
      }
    }
  }

  /**
   * Middleware to protect purchase endpoints with JWT
   */
  requirePurchaseAuth(
    handler: (request: NextRequest, payload: JWTPurchasePayload) => Promise<Response>
  ) {
    return async (request: NextRequest): Promise<Response> => {
      try {
        // Extract JWT from Authorization header
        const authHeader = request.headers.get('Authorization')
        if (!authHeader || !authHeader.startsWith('Bearer ')) {
          return NextResponse.json(
            { 
              error: 'Missing or invalid Authorization header',
              code: 'MISSING_AUTH_HEADER',
              required_format: 'Bearer <jwt_token>' 
            },
            { status: 401 }
          )
        }

        const token = authHeader.substring(7) // Remove 'Bearer '
        const validation = this.verifyPurchaseToken(token)

        if (!validation.valid || !validation.payload) {
          return NextResponse.json(
            { 
              error: 'Invalid or expired JWT token',
              code: 'INVALID_JWT',
              details: validation.error 
            },
            { status: 403 }
          )
        }

        // Add security headers for purchase operations
        const response = await handler(request, validation.payload)
        
        // Clone response to add headers (if it's not already a NextResponse)
        const newResponse = new NextResponse(response.body, {
          status: response.status,
          statusText: response.statusText,
          headers: response.headers
        })

        // Add security headers
        newResponse.headers.set('X-Purchase-Auth', 'verified')
        newResponse.headers.set('X-Transaction-Id', `tx_${Date.now()}_${randomBytes(4).toString('hex')}`)
        newResponse.headers.set('X-Content-Type-Options', 'nosniff')
        newResponse.headers.set('X-Frame-Options', 'DENY')
        newResponse.headers.set('Strict-Transport-Security', 'max-age=31536000; includeSubDomains')

        return newResponse

      } catch (error) {
        return NextResponse.json(
          { 
            error: 'Purchase authentication system error',
            code: 'AUTH_SYSTEM_ERROR',
            message: 'Please try again later'
          },
          { status: 500 }
        )
      }
    }
  }

  /**
   * Generate a secure purchase session token
   */
  generateSecurePurchaseSession(
    userId: string,
    flightId: string,
    amount: number,
    currency: string,
    passengerCount: number
  ): { token: string, sessionId: string, expiresAt: string } {
    const sessionId = `ps_${Date.now()}_${randomBytes(8).toString('hex')}`
    const expirationSeconds = 1800 // 30 minutes for purchase flow
    
    const token = this.generatePurchaseToken(
      userId,
      sessionId,
      { flightId, amount, currency, passengerCount },
      expirationSeconds
    )

    const expiresAt = new Date(Date.now() + (expirationSeconds * 1000)).toISOString()

    return { token, sessionId, expiresAt }
  }

  /**
   * Validate purchase token and extract flight details
   */
  validatePurchaseAndGetDetails(token: string): {
    valid: boolean
    flightId?: string
    amount?: number
    currency?: string
    passengerCount?: number
    userId?: string
    sessionId?: string
    error?: string
  } {
    const validation = this.verifyPurchaseToken(token)
    
    if (!validation.valid || !validation.payload) {
      return { valid: false, error: validation.error }
    }

    const { sub: userId, sessionId, purchaseData } = validation.payload
    const { flightId, amount, currency, passengerCount } = purchaseData

    return {
      valid: true,
      userId,
      sessionId,
      flightId,
      amount,
      currency,
      passengerCount
    }
  }
}

// Singleton instance
export const jwtAuth = new JWTAuthenticationSystem()

// Convenience export for middleware
export const requirePurchaseAuth = jwtAuth.requirePurchaseAuth.bind(jwtAuth)

export default jwtAuth