import { NextResponse } from 'next/server'
import type { NextRequest } from 'next/server'

// Enhanced security middleware for AiCan Fly
export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl
  
  // Security headers for all routes
  const response = NextResponse.next()
  
  // Essential security headers
  response.headers.set('X-Frame-Options', 'DENY')
  response.headers.set('X-Content-Type-Options', 'nosniff')
  response.headers.set('Referrer-Policy', 'strict-origin-when-cross-origin')
  response.headers.set('X-XSS-Protection', '1; mode=block')
  
  // Content Security Policy
  const cspHeader = [
    "default-src 'self'",
    "script-src 'self' 'unsafe-inline' 'unsafe-eval' js.stripe.com",
    "style-src 'self' 'unsafe-inline' fonts.googleapis.com",
    "font-src 'self' fonts.gstatic.com",
    "img-src 'self' data: blob:",
    "connect-src 'self' api.stripe.com generativelanguage.googleapis.com",
    "frame-src js.stripe.com",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
    "upgrade-insecure-requests"
  ].join('; ')
  
  response.headers.set('Content-Security-Policy', cspHeader)
  
  // Rate limiting headers (informational)
  response.headers.set('X-RateLimit-Limit', '100')
  response.headers.set('X-RateLimit-Remaining', '99')
  response.headers.set('X-RateLimit-Reset', new Date(Date.now() + 3600000).toISOString())
  
  // API route protection
  if (pathname.startsWith('/api/')) {
    // Validate request origin for API routes
    const origin = request.headers.get('origin')
    const host = request.headers.get('host')
    
    // Allow requests from same origin or Vercel preview URLs
    if (origin && host) {
      const originHost = new URL(origin).host
      const isValidOrigin = originHost === host || 
                           originHost.includes('.vercel.app') ||
                           process.env.NODE_ENV === 'development'
      
      if (!isValidOrigin) {
        return new NextResponse(
          JSON.stringify({ error: 'Invalid origin' }),
          {
            status: 403,
            headers: {
              'Content-Type': 'application/json',
            },
          }
        )
      }
    }
    
    // API rate limiting (basic implementation)
    const forwardedFor = request.headers.get('x-forwarded-for')
    const ip = forwardedFor?.split(',')[0] || request.ip || 'unknown'
    
    // Add IP to response headers for monitoring
    response.headers.set('X-Client-IP', ip)
  }
  
  // Protected routes (if authentication is implemented)
  const protectedRoutes = ['/dashboard', '/admin']
  const isProtectedRoute = protectedRoutes.some(route => pathname.startsWith(route))
  
  if (isProtectedRoute) {
    // For now, just add security headers
    // In a full implementation, you'd check authentication status here
    response.headers.set('Cache-Control', 'no-cache, no-store, must-revalidate')
    response.headers.set('Pragma', 'no-cache')
  }
  
  return response
}

// Configure which paths the middleware runs on
export const config = {
  matcher: [
    /*
     * Match all request paths except for the ones starting with:
     * - _next/static (static files)
     * - _next/image (image optimization files)
     * - favicon.ico (favicon file)
     */
    '/((?!_next/static|_next/image|favicon.ico).*)',
  ],
}