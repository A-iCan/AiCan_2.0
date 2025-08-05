# Repository Organization Strategy for AiCan Ecosystem

## Current Structure Analysis

```
AiCan_2.0/
├── aikara-web-app/      # Karaoke application (Next.js)
├── aican/               # Core agent framework
│   ├── agents/          # Various agent implementations
│   ├── workflows/       # Workflow systems
│   └── monitoring/      # Observability
└── [various utilities and configs]
```

## Recommended Architecture: Monorepo with Modular Structure

### Option 1: **Monorepo (RECOMMENDED)** ✅

Keep everything in one repository with clear module boundaries:

```
AiCan/                           # Main repository
├── .git/                        # Single git repository
├── apps/                        # All applications
│   ├── aikara-web/             # Karaoke web app
│   ├── agent-dashboard/        # Agent monitoring dashboard
│   └── api-gateway/            # Central API gateway
├── packages/                    # Shared packages
│   ├── aican-core/             # Core agent framework
│   ├── aican-agents/           # Agent implementations
│   ├── aican-workflows/        # Workflow engine
│   ├── shared-ui/              # Shared UI components
│   └── utils/                  # Shared utilities
├── services/                    # Microservices
│   ├── auth/                   # Authentication service
│   ├── notification/           # Notification service
│   └── storage/                # Storage service
├── tools/                       # Development tools
│   ├── scripts/                # Build/deploy scripts
│   └── config/                 # Shared configs
├── docs/                        # Documentation
├── .github/                     # GitHub Actions
│   └── workflows/
│       ├── ci.yml              # Main CI/CD
│       ├── deploy-aikara.yml   # App-specific deploy
│       └── test-agents.yml     # Agent testing
├── package.json                 # Root package.json
├── lerna.json                   # Monorepo management
└── README.md
```

**Branch Strategy for Monorepo:**
```
main                    # Production-ready code
├── develop            # Integration branch
├── feature/*          # Feature branches
├── release/*          # Release preparation
├── hotfix/*           # Emergency fixes
└── experimental/*     # Experimental features
```

### Option 2: **Multi-Repo with Organization**

Create a GitHub organization with separate repositories:

```
github.com/aican-org/
├── aican-core/                 # Core framework repo
├── aikara-app/                 # Karaoke application
├── aican-agents/               # Agents collection
├── aican-workflows/            # Workflow engine
├── aican-dashboard/            # Monitoring dashboard
└── aican-deploy/               # Deployment configs
```

### Option 3: **Hybrid Approach**

Main monorepo with satellite repos for specific needs:

```
AiCan/                          # Main monorepo
├── [core system as above]
└── .gitmodules                 # Links to:
    ├── aikara-app              # Separate repo (if needed)
    └── enterprise-agents       # Private/sensitive agents
```

## Why Monorepo is Recommended

### 1. **Advantages**
- **Atomic Changes**: Update agents and apps in single commit
- **Shared Dependencies**: One node_modules, consistent versions
- **Easier Refactoring**: Move code between packages easily
- **Single CI/CD**: One pipeline for everything
- **Better Discovery**: See all code in one place
- **Simplified Testing**: Integration tests across packages

### 2. **Tooling for Monorepo**
```json
{
  "devDependencies": {
    "lerna": "^6.0.0",           // Monorepo management
    "nx": "^16.0.0",             // Build optimization
    "turborepo": "^1.10.0",      // Alternative to Lerna
    "changesets": "^2.26.0"      // Version management
  }
}
```

### 3. **Package Structure Example**
```json
// packages/aican-core/package.json
{
  "name": "@aican/core",
  "version": "1.0.0",
  "main": "dist/index.js",
  "dependencies": {
    "@aican/utils": "workspace:*"
  }
}

// apps/aikara-web/package.json
{
  "name": "@aican/aikara-web",
  "version": "2.0.0",
  "dependencies": {
    "@aican/core": "workspace:*",
    "@aican/agents": "workspace:*"
  }
}
```

## Implementation Plan

### Phase 1: Restructure Current Repository
```bash
# 1. Create new structure
mkdir -p apps packages services tools docs

# 2. Move existing code
mv aikara-web-app apps/aikara-web
mv aican packages/aican-core

# 3. Setup monorepo tooling
npm init -y
npm install -D lerna
npx lerna init
```

### Phase 2: Configure Monorepo
```json
// lerna.json
{
  "version": "independent",
  "npmClient": "npm",
  "packages": [
    "apps/*",
    "packages/*",
    "services/*"
  ],
  "command": {
    "publish": {
      "conventionalCommits": true,
      "message": "chore(release): publish"
    }
  }
}
```

### Phase 3: Setup Workflows
```yaml
# .github/workflows/ci.yml
name: CI
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-node@v3
      - run: npm ci
      - run: npx lerna run test --stream
      - run: npx lerna run build --stream
```

## Branch Strategy Details

### 1. **Main Branch Protection**
```yaml
# .github/branch-protection.yml
protection:
  - branch: main
    required_reviews: 1
    dismiss_stale_reviews: true
    require_code_owner_reviews: true
    required_status_checks:
      - "CI / test"
      - "CI / build"
```

### 2. **Feature Development Flow**
```bash
# Create feature branch
git checkout -b feature/add-voice-recognition

# Work on feature across multiple packages
cd packages/aican-agents
# ... make changes
cd ../../apps/aikara-web
# ... integrate feature

# Commit atomically
git add .
git commit -m "feat: add voice recognition to aikara"

# Push and create PR
git push origin feature/add-voice-recognition
```

### 3. **Release Process**
```bash
# 1. Create release branch
git checkout -b release/2.1.0 develop

# 2. Version packages
npx lerna version --conventional-commits

# 3. Test thoroughly
npm run test:all

# 4. Merge to main
git checkout main
git merge --no-ff release/2.1.0

# 5. Tag and deploy
git tag v2.1.0
git push origin main --tags
```

## Migration Checklist

- [ ] Backup current repository
- [ ] Create new directory structure
- [ ] Move code to appropriate locations
- [ ] Setup monorepo tooling (Lerna/Nx)
- [ ] Configure package.json files
- [ ] Update import paths
- [ ] Setup CI/CD workflows
- [ ] Configure branch protection
- [ ] Update documentation
- [ ] Team training on new structure

## Alternative: Keep Current Structure

If restructuring is too disruptive, enhance current structure:

```
AiCan_2.0/
├── apps/                    # Group applications
│   └── aikara-web-app/
├── core/                    # Group core systems
│   └── aican/
├── shared/                  # Shared code
└── deploy/                  # Deployment configs
```

## Conclusion

**Recommendation**: Adopt a monorepo structure with:
- Clear package boundaries
- Shared tooling and dependencies
- Single CI/CD pipeline
- Feature branch workflow
- Protected main branch

This provides the best balance of:
- **Maintainability**: Easy to refactor and share code
- **Scalability**: Add new packages without complexity
- **Collaboration**: Single PR can update multiple packages
- **Consistency**: Shared configs and standards

The monorepo approach with proper tooling (Lerna/Nx) will serve the AiCan ecosystem best as it grows.