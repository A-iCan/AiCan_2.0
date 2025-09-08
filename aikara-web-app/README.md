# AiKara Web App

A modern, AI-powered karaoke web application with Vietnamese lyrics auto-correction.

## Features

- 🎵 **YouTube Integration**: Process YouTube videos directly
- 🎤 **AI Vocal Removal**: Professional-grade vocal isolation
- 📝 **Vietnamese Lyrics Correction**: Automatic correction for Vietnamese songs
- 🎬 **Real-time Sync**: Perfect lyrics synchronization
- 🎨 **Modern UI**: Beautiful, responsive interface with animations
- 📱 **Multi-format Support**: YouTube, MP3, MP4, and more

## Tech Stack

- **Frontend**: Next.js 14, React 18, TypeScript
- **UI**: Tailwind CSS, Framer Motion, Heroicons
- **Audio**: WaveSurfer.js for waveform visualization
- **State**: Zustand for state management
- **Notifications**: React Hot Toast

## Getting Started

1. Install dependencies:
```bash
cd aikara-web-app
npm install
```

2. Run the development server:
```bash
npm run dev
```

3. Open [http://localhost:3003](http://localhost:3003)

## API Integration

The app integrates with:
- **AiKara Karaoke Integration API** (Port 3002): Vietnamese lyrics correction
- **Karaoke Processing Backend**: Audio/video processing

## Project Structure

```
src/
├── app/
│   ├── api/          # API routes
│   ├── globals.css   # Global styles
│   ├── layout.tsx    # Root layout
│   └── page.tsx      # Home page
└── components/
    ├── URLInput.tsx         # URL input component
    ├── ProcessingStatus.tsx # Processing animation
    ├── KaraokePlayer.tsx    # Karaoke player
    └── FeatureCard.tsx      # Feature cards
```

## Environment Variables

Create a `.env.local` file:

```
NEXT_PUBLIC_API_URL=http://localhost:3002
NEXT_PUBLIC_PROCESSING_API=http://localhost:3001
```

## Development

- Modern, responsive design
- TypeScript for type safety
- ESLint for code quality
- Tailwind for styling
- Framer Motion for animations

## Production

Build for production:

```bash
npm run build
npm start
```

## License

MIT
