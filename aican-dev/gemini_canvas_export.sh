#!/usr/bin/env bash
# 🎨 AiCan Fly → Gemini Canvas Rapid Prototyping Workflow
# Following Google/AWS/Microsoft best practices for AI-assisted development

set -euo pipefail

# Colors for output
BLUE='\033[0;34m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
PURPLE='\033[0;35m'
NC='\033[0m'

echo -e "${BLUE}🎨 AiCan Fly → Gemini Canvas Export Workflow${NC}"
echo "=================================================="

# Create Canvas export directory
mkdir -p canvas-exports

# Generate comprehensive AiCan Fly prototype HTML
echo -e "${YELLOW}📦 Creating Canvas-ready prototype...${NC}"

cat > canvas-exports/aican-fly-canvas.html << 'HTML_EOF'
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AiCan Fly - AI-Powered Flight Search</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <style>
        .gradient-bg { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); }
        .flight-card { transition: transform 0.2s, box-shadow 0.2s; }
        .flight-card:hover { transform: translateY(-4px); box-shadow: 0 10px 25px rgba(0,0,0,0.1); }
    </style>
</head>
<body class="bg-gray-50">
    <!-- Header -->
    <header class="gradient-bg text-white">
        <nav class="container mx-auto px-6 py-4">
            <div class="flex justify-between items-center">
                <div class="text-2xl font-bold">✈️ AiCan Fly</div>
                <div class="space-x-6">
                    <a href="#search" class="hover:text-blue-200">Search</a>
                    <a href="#features" class="hover:text-blue-200">Features</a>
                    <a href="#about" class="hover:text-blue-200">About</a>
                </div>
            </div>
        </nav>

        <!-- Hero Section -->
        <div class="container mx-auto px-6 py-16 text-center">
            <h1 class="text-5xl font-bold mb-4">AI-Powered Flight Discovery</h1>
            <p class="text-xl mb-8 max-w-2xl mx-auto">Find the perfect flights with intelligent search, virtual interlining, and real-time optimization.</p>
            <button class="bg-white text-purple-600 px-8 py-3 rounded-lg font-semibold hover:bg-gray-100 transition">Start Searching</button>
        </div>
    </header>

    <!-- Search Section -->
    <section id="search" class="py-16">
        <div class="container mx-auto px-6">
            <div class="max-w-4xl mx-auto bg-white rounded-xl shadow-lg p-8">
                <h2 class="text-3xl font-bold text-center mb-8">Intelligent Flight Search</h2>

                <!-- Dual-Mode Toggle -->
                <div class="flex justify-center mb-8">
                    <div class="bg-gray-100 p-1 rounded-lg">
                        <button class="px-6 py-2 rounded-md bg-purple-600 text-white">Departure Time</button>
                        <button class="px-6 py-2 rounded-md text-gray-600 hover:text-purple-600">Arrival Time</button>
                    </div>
                </div>

                <!-- Search Form -->
                <div class="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
                    <div>
                        <label class="block text-sm font-medium mb-2">From</label>
                        <input type="text" placeholder="SFO" class="w-full p-3 border rounded-lg focus:ring-2 focus:ring-purple-500">
                    </div>
                    <div>
                        <label class="block text-sm font-medium mb-2">To</label>
                        <input type="text" placeholder="LAX" class="w-full p-3 border rounded-lg focus:ring-2 focus:ring-purple-500">
                    </div>
                    <div>
                        <label class="block text-sm font-medium mb-2">Depart</label>
                        <input type="date" class="w-full p-3 border rounded-lg focus:ring-2 focus:ring-purple-500">
                    </div>
                    <div>
                        <label class="block text-sm font-medium mb-2">Return</label>
                        <input type="date" class="w-full p-3 border rounded-lg focus:ring-2 focus:ring-purple-500">
                    </div>
                </div>

                <button class="w-full bg-purple-600 text-white py-3 rounded-lg font-semibold hover:bg-purple-700 transition">
                    🔍 Search Flights with AI
                </button>
            </div>
        </div>
    </section>

    <!-- Features Section -->
    <section id="features" class="py-16 bg-gray-100">
        <div class="container mx-auto px-6">
            <h2 class="text-3xl font-bold text-center mb-12">AI-Powered Features</h2>

            <div class="grid grid-cols-1 md:grid-cols-3 gap-8">
                <!-- Virtual Interlining -->
                <div class="bg-white p-6 rounded-xl shadow-md flight-card">
                    <div class="text-3xl mb-4">🔗</div>
                    <h3 class="text-xl font-semibold mb-3">Virtual Interlining</h3>
                    <p class="text-gray-600">Combine separate airlines for optimal routes and savings with AI-powered connection analysis.</p>
                </div>

                <!-- Smart Scheduling -->
                <div class="bg-white p-6 rounded-xl shadow-md flight-card">
                    <div class="text-3xl mb-4">🧠</div>
                    <h3 class="text-xl font-semibold mb-3">Smart Scheduling</h3>
                    <p class="text-gray-600">Search by arrival time or departure time with intelligent buffer management.</p>
                </div>

                <!-- Real-time Optimization -->
                <div class="bg-white p-6 rounded-xl shadow-md flight-card">
                    <div class="text-3xl mb-4">⚡</div>
                    <h3 class="text-xl font-semibold mb-3">Real-time Optimization</h3>
                    <p class="text-gray-600">ML-powered price tracking and route optimization for best deals.</p>
                </div>
            </div>
        </div>
    </section>

    <!-- Sample Results -->
    <section class="py-16">
        <div class="container mx-auto px-6">
            <h2 class="text-3xl font-bold text-center mb-12">Flight Results</h2>

            <div class="max-w-4xl mx-auto space-y-4">
                <!-- Flight Result Card 1 -->
                <div class="bg-white p-6 rounded-xl shadow-md border-l-4 border-green-500">
                    <div class="flex justify-between items-start">
                        <div class="flex-1">
                            <div class="flex items-center space-x-4 mb-3">
                                <div class="text-lg font-semibold">SFO → LAX</div>
                                <div class="bg-green-100 text-green-800 px-2 py-1 rounded text-sm">Best Price</div>
                            </div>
                            <div class="text-gray-600 mb-2">United Airlines UA 1234 • Boeing 737</div>
                            <div class="text-sm text-gray-500">Depart: 8:00 AM • Arrive: 9:30 AM • 1h 30m</div>
                        </div>
                        <div class="text-right">
                            <div class="text-2xl font-bold text-green-600">$189</div>
                            <button class="mt-2 bg-purple-600 text-white px-4 py-2 rounded hover:bg-purple-700">Select</button>
                        </div>
                    </div>
                </div>

                <!-- Flight Result Card 2 -->
                <div class="bg-white p-6 rounded-xl shadow-md border-l-4 border-blue-500">
                    <div class="flex justify-between items-start">
                        <div class="flex-1">
                            <div class="flex items-center space-x-4 mb-3">
                                <div class="text-lg font-semibold">SFO → LAX</div>
                                <div class="bg-blue-100 text-blue-800 px-2 py-1 rounded text-sm">Virtual Interline</div>
                            </div>
                            <div class="text-gray-600 mb-2">Southwest WN 5678 • Airbus A320</div>
                            <div class="text-sm text-gray-500">Depart: 10:15 AM • Arrive: 11:45 AM • 1h 30m</div>
                        </div>
                        <div class="text-right">
                            <div class="text-2xl font-bold text-blue-600">$156</div>
                            <button class="mt-2 bg-purple-600 text-white px-4 py-2 rounded hover:bg-purple-700">Select</button>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </section>

    <!-- Footer -->
    <footer class="gradient-bg text-white py-12">
        <div class="container mx-auto px-6 text-center">
            <div class="text-2xl font-bold mb-4">✈️ AiCan Fly</div>
            <p class="mb-4">AI-powered flight search with enterprise-grade reliability</p>
            <div class="space-x-6">
                <a href="#" class="hover:text-blue-200">Privacy</a>
                <a href="#" class="hover:text-blue-200">Terms</a>
                <a href="#" class="hover:text-blue-200">Support</a>
            </div>
        </div>
    </footer>
