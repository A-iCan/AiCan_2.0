import { NextResponse } from 'next/server'
import type { NextRequest } from 'next/server'

const ALLOW = [
  /^\/api\//, /^\/buy$/, /^\/thank-you$/,
  /^\/_next\//, /^\/favicon\.ico$/, /^\/robots\.txt$/
]

export function middleware(req: NextRequest) {
  const p = req.nextUrl.pathname
  if (ALLOW.some(rx => rx.test(p))) return NextResponse.next()
  // If your project uses Vercel Deployment Protection, this is still gated upstream.
  // Otherwise, implement your own auth here (cookie/JWT/etc).
  return NextResponse.next()
}

export const config = { matcher: ['/((?!.*\\.).*)'] }
