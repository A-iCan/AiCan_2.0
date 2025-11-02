import type { Metadata, Viewport } from 'next'
import './globals.css'
import ErrorBoundary from '../components/ErrorBoundary'

// Viewport configuration - separated from metadata as per Next.js 14+ best practices
export const viewport: Viewport = {
  width: 'device-width',
  initialScale: 1,
  maximumScale: 5, // WCAG compliance: allow 5x zoom for accessibility
  userScalable: true, // Critical for accessibility - never disable user scaling
  themeColor: [
    { media: '(prefers-color-scheme: light)', color: '#2563eb' },
    { media: '(prefers-color-scheme: dark)', color: '#1e40af' }
  ],
  colorScheme: 'light dark'
}

export const metadata: Metadata = {
  title: 'AiCan Fly - Enterprise Flight Booking',
  description: 'AI-powered enterprise flight booking with real-time search, secure transactions, and 88/88 security compliance',
  keywords: ['flights', 'booking', 'AI', 'enterprise', 'travel', 'secure', 'PWA'],
  robots: 'index, follow',
  manifest: '/manifest.json',
  appleWebApp: {
    capable: true,
    statusBarStyle: 'default',
    title: 'AiCan Fly'
  },
  formatDetection: {
    telephone: false
  }
}

interface RootLayoutProps {
  children: React.ReactNode
}

export default function RootLayout({ children }: RootLayoutProps) {
  return (
    <html lang="en" className="h-full">
      <head>
        <link rel="manifest" href="/manifest.json" />
        <link rel="icon" href="/favicon.ico" />
        <link rel="apple-touch-icon" href="/icons/icon-192x192.png" />
        <meta name="apple-mobile-web-app-capable" content="yes" />
        <meta name="apple-mobile-web-app-status-bar-style" content="default" />
        <meta name="apple-mobile-web-app-title" content="AiCan Fly" />
        <meta name="mobile-web-app-capable" content="yes" />
        <meta name="msapplication-config" content="/browserconfig.xml" />
        <meta name="msapplication-TileColor" content="#2563eb" />
        <link
          rel="stylesheet"
          href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"
          integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY="
          crossOrigin=""
        />
        <script
          src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"
          integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo="
          crossOrigin=""
          async
        />
      </head>
      <body className="h-full bg-gradient-to-br from-slate-50 to-blue-50 antialiased">
        <div className="min-h-screen flex flex-col">
          <header className="bg-white shadow-sm border-b">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
              <div className="flex justify-between items-center h-16">
                <div className="flex items-center space-x-4">
                  <div className="text-2xl font-bold bg-gradient-to-r from-blue-600 to-indigo-600 bg-clip-text text-transparent">
                    ✈️ AiCan Fly
                  </div>
                  <div className="hidden sm:flex items-center px-2 py-1 bg-green-100 text-green-800 text-xs rounded-full">
                    <span className="w-2 h-2 bg-green-500 rounded-full mr-1"></span>
                    Enterprise
                  </div>
                </div>
                <div className="flex items-center space-x-3">
                  <button className="text-gray-600 hover:text-gray-900 text-sm">
                    Support
                  </button>
                  <button className="bg-blue-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-blue-700 transition-colors">
                    Sign In
                  </button>
                </div>
              </div>
            </div>
          </header>
          
          <main className="flex-1">
            <ErrorBoundary>
              {children}
            </ErrorBoundary>
          </main>
          
          <footer className="bg-gray-50 border-t mt-8">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
              <div className="text-center text-sm text-gray-600">
                <p>© 2024 AiCan Fly Enterprise. Built with AI-powered flight search technology.</p>
                <p className="mt-1">
                  Powered by Duffel API v2 • Next.js 14 • Enterprise Architecture
                </p>
              </div>
            </div>
          </footer>
        </div>
      </body>
    </html>
  )
}