</body>
</html>
HTML_EOF

# Create component-based React export for Ultra AI Studio
echo -e "${YELLOW}⚛️ Creating React component structure...${NC}"

cat > canvas-exports/aican-fly-components.jsx << 'JSX_EOF'
// AiCan Fly React Components - Ready for Ultra AI Studio
import React, { useState } from 'react';

// Main App Component
const AiCanFlyApp = () => {
  const [searchMode, setSearchMode] = useState('departure');
  const [searchData, setSearchData] = useState({
    from: '',
    to: '',
    departDate: '',
    returnDate: ''
  });

  return (
    <div className="min-h-screen bg-gray-50">
      <Header />
      <HeroSection />
      <SearchSection searchMode={searchMode} setSearchMode={setSearchMode} />
      <FeaturesSection />
      <ResultsSection />
      <Footer />
    </div>
  );
};

// Header Component
const Header = () => (
  <header className="bg-gradient-to-r from-purple-600 to-purple-800 text-white">
    <nav className="container mx-auto px-6 py-4">
      <div className="flex justify-between items-center">
        <div className="text-2xl font-bold">✈️ AiCan Fly</div>
        <div className="space-x-6">
          <a href="#search" className="hover:text-purple-200">Search</a>
          <a href="#features" className="hover:text-purple-200">Features</a>
          <a href="#about" className="hover:text-purple-200">About</a>
        </div>
      </div>
    </nav>
  </header>
);

