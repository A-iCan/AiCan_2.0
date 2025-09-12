# AiCan Enterprise AI Development Platform

## Monorepo Structure

### Platform (`/platform/`)
Core platform components and shared services:

- **`core/`** - Autonomous orchestrator and core systems
- **`agents/`** - Autonomous AI agents (code-quality-researcher, workflow-manager, etc.)
- **`services/`** - Platform services (observability, MLOps governance)
- **`shared/`** - Shared interfaces, protocols, and utilities

### Apps (`/apps/`)
Individual applications and user-facing services:

- **`aicanfly/`** - Flight booking and search application
- **`aican_studio/`** - AI development studio and canvas
- **`notion_agent/`** - Notion integration and automation

### Infrastructure (`/infrastructure/`)
DevOps, deployment, and infrastructure configuration:

- **`docker/`** - Container definitions and compose files
- **`cicd/`** - CI/CD pipelines and deployment scripts
- **`monitoring/`** - Observability and monitoring stack

### Tools (`/tools/`)
Development tools and utilities:

- **`repo_flattener/`** - Repository flattening for AI context
- **`development/`** - CLI tools and automation scripts

## Getting Started

### Prerequisites
- Python 3.11+
- Node.js 18+
- Docker & Docker Compose

### Quick Start
```bash
# Install dependencies
npm install
pip install -r platform/requirements.txt

# Start autonomous agents
npm run start:agents

# Start observability stack
npm run start:observability

# Flatten repository for AI context
npm run flatten:repo
```

### Development Workflow

1. **Platform Development**: Core functionality in `/platform/`
2. **App Development**: User-facing features in `/apps/`
3. **Infrastructure Changes**: DevOps updates in `/infrastructure/`
4. **Tool Development**: Utilities and automation in `/tools/`

## Architecture Principles

- **Separation of Concerns**: Platform vs Apps vs Infrastructure
- **Shared Libraries**: Common functionality in `/platform/shared/`
- **AI-First Design**: Repository flattening for LLM context
- **Enterprise-Grade**: Observability, monitoring, and governance

## Autonomous Operation

The platform operates autonomously with 5 core agents:
- code-quality-researcher (SOLID compliance)
- workflow-manager (process optimization)
- general-purpose (Tu Agent proxy)
- email-triage-assessor (communication management)
- notion-integration (workspace automation)

## Contributing

Follow the monorepo structure and ensure all code adheres to SOLID principles.
Use the autonomous agents for code review and quality assurance.
# Pre-commit setup completed
