import type { Metadata } from 'next'

export const metadata: Metadata = {
  title: 'AiCan S2 Enhanced Platform',
  description: 'Research-validated platform standing on the shoulders of giants',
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