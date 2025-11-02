import { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'AiCan Fly - Production Flight Booking',
  description: 'AI-powered flight booking system with real purchase capability',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-gray-50">
        <div id="root" className="app">
          {children}
        </div>
      </body>
    </html>
  )
}