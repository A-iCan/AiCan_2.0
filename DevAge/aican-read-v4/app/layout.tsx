import './globals.css';
import type { Metadata } from 'next';
import type { ReactNode } from 'react';
import { ClerkProvider } from '@clerk/nextjs';
import { AuthWrapper } from '../components/AuthWrapper';

export const metadata: Metadata = {
  title: 'AiCan Read - AI Storybook Generator',
  description: 'Create magical children\'s storybooks with AI-generated illustrations and narration powered by Google Gemini',
  keywords: ['AI', 'storybook', 'children', 'education', 'Gemini', 'narration', 'illustrations'],
  authors: [{ name: 'AiCan Team' }],
  openGraph: {
    title: 'AiCan Read - AI Storybook Generator',
    description: 'Create magical children\'s storybooks with AI',
    type: 'website',
  },
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <ClerkProvider>
      <html lang="en">
        <head>
          <link rel="preconnect" href="https://fonts.googleapis.com" />
          <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
          <link
            href="https://fonts.googleapis.com/css2?family=Crimson+Pro:wght@400;600;700&family=Poppins:wght@400;500;600;700&display=swap"
            rel="stylesheet"
          />
        </head>
        <body>
          <AuthWrapper>
            <div className="min-h-screen py-8 px-4">
              {children}
            </div>

            {/* Footer */}
            <footer className="py-8 text-center text-sm text-slate-500">
              <p>
                Built with ❤️ by AiCan Team • Powered by Google Gemini AI
              </p>
            </footer>
          </AuthWrapper>
        </body>
      </html>
    </ClerkProvider>
  );
}