// Hero Section Component
const HeroSection = () => (
  <section className="bg-gradient-to-r from-purple-600 to-purple-800 text-white py-16">
    <div className="container mx-auto px-6 text-center">
      <h1 className="text-5xl font-bold mb-4">AI-Powered Flight Discovery</h1>
      <p className="text-xl mb-8 max-w-2xl mx-auto">
        Find the perfect flights with intelligent search, virtual interlining, and real-time optimization.
      </p>
      <button className="bg-white text-purple-600 px-8 py-3 rounded-lg font-semibold hover:bg-gray-100 transition">
        Start Searching
      </button>
    </div>
  </section>
);

// Search Section Component
const SearchSection = ({ searchMode, setSearchMode }) => (
  <section className="py-16">
    <div className="container mx-auto px-6">
      <div className="max-w-4xl mx-auto bg-white rounded-xl shadow-lg p-8">
        <h2 className="text-3xl font-bold text-center mb-8">Intelligent Flight Search</h2>

        {/* Mode Toggle */}
        <div className="flex justify-center mb-8">
          <div className="bg-gray-100 p-1 rounded-lg">
            <button
              className={`px-6 py-2 rounded-md ${searchMode === 'departure' ? 'bg-purple-600 text-white' : 'text-gray-600'}`}
              onClick={() => setSearchMode('departure')}
            >
              Departure Time
            </button>
            <button
              className={`px-6 py-2 rounded-md ${searchMode === 'arrival' ? 'bg-purple-600 text-white' : 'text-gray-600'}`}
              onClick={() => setSearchMode('arrival')}
            >
              Arrival Time
            </button>
          </div>
        </div>

        <SearchForm mode={searchMode} />
      </div>
    </div>
  </section>
);

// Search Form Component
const SearchForm = ({ mode }) => (
  <div>
    <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
      <InputField label="From" placeholder="SFO" />
      <InputField label="To" placeholder="LAX" />
      <InputField label={mode === 'departure' ? 'Depart' : 'Arrive By'} type="date" />
      <InputField label="Return" type="date" />
    </div>

    <button className="w-full bg-purple-600 text-white py-3 rounded-lg font-semibold hover:bg-purple-700 transition">
      🔍 Search Flights with AI
    </button>
  </div>
);

// Input Field Component
const InputField = ({ label, type = 'text', placeholder }) => (
  <div>
    <label className="block text-sm font-medium mb-2">{label}</label>
    <input
      type={type}
      placeholder={placeholder}
      className="w-full p-3 border rounded-lg focus:ring-2 focus:ring-purple-500"
    />
  </div>
);

export default AiCanFlyApp;
JSX_EOF

# Create Canvas import instructions
echo -e "${YELLOW}📋 Creating Canvas import instructions...${NC}"

cat > canvas-exports/CANVAS_IMPORT_GUIDE.md << 'MD_EOF'
# 🎨 AiCan Fly → Gemini Canvas Integration Guide

## Quick Import Workflow

