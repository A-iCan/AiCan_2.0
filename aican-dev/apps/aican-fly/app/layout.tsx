/**
 * AiCan Fly - Enterprise Root Layout
 * Following Google Material Design & AWS CloudFront optimization patterns
 */

import './globals.css'
import { Inter } from 'next/font/google'
import type { Metadata } from 'next'

// Google Fonts optimization (enterprise performance)
const inter = Inter({ 
  subsets: ['latin'],
  display: 'swap',
  preload: true
})

// Microsoft-style SEO optimization
export const metadata: Metadata = {
  title: 'AiCan Fly - AI-Powered Flight Search & Booking',
  description: 'Enterprise-grade AI flight search with Duffel API integration. Book flights with intelligent price comparison and route optimization.',
  keywords: ['AI flights', 'flight search', 'booking', 'travel', 'enterprise'],
  authors: [{ name: 'AiCan Team' }],
  robots: 'index, follow',
  viewport: 'width=device-width, initial-scale=1',
  
  // AWS CloudFront & CDN optimization
  icons: {
    icon: '/favicon.ico',
    shortcut: '/favicon-16x16.png',
    apple: '/apple-touch-icon.png',
  },
  
  // Salesforce-style brand consistency
  openGraph: {
    title: 'AiCan Fly - AI-Powered Flight Search',
    description: 'Enterprise AI flight booking platform',
    type: 'website',
    locale: 'en_US',
    siteName: 'AiCan Fly',
  },
  
  // Enterprise security headers
  other: {
    'X-UA-Compatible': 'IE=edge',
  },
}

// Google Analytics & enterprise monitoring preparation
export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en" className={inter.className}>
      <head>
        {/* Microsoft-style progressive web app support */}
        <meta name="theme-color" content="#000000" />
        <link rel="manifest" href="/manifest.json" />
        
        {/* AWS CloudFront preconnect optimization */}
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="" />
        
        {/* Enterprise monitoring hooks */}
        <meta name="build-version" content={process.env.NEXT_PUBLIC_BUILD_VERSION || 'dev'} />
        <meta name="deployment-env" content={process.env.DUFFEL_ENV || 'test'} />
      </head>
      <body className="min-h-screen bg-background font-sans antialiased">
        {/* Salesforce-style enterprise layout structure */}
        <div className="relative flex min-h-screen flex-col">
          <div className="flex-1">
            {children}
          </div>
        </div>
        
        {/* Enterprise error boundary & monitoring */}
        {process.env.NODE_ENV === 'production' && (
          <script
            dangerouslySetInnerHTML={{
              __html: `
                // Enterprise monitoring initialization
                window.__FLY_CONFIG__ = {
                  env: '${process.env.DUFFEL_ENV || 'test'}',
                  version: '${process.env.NEXT_PUBLIC_BUILD_VERSION || 'dev'}',
                  s2Project: '${process.env.S2_PROJECT || 'aican'}',
                  timestamp: '${new Date().toISOString()}'
                };
              `,
            }}
          />
        )}
      </body>
    </html>
  )
}