import type { Metadata } from 'next'
import { Inter } from 'next/font/google'
import './globals.css'
import PWAInstall from '@/components/PWAInstall'

const inter = Inter({ subsets: ['latin'] })

export const metadata: Metadata = {
  title: 'AiCan Fly - 24-Hour AI App Factory',
  description: 'Build and deploy production-ready AI-powered multimodal applications using orchestrated agent workflows in 24 hours. Enterprise-grade development with real ticket transactions.',
  keywords: 'AI, app development, rapid prototyping, 24-hour sprint',
  manifest: '/manifest.json',
  themeColor: '#7c3aed',
  viewport: 'width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no',
  appleWebApp: {
    capable: true,
    statusBarStyle: 'black-translucent',
    title: 'AiCan Fly'
  },
  openGraph: {
    title: 'AiCan Fly - 24-Hour AI App Factory',
    description: 'Build and deploy production-ready AI-powered multimodal applications using orchestrated agent workflows in 24 hours. Enterprise-grade development with real ticket transactions.',
    type: 'website',
    images: ['/icons/icon-512x512.png']
  },
  twitter: {
    card: 'summary_large_image',
    title: 'AiCan Fly - 24-Hour AI App Factory',
    description: 'Build and deploy production-ready AI-powered multimodal applications using orchestrated agent workflows in 24 hours. Enterprise-grade development with real ticket transactions.',
    images: ['/icons/icon-512x512.png']
  }
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body className={inter.className}>
        <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900">
          {children}
          <PWAInstall />
        </div>
      </body>
    </html>
  )
}
