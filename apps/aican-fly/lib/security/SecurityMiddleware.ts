import { NextRequest, NextResponse } from 'next/server'
import { z } from 'zod'

// Security hardening middleware following SOLID principles

export interface SecurityValidator {
  validate(request: NextRequest): Promise<SecurityValidationResult>
}

export interface SecurityValidationResult {
  isValid: boolean
  errors: string[]
  riskLevel: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL'
}

export interface RateLimiter {
  checkLimit(identifier: string): Promise<boolean>
}

export interface InputSanitizer {
  sanitizeInput(input: any): any
}

// Single Responsibility: Rate limiting
export class MemoryRateLimiter implements RateLimiter {
  private requests = new Map<string, { count: number; resetTime: number }>()
  private maxRequests: number
  private windowMs: number

  constructor(maxRequests = 100, windowMs = 60000) {
    this.maxRequests = maxRequests
    this.windowMs = windowMs
  }

  async checkLimit(identifier: string): Promise<boolean> {
    const now = Date.now()
    const record = this.requests.get(identifier)

    if (!record || now > record.resetTime) {
      this.requests.set(identifier, {
        count: 1,
        resetTime: now + this.windowMs
      })
      return true
    }

    if (record.count >= this.maxRequests) {
      return false
    }

    record.count++
    return true
  }

  // Cleanup expired entries
  cleanup() {
    const now = Date.now()
    for (const [key, record] of this.requests.entries()) {
      if (now > record.resetTime) {
        this.requests.delete(key)
      }
    }
  }
}

