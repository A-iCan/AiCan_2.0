import { NextRequest, NextResponse } from 'next/server'
import { securityMiddleware } from './lib/security/SecurityMiddleware'

const ALLOW = [
  /^\/api\//, /^\/buy$/, /^\/thank-you$/,
  /^\/_next\//, /^\/favicon\.ico$/, /^\/robots\.txt$/,
  /^\/manifest\.json$/, /^\/icons\//
]

export async function middleware(request: NextRequest) {
  const pathname = request.nextUrl.pathname

  // Apply security validation to all requests
  const securityResponse = await securityMiddleware(request)
  if (securityResponse.status !== 200) {
    return securityResponse
  }

  // Check if path is allowed
  if (ALLOW.some(regex => regex.test(pathname))) {
    return addSecurityHeaders(NextResponse.next())
  }

  // Apply additional security for protected routes
  return addSecurityHeaders(NextResponse.next())
}

function addSecurityHeaders(response: NextResponse): NextResponse {
  // OWASP recommended security headers
  response.headers.set('X-Frame-Options', 'DENY')
  response.headers.set('X-Content-Type-Options', 'nosniff')
  response.headers.set('Referrer-Policy', 'strict-origin-when-cross-origin')
  response.headers.set('X-XSS-Protection', '1; mode=block')
  response.headers.set('X-DNS-Prefetch-Control', 'off')
  response.headers.set('X-Download-Options', 'noopen')
  response.headers.set('X-Permitted-Cross-Domain-Policies', 'none')
  
  // Content Security Policy
  response.headers.set('Content-Security-Policy', 
    "default-src 'self'; " +
    "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://unpkg.com; " +
    "style-src 'self' 'unsafe-inline' https://unpkg.com; " +
    "img-src 'self' data: https:; " +
    "font-src 'self' data:; " +
    "connect-src 'self' https://api.stripe.com https://api.duffel.com; " +
    "frame-ancestors 'none'; " +
    "base-uri 'self'; " +
    "form-action 'self';"
  )

  // Permissions Policy
  response.headers.set('Permissions-Policy',
    'geolocation=(), ' +
    'microphone=(), ' +
    'camera=(), ' +
    'payment=(self), ' +
    'fullscreen=(self)'
  )

  // Strict Transport Security for production
  if (process.env.NODE_ENV === 'production') {
    response.headers.set('Strict-Transport-Security', 
      'max-age=31536000; includeSubDomains; preload'
    )
  }

  return response
}

export const config = { 
  matcher: [
    '/((?!_next/static|_next/image|favicon.ico|manifest.json|icons/).*)'
  ] 
}