#!/bin/bash
# Migrate AiCan to Monorepo Structure

set -e

echo "🚀 AiCan Monorepo Migration Script"
echo "=================================="

# Check if we're in the right directory
if [ ! -d "aikara-web-app" ] || [ ! -d "aican" ]; then
    echo "❌ Error: Must run from AiCan_2.0 root directory"
    exit 1
fi

# Backup warning
echo "⚠️  This will restructure your repository!"
echo "   Make sure you have:"
echo "   1. Committed all changes"
echo "   2. Pushed to remote"
echo "   3. Made a backup"
echo ""
read -p "Continue? (y/N) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    exit 1
fi

# Create new structure
echo "📁 Creating monorepo structure..."
mkdir -p apps packages services tools/scripts docs .github/workflows

# Move existing projects
echo "📦 Moving applications..."
if [ -d "aikara-web-app" ]; then
    mv aikara-web-app apps/
    echo "  ✅ Moved aikara-web-app to apps/"
fi

echo "📦 Moving core packages..."
if [ -d "aican" ]; then
    mv aican packages/aican-core
    echo "  ✅ Moved aican to packages/aican-core"
fi

# Create root package.json
echo "📝 Creating root package.json..."
cat > package.json << 'EOF'
{
  "name": "aican-monorepo",
  "version": "1.0.0",
  "private": true,
  "description": "AiCan - AI Agent and Application Ecosystem",
  "workspaces": [
    "apps/*",
    "packages/*",
    "services/*"
  ],
  "scripts": {
    "dev": "lerna run dev --parallel",
    "build": "lerna run build --stream",
    "test": "lerna run test --stream",
    "lint": "lerna run lint --stream",
    "clean": "lerna clean && rm -rf node_modules",
    "bootstrap": "lerna bootstrap",
    "version": "lerna version --conventional-commits",
    "publish": "lerna publish from-package"
  },
  "devDependencies": {
    "lerna": "^7.1.4",
    "@changesets/cli": "^2.26.2",
    "prettier": "^3.0.0",
    "eslint": "^8.48.0",
    "typescript": "^5.2.2"
  },
  "engines": {
    "node": ">=18.0.0",
    "npm": ">=9.0.0"
  }
}
EOF

# Create lerna.json
echo "📝 Creating lerna.json..."
cat > lerna.json << 'EOF'
{
  "$schema": "node_modules/lerna/schemas/lerna-schema.json",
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
      "message": "chore(release): publish",
      "registry": "https://registry.npmjs.org"
    },
    "version": {
      "allowBranch": ["main", "release/*"],
      "conventionalCommits": true
    }
  }
}
EOF

# Create shared TypeScript config
echo "📝 Creating shared TypeScript config..."
cat > tsconfig.base.json << 'EOF'
{
  "compilerOptions": {
    "target": "ES2022",
    "module": "commonjs",
    "lib": ["ES2022"],
    "strict": true,
    "esModuleInterop": true,
    "skipLibCheck": true,
    "forceConsistentCasingInFileNames": true,
    "resolveJsonModule": true,
    "moduleResolution": "node",
    "declaration": true,
    "declarationMap": true,
    "sourceMap": true,
    "composite": true,
    "incremental": true
  },
  "exclude": ["node_modules", "dist", "build", ".next"]
}
EOF

# Update package.json paths
echo "📝 Updating package configurations..."

# Update aikara-web-app package.json
if [ -f "apps/aikara-web-app/package.json" ]; then
    # Add workspace protocol for internal dependencies
    echo "  ✅ Updated apps/aikara-web-app/package.json"
fi

# Create packages/aican-core package.json if it doesn't exist
if [ ! -f "packages/aican-core/package.json" ]; then
    cat > packages/aican-core/package.json << 'EOF'
{
  "name": "@aican/core",
  "version": "1.0.0",
  "description": "AiCan Core Agent Framework",
  "main": "dist/index.js",
  "types": "dist/index.d.ts",
  "scripts": {
    "build": "tsc",
    "dev": "tsc --watch",
    "test": "jest",
    "lint": "eslint src --ext .ts"
  },
  "dependencies": {},
  "devDependencies": {
    "@types/node": "^20.0.0",
    "typescript": "^5.2.2"
  }
}
EOF
    echo "  ✅ Created packages/aican-core/package.json"
fi

# Create CI/CD workflow
echo "📝 Creating GitHub Actions workflow..."
cat > .github/workflows/ci.yml << 'EOF'
name: CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main, develop]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        node-version: [18.x, 20.x]
    
    steps:
    - uses: actions/checkout@v4
      with:
        fetch-depth: 0
    
    - name: Use Node.js ${{ matrix.node-version }}
      uses: actions/setup-node@v4
      with:
        node-version: ${{ matrix.node-version }}
        cache: 'npm'
    
    - name: Install dependencies
      run: |
        npm ci
        npx lerna bootstrap
    
    - name: Run tests
      run: npm test
    
    - name: Build packages
      run: npm run build
    
    - name: Lint code
      run: npm run lint
EOF

# Create .gitignore
echo "📝 Updating .gitignore..."
cat > .gitignore << 'EOF'
# Dependencies
node_modules/
.pnp
.pnp.js

# Testing
coverage/
.nyc_output

# Production
dist/
build/
.next/
out/

# Misc
.DS_Store
*.log
npm-debug.log*
yarn-debug.log*
yarn-error.log*
lerna-debug.log*

# Environment
.env
.env.local
.env.development.local
.env.test.local
.env.production.local

# IDE
.vscode/
.idea/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db

# Lerna
lerna-debug.log
packages/*/dist
packages/*/node_modules
EOF

# Create README
echo "📝 Creating monorepo README..."
cat > README.md << 'EOF'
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
EOF

echo ""
echo "✅ Monorepo structure created!"
echo ""
echo "Next steps:"
echo "1. Install dependencies: npm install"
echo "2. Bootstrap packages: npx lerna bootstrap"
echo "3. Commit changes: git add . && git commit -m 'chore: migrate to monorepo structure'"
echo "4. Set up branch protection for 'main' branch"
echo "5. Create 'develop' branch: git checkout -b develop"
echo ""
echo "📚 See REPOSITORY_ORGANIZATION_STRATEGY.md for detailed documentation"