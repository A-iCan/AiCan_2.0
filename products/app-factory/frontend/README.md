# AiCan Fly - 24-Hour AI App Factory

Build and deploy production-ready AI-powered applications in 24 hours using orchestrated agent workflows.

## 🚀 Quick Start

```bash
# Install dependencies
npm install

# Start development server
npm run dev

# Build for production
npm run build

# Start production server
npm start
```

## 🎯 Features

- **24-Hour Sprint Tracking** - Real-time countdown timer for 24-hour app development sprints
- **5-Phase Development Pipeline** - Capture → Enrich → Research → Build → Deploy
- **Tu Orchestration** - Central AI agent orchestrator managing the entire workflow
- **Notion Integration** - Sync project data with Notion workspace
- **Real-time Metrics** - Live performance and productivity tracking
- **Project Management** - Multi-project dashboard with phase tracking

## 🏗️ Architecture

### Core Components
- `SprintDashboard` - 24-hour timer and phase visualization
- `PhaseTracker` - Monitor progress through development phases
- `ProjectList` - Manage multiple concurrent projects
- `NotionSync` - Bidirectional Notion synchronization
- `MetricsPanel` - Real-time performance metrics

### API Endpoints
- `/api/projects` - Project CRUD operations
- `/api/sprints` - Sprint management (start/pause/stop)
- `/api/phases` - Phase execution and tracking
- `/api/notion/sync` - Notion synchronization
- `/api/tu/orchestrate` - Tu agent orchestration

## 🔧 Configuration

Copy `.env.example` to `.env.local` and configure:

```bash
NOTION_API_KEY=your_notion_api_key
NOTION_DATABASE_ID=your_database_id
TU_ORCHESTRATOR_URL=http://localhost:8000
```

## 🧪 Testing

Run the comprehensive 88-test suite:

```bash
python3 test_88_aican_fly.py
```

## 🚀 Deployment

Deploy to Vercel:

```bash
npm run build
vercel --prod
```

## 🏛️ SOLID Principles

This codebase strictly adheres to SOLID principles:
- **S**ingle Responsibility: Each component has one clear purpose
- **O**pen/Closed: Components are open for extension, closed for modification
- **L**iskov Substitution: Interfaces are properly implemented
- **I**nterface Segregation: Clean, focused interfaces
- **D**ependency Inversion: Depends on abstractions, not concretions

## 📊 Development Phases

1. **Capture** (2h) - Gather requirements and user stories
2. **Enrich** (4h) - Generate content, assets, and design
3. **Research** (4h) - Technical validation and architecture planning
4. **Build** (10h) - Implementation and feature development
5. **Deploy** (4h) - Production deployment and monitoring

## 🤖 Tu Orchestration

All development phases are orchestrated by the Tu agent system, ensuring:
- Automated workflow progression
- Human-in-the-loop approval gates
- Error handling and recovery
- Resource optimization

## 📈 Metrics Tracking

Real-time tracking of:
- Development velocity (lines/hour)
- Test coverage percentage
- Deployment frequency
- System health status
- Active agent count

## 🔗 Integrations

- **Notion** - Project documentation and task management
- **n8n** - Workflow automation and webhooks
- **Tu Agent** - Central orchestration and approval chains
- **Vercel** - Deployment and hosting

## 🛠️ Tech Stack

- **Framework**: Next.js 14 with App Router
- **Language**: TypeScript
- **Styling**: Tailwind CSS
- **State Management**: Zustand
- **Icons**: Lucide React
- **API**: Next.js API Routes
- **Database**: File-based JSON (production: PostgreSQL)

## 📝 License

MIT License - Build amazing AI apps in 24 hours!
