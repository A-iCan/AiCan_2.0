# AiCan Fly UI

Enterprise-grade Jamstack frontend for AiCan Fly flight search platform.

## Features

- ✈️ **Dual-Mode Search**: Search by departure time OR arrival time
- 🎨 **Modern UI**: Built with Next.js, React, and Tailwind CSS
- 🚀 **Performance**: Static generation with CDN-ready deployment
- 📱 **Responsive**: Mobile-first design with excellent UX
- 🔌 **API Integration**: Connects to microservices backend
- ♿ **Accessible**: WCAG compliant interface

## Getting Started

Install dependencies:
```bash
npm install
```

Start development server:
```bash
npm run dev
```

Build for production:
```bash
npm run build
npm start
```

## Environment Variables

Create `.env.local` with:
```
API_URL=http://localhost:3000
NEXT_PUBLIC_API_URL=http://localhost:3000
```

## Architecture

- **Framework**: Next.js 14 with TypeScript
- **Styling**: Tailwind CSS with custom design system
- **State**: React hooks for local state management
- **API**: RESTful calls to microservices backend
- **Deployment**: Vercel-ready with CDN optimization

## Enterprise Integration

- Connects to API Gateway on port 3000
- Health check endpoint: `/api/health`
- SRE monitoring integration
- Error boundaries and resilient error handling
