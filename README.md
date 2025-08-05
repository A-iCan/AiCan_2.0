# AiCan Monorepo

AI Agent and Application Ecosystem

## Structure

```
├── apps/                    # Applications
│   └── aikara-web-app/     # Karaoke web application
├── packages/               # Shared packages
│   └── aican-core/        # Core agent framework
├── services/               # Microservices
└── tools/                  # Development tools
```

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