// Single Responsibility: Input validation and sanitization
export class ZodInputSanitizer implements InputSanitizer {
  private commonSchemas = {
    email: z.string().email().max(254),
    phoneNumber: z.string().regex(/^[\d\s\-\+\(\)]+$/).max(20),
    currency: z.enum(['USD', 'EUR', 'GBP', 'AUD', 'CAD']),
    amount: z.number().min(0.01).max(50000),
    flightNumber: z.string().regex(/^[A-Z0-9]{2,8}$/).max(8),
    airportCode: z.string().regex(/^[A-Z]{3}$/).length(3),
    passengerName: z.string().min(1).max(100).regex(/^[a-zA-Z\s\-\.\']+$/),
    date: z.string().regex(/^\d{4}-\d{2}-\d{2}$/),
  }

  sanitizeInput(input: any): any {
    if (typeof input === 'string') {
      return this.sanitizeString(input)
    }
    
    if (Array.isArray(input)) {
      return input.map(item => this.sanitizeInput(item))
    }
    
    if (typeof input === 'object' && input !== null) {
      const sanitized: any = {}
      for (const [key, value] of Object.entries(input)) {
        sanitized[key] = this.sanitizeInput(value)
      }
      return sanitized
    }
    
    return input
  }

  private sanitizeString(str: string): string {
    return str
      .replace(/<script[^>]*>.*?<\/script>/gi, '') // Remove script tags
      .replace(/<[^>]*>/g, '') // Remove HTML tags
      .replace(/javascript:/gi, '') // Remove javascript: URLs
      .replace(/on\w+\s*=/gi, '') // Remove event handlers
      .trim()
  }

  validatePaymentData(data: any) {
    const schema = z.object({
      amount: this.commonSchemas.amount,
      currency: this.commonSchemas.currency,
      passenger_email: this.commonSchemas.email,
      passenger_name: this.commonSchemas.passengerName,
      flight_id: z.string().min(1).max(50)
    })

    return schema.parse(data)
  }

  validateFlightSearch(data: any) {
    const schema = z.object({
      origin: this.commonSchemas.airportCode,
      destination: this.commonSchemas.airportCode,
      departure_date: this.commonSchemas.date,
      return_date: this.commonSchemas.date.optional(),
      passengers: z.number().min(1).max(9)
    })

    return schema.parse(data)
  }
}

// Single Responsibility: Security validation
export class ComprehensiveSecurityValidator implements SecurityValidator {
  constructor(
    private rateLimiter: RateLimiter,
    private inputSanitizer: InputSanitizer
  ) {}

  async validate(request: NextRequest): Promise<SecurityValidationResult> {
    const errors: string[] = []
    let riskLevel: SecurityValidationResult['riskLevel'] = 'LOW'

    // Check rate limiting
    const clientIp = this.getClientIp(request)
    const rateLimitOk = await this.rateLimiter.checkLimit(clientIp)
    if (!rateLimitOk) {
      errors.push('Rate limit exceeded')
      riskLevel = 'HIGH'
    }

    // Validate headers
    const headerValidation = this.validateHeaders(request)
    if (!headerValidation.isValid) {
      errors.push(...headerValidation.errors)
      riskLevel = this.escalateRiskLevel(riskLevel, 'MEDIUM')
    }

    // Check for malicious patterns in URL
    const urlValidation = this.validateUrl(request.url)
    if (!urlValidation.isValid) {
      errors.push(...urlValidation.errors)
      riskLevel = this.escalateRiskLevel(riskLevel, 'HIGH')
    }

    // Validate request size
    const sizeValidation = this.validateRequestSize(request)
    if (!sizeValidation.isValid) {
      errors.push(...sizeValidation.errors)
      riskLevel = this.escalateRiskLevel(riskLevel, 'MEDIUM')
    }

    return {
      isValid: errors.length === 0,
      errors,
      riskLevel
    }
  }

  private getClientIp(request: NextRequest): string {
    return request.headers.get('x-forwarded-for')?.split(',')[0] ||
           request.headers.get('x-real-ip') ||
           '127.0.0.1'
  }

  private validateHeaders(request: NextRequest) {
    const errors: string[] = []
    
    // Required security headers
    const userAgent = request.headers.get('user-agent')
    if (!userAgent || userAgent.length < 10) {
      errors.push('Invalid or missing User-Agent header')
    }

    // Check for suspicious patterns
    if (userAgent && /bot|crawler|spider/i.test(userAgent) && 
        !request.url.includes('/api/robots')) {
      errors.push('Suspicious bot activity detected')
    }

    const referer = request.headers.get('referer')
    if (referer && !this.isValidReferer(referer)) {
      errors.push('Invalid referer header')
    }

    return {
      isValid: errors.length === 0,
      errors
    }
  }

  private validateUrl(url: string) {
    const errors: string[] = []
    
    // Check for path traversal attempts
    if (url.includes('../') || url.includes('..\\')) {
      errors.push('Path traversal attempt detected')
    }

    // Check for SQL injection patterns
    const sqlPatterns = /(\bunion\b|\bselect\b|\binsert\b|\bdelete\b|\bdrop\b|\bcreate\b)/i
    if (sqlPatterns.test(url)) {
      errors.push('SQL injection attempt detected')
    }

    // Check for XSS attempts
    const xssPatterns = /<script|javascript:|on\w+\s*=/i
    if (xssPatterns.test(decodeURIComponent(url))) {
      errors.push('XSS attempt detected')
    }

    return {
      isValid: errors.length === 0,
      errors
    }
  }

  private validateRequestSize(request: NextRequest) {
    const errors: string[] = []
    const contentLength = request.headers.get('content-length')
    
    if (contentLength) {
      const size = parseInt(contentLength, 10)
      if (size > 10 * 1024 * 1024) { // 10MB limit
        errors.push('Request size too large')
      }
    }

    return {
      isValid: errors.length === 0,
      errors
    }
  }

  private isValidReferer(referer: string): boolean {
    try {
      const refererUrl = new URL(referer)
      const allowedDomains = ['localhost', 'aican.fly', 'vercel.app']
      return allowedDomains.some(domain => 
        refererUrl.hostname === domain || refererUrl.hostname.endsWith(`.${domain}`)
      )
    } catch {
      return false
    }
  }

  private escalateRiskLevel(
    current: SecurityValidationResult['riskLevel'],
    new_level: SecurityValidationResult['riskLevel']
  ): SecurityValidationResult['riskLevel'] {
    const levels = { LOW: 1, MEDIUM: 2, HIGH: 3, CRITICAL: 4 }
    return levels[new_level] > levels[current] ? new_level : current
  }
}

// Factory for creating security middleware
export class SecurityFactory {
  static createDevelopmentSecurity(): SecurityValidator {
    return new ComprehensiveSecurityValidator(
      new MemoryRateLimiter(1000, 60000), // Relaxed for development
      new ZodInputSanitizer()
    )
  }

  static createProductionSecurity(): SecurityValidator {
    return new ComprehensiveSecurityValidator(
      new MemoryRateLimiter(100, 60000), // Strict for production
      new ZodInputSanitizer()
    )
  }
}

// Middleware function for Next.js
export async function securityMiddleware(request: NextRequest) {
  const security = SecurityFactory.createProductionSecurity()
  const validation = await security.validate(request)

  if (!validation.isValid) {
    console.warn('Security validation failed:', {
      url: request.url,
      errors: validation.errors,
      riskLevel: validation.riskLevel,
      timestamp: new Date().toISOString()
    })

    if (validation.riskLevel === 'CRITICAL' || validation.riskLevel === 'HIGH') {
      return NextResponse.json(
        { error: 'Security validation failed', code: 'SECURITY_VIOLATION' },
        { status: 403 }
      )
    }
  }

  return NextResponse.next()
}