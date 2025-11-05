import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'AI DevForce - Ship Faster with AI Agent Teams',
  description: '10x faster development with coordinated AI agents + human expertise. Automate code reviews, testing, documentation, and bug fixes with Google Gemini AI.',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  )
}