### Option 1: HTML Prototype (Immediate Preview)
1. **Open Gemini Canvas**: Navigate to [gemini.google.com](https://gemini.google.com) and select Canvas
2. **Import HTML**: Drag & drop `aican-fly-canvas.html` or paste the content
3. **AI Prompt**: Use this prompt:
   ```
   Convert this AiCan Fly HTML into a modern React/Next.js prototype with:
   - Tailwind CSS styling
   - Interactive search toggles (departure/arrival modes)
   - Responsive design for mobile/desktop
   - Component-based architecture
   - Live preview functionality
   ```

### Option 2: React Components (Ultra AI Studio)
1. **Import Components**: Use `aican-fly-components.jsx` as base
2. **AI Enhancement Prompt**:
   ```
   Enhance this React flight search app with:
   - AI-powered search suggestions
   - Real-time price tracking
   - Virtual interlining logic
   - Progressive Web App features
   - Deployment pipeline integration
   ```

## Canvas Optimization Prompts

### For Visual Design Iteration:
```
"Modernize the UI with glassmorphism effects, micro-interactions, and 2024 design trends while maintaining accessibility"
```

### For Feature Enhancement:
```
"Add flight comparison tables, fare alerts, and booking flow with Stripe integration"
```

### For Mobile Experience:
```
"Optimize for mobile-first with swipe gestures, bottom sheet modals, and touch-friendly interfaces"
```

## Export & Deployment Options

### From Canvas to Production:
1. **Export Code**: Download React/HTML from Canvas
2. **Integration**: Merge with existing AiCan Dev monorepo
3. **CI/CD**: Deploy via Vercel/Netlify with automatic builds
4. **Monitoring**: Integrate with existing PM2/Synergy monitoring

### Canvas → Ultra AI Studio Pipeline:
1. **Prototype in Canvas**: Rapid visual iteration
2. **Export Components**: React/TypeScript structure
3. **Studio Integration**: Advanced AI features and backend
4. **Production Deployment**: Enterprise-grade hosting

## Advanced Integration Patterns

### Canvas + Monorepo Integration:
```bash
# Auto-sync Canvas exports to monorepo
./scripts/sync-canvas-exports.sh
```

### AI-Assisted Feature Development:
```bash
# Generate new features from Canvas prototypes
./scripts/canvas-to-feature.sh --component SearchForm --ai-enhance
```
MD_EOF

# Create sync script for monorepo integration
echo -e "${YELLOW}🔄 Creating Canvas-to-monorepo sync script...${NC}"

cat > canvas-exports/sync-canvas-exports.sh << 'SYNC_EOF'
#!/usr/bin/env bash
# Sync Canvas exports to AiCan Dev monorepo

CANVAS_DIR="canvas-exports"
TARGET_DIR="apps/aican-fly-canvas"

echo "🔄 Syncing Canvas exports to monorepo..."

# Create target directory
mkdir -p "$TARGET_DIR/src/components"
mkdir -p "$TARGET_DIR/public"

# Copy components
cp "$CANVAS_DIR/aican-fly-components.jsx" "$TARGET_DIR/src/components/"
cp "$CANVAS_DIR/aican-fly-canvas.html" "$TARGET_DIR/public/"

# Generate package.json for Canvas app
cat > "$TARGET_DIR/package.json" << 'PKG_EOF'
{
  "name": "aican-fly-canvas-prototype",
  "version": "0.1.0",
  "private": true,
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "next": "13.4.0",
    "@tailwindcss/typography": "^0.5.9"
  },
  "scripts": {
    "dev": "next dev",
    "build": "next build",
    "start": "next start",
    "export": "next export"
  }
}
PKG_EOF

echo "✅ Canvas prototype synced to $TARGET_DIR"
echo "Next: cd $TARGET_DIR && npm install && npm run dev"
SYNC_EOF

chmod +x canvas-exports/sync-canvas-exports.sh

# Summary output
echo
echo -e "${GREEN}✅ Gemini Canvas Export Package Created!${NC}"
echo
echo -e "${PURPLE}📦 Files Created:${NC}"
echo "  📄 aican-fly-canvas.html      - Complete HTML prototype"
echo "  ⚛️ aican-fly-components.jsx   - React component structure"
echo "  📋 CANVAS_IMPORT_GUIDE.md     - Import & integration guide"
echo "  🔄 sync-canvas-exports.sh     - Monorepo sync script"
echo
echo -e "${BLUE}🎯 Next Steps:${NC}"
echo "  1. Open gemini.google.com (Canvas)"
echo "  2. Upload canvas-exports/aican-fly-canvas.html"
echo "  3. Use AI prompts from CANVAS_IMPORT_GUIDE.md"
echo "  4. Export enhanced prototype"
echo "  5. Run ./canvas-exports/sync-canvas-exports.sh"
echo
echo -e "${YELLOW}🚀 Canvas Integration Ready!${NC}"
