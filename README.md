# AiCan Monorepo

AI Agent and Application Ecosystem

## Structure

```
├── .claude/                 # Agent-specific configurations
│   └── agents/             # Individual agent specifications
│       ├── tu/             # Tu orchestrator agent
│       ├── workflow/       # Workflow management agent
│       ├── deployment/     # Deployment automation agent
│       ├── security/       # Security analysis agent
│       └── monitoring/     # System monitoring agent
├── apps/                    # Applications
│   └── aikara-web-app/     # Karaoke web application
├── packages/               # Shared packages
│   └── aican-core/        # Core agent framework
├── services/               # Microservices
├── tools/                  # Development tools
└── aican/                  # Core agent implementations
    └── agents/             # Production agent classes
```

## Multi-Agent Architecture

AiCan 2.0 implements a sophisticated multi-agent orchestration system with specialized agents:

### 🎯 Tu Orchestrator Agent
- **Role**: Master orchestrator managing all agent coordination
- **Responsibilities**: Health monitoring, workflow triggers, error handling, escalation
- **SLA**: 99.9% uptime, <30s agent status reporting

### 🔄 Workflow Agent  
- **Role**: Complex multi-step process management
- **Responsibilities**: State management, workflow orchestration, error recovery
- **SLA**: 99.5% completion rate, audit trail for all executions

### 🚀 Deployment Agent
- **Role**: Automated CI/CD and infrastructure management  
- **Responsibilities**: Zero-downtime deployments, rollback procedures, environment management
- **SLA**: 99.9% deployment success, <5min emergency rollback

### 🛡️ Security Agent
- **Role**: Comprehensive security analysis and compliance
- **Responsibilities**: Vulnerability detection, SOLID compliance, security reporting
- **SLA**: 100% critical vulnerability detection, zero false negatives

### 📊 Monitoring Agent
- **Role**: System observability and performance analysis
- **Responsibilities**: Real-time monitoring, alerting, trend analysis, capacity planning
- **SLA**: 99.9% monitoring uptime, <1min critical issue detection

## Getting Started

```bash
# Install dependencies
npm install
npx lerna bootstrap

# Development
npm run dev

# Build all packages
npm run build

# Run tests
npm run test
```

## Development Workflow

1. Create feature branch: `git checkout -b feature/your-feature`
2. Make changes across packages
3. Test locally: `npm test`
4. Create PR to `develop` branch
5. After review, merge to `develop`
6. Release from `develop` to `main`

## Adding New Packages

```bash
# Create new package
lerna create @aican/new-package packages/

# Add dependency to another package
lerna add @aican/core --scope=@aican/new-package
```

## Versioning

We use independent versioning:

```bash
# Version packages that have changed
npm run version

# Publish to npm (if needed)
npm run publish
```
