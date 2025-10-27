# Repository Restructuring - Implementation Guide

**Companion to:** REPOSITORY_RESTRUCTURING_REPORT.md  
**Status:** Ready for Implementation  
**Estimated Time:** 5 weeks (1 week per phase)  
**Risk Level:** Medium (with mitigation strategies included)

---

## Quick Start

### Prerequisites

Before starting, ensure you have:
- [ ] Full backup of repository (create backup branch)
- [ ] All team members notified of upcoming changes
- [ ] CI/CD pipeline status documented
- [ ] All pending PRs merged or documented
- [ ] Write access to repository
- [ ] Python 3.10+, Git 2.30+, Make installed

### Safety First - Create Backup

```bash
# Create backup branch
git checkout -b backup/pre-restructuring-$(date +%Y%m%d)
git push origin backup/pre-restructuring-$(date +%Y%m%d)

# Create working branch
git checkout -b restructure/phase1-cleanup
```

---

## Phase 1: Critical Cleanup (Week 1)

**Goal:** Remove 84% of files, fix critical errors, reduce repo size from 455MB to ~8MB

### Day 1-2: Archive Management

#### Option A: Move to Separate Repository (Recommended)

```bash
#!/bin/bash
# scripts/migration/move_archives.sh

echo "📦 Creating separate archive repository..."

# Create new archive repo (do this on GitHub first)
cd ..
git clone https://github.com/teano-uTTu-9788/AiCan_Archives.git
cd AiCan_Archives

# Move archives with history
cd ../AiCan_2.0
git log --pretty=email --patch-with-stat --reverse -- DevAge/archive > ../archive.patch
cd ../AiCan_Archives
git am < ../archive.patch

# Back to main repo
cd ../AiCan_2.0
git rm -r DevAge/archive
git commit -m "chore: move archives to separate repository

Archives moved to: https://github.com/teano-uTTu-9788/AiCan_Archives

- Reduces repo size by 447MB (94%)
- Removes 98,472 files
- Maintains git history in archive repo
- Improves clone time from ~5min to ~30sec"

git push origin restructure/phase1-cleanup
```

#### Option B: Use .gitignore and Clean (Faster, loses history)

```bash
#!/bin/bash
# scripts/migration/cleanup_archives_simple.sh

echo "🧹 Cleaning archives (WARNING: This will lose archive history)..."

# Add to .gitignore
cat >> .gitignore << 'EOF'

# Archives (moved to separate repo or cleaned)
DevAge/archive/
data/amnu/**/*.json
*.db
*.sqlite
*.sqlite3
episodic_memory.db
aican_state.db
tasks.db
EOF

# Remove from git tracking
git rm -r --cached DevAge/archive/ data/amnu/
git rm --cached *.db *.sqlite *.sqlite3

# Commit
git commit -m "chore: clean up archives and data files

- Added archive directories to .gitignore
- Removed tracked archive files (98,472 files)
- Removed generated data files
- Reduces repository size by ~447MB"

# Clean up actual files (optional - be careful!)
read -p "Remove archive files from filesystem? (y/N) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    rm -rf DevAge/archive/
    rm -rf data/amnu/*.json
    echo "✅ Archive files removed from filesystem"
fi

git push origin restructure/phase1-cleanup
```

### Day 2-3: Fix Workflow Errors

```bash
#!/bin/bash
# scripts/migration/fix_workflows.sh

echo "🔧 Fixing GitHub Actions workflow errors..."

# Fix 1: aivitals-daily-podcast-automation.yml
# Line 255 - YAML alias issue
# (Manual fix required - open file and correct YAML syntax)

# Fix 2: gated_deploy_ecrm.yml  
# Line 40 - Mapping value issue
# (Manual fix required - open file and correct YAML syntax)

echo "⚠️  Please manually fix these workflow files:"
echo "  1. .github/workflows/aivitals-daily-podcast-automation.yml:255"
echo "  2. .github/workflows/gated_deploy_ecrm.yml:40"
echo ""
echo "Common issues:"
echo "  - Check for proper indentation"
echo "  - Validate YAML syntax: yamllint .github/workflows/*.yml"
echo "  - Test locally: act -n (requires nektos/act)"
```

**Manual Fix Required:**

```yaml
# Before (gated_deploy_ecrm.yml:40)
  environment: ${{ inputs.env }} name: Deploy

# After
  environment: ${{ inputs.env }}
  name: Deploy
```

### Day 3-4: Update .gitignore Comprehensively

```bash
#!/bin/bash
# scripts/migration/update_gitignore.sh

cat > .gitignore << 'EOF'
# === Python ===
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg
MANIFEST

# === Virtual Environments ===
venv/
env/
ENV/
.venv
.venv*/

# === IDEs ===
.vscode/
.idea/
*.swp
*.swo
*~
.DS_Store
Thumbs.db

# === Testing ===
.pytest_cache/
.coverage
.coverage.*
htmlcov/
.tox/
.hypothesis/
*.cover

# === Build artifacts ===
dist/
build/
*.egg-info/

# === Logs ===
*.log
logs/
*.log.*

# === Databases ===
*.db
*.sqlite
*.sqlite3
episodic_memory.db
aican_state.db
tasks.db

# === Environment ===
.env
.env.*
!.env.example

# === Archives (moved to separate repo) ===
DevAge/archive/
backup/

# === Generated/Cache ===
.cache/
.artifacts/
reports/
openai_cache/
openai_outputs/
openai_test_outputs/
test_results/
.mypy_cache/
.ruff_cache/

# === Data ===
data/amnu/**/*.json
data/*.db
*.wav
*.mp3
*.mp4

# === Screenshots/Media ===
screenshots/*.png
screenshots/*.jpg
infographics/*.png

# === Large files (use Git LFS if needed) ===
*.zip
*.tar.gz
*.tgz

# === Node.js (for TypeScript/JS projects) ===
node_modules/
package-lock.json
npm-debug.log*
yarn-debug.log*
yarn-error.log*

# === Terraform ===
.terraform/
*.tfstate
*.tfstate.backup

# === Docker ===
docker-compose.override.yml

# === OS ===
.DS_Store
.DS_Store?
._*
.Spotlight-V100
.Trashes
ehthumbs.db
Thumbs.db
EOF

echo "✅ Updated .gitignore with comprehensive patterns"
git add .gitignore
git commit -m "chore: comprehensive .gitignore update

- Added Python, Node.js, IDE patterns
- Excluded archives and generated files
- Excluded databases and logs
- Excluded media files
- Following best practices from top AI companies"

git push origin restructure/phase1-cleanup
```

### Day 4-5: Validation & Testing

```bash
#!/bin/bash
# scripts/migration/validate_phase1.sh

echo "🔍 Validating Phase 1 changes..."

# Check repository size
echo "Repository size:"
du -sh .
echo ""

# Count files
echo "File counts:"
echo "  Total files: $(find . -type f | wc -l)"
echo "  Python files: $(find . -name '*.py' | wc -l)"
echo "  Archive files: $(find DevAge/archive -type f 2>/dev/null | wc -l || echo 0)"
echo ""

# Check .gitignore
echo "Gitignore patterns: $(grep -v '^#' .gitignore | grep -v '^$' | wc -l)"
echo ""

# Validate workflows
echo "Validating GitHub Actions workflows..."
for workflow in .github/workflows/*.yml; do
    if python -c "import yaml; yaml.safe_load(open('$workflow'))" 2>/dev/null; then
        echo "  ✅ $(basename $workflow)"
    else
        echo "  ❌ $(basename $workflow) - YAML syntax error"
    fi
done
echo ""

# Run tests
echo "Running test suite..."
if make test; then
    echo "✅ All tests passing"
else
    echo "❌ Some tests failing - review required"
fi

echo ""
echo "Phase 1 Validation Complete!"
echo ""
echo "Expected results:"
echo "  - Repository size: < 10MB"
echo "  - Total files: < 20,000"
echo "  - Archive files: 0"
echo "  - All workflows: Valid YAML"
echo "  - All tests: Passing"
```

---

## Phase 2: Structure Consolidation (Week 2)

**Goal:** Reduce root directories from 67 to 8, merge duplicate packages

### Day 1-2: Create New Structure

```bash
#!/bin/bash
# scripts/migration/create_new_structure.sh

echo "🏗️  Creating new directory structure..."

# Create new structure
mkdir -p src/aican/{agents,workflows,tools,core,providers,monitoring,utils}
mkdir -p tests/{unit,integration,e2e,performance}
mkdir -p docs/{getting-started,guides,reference,architecture,contributing}
mkdir -p scripts/{migration,deployment,development}
mkdir -p config/{environments,workflows}
mkdir -p examples/{agents,workflows,tools}

echo "✅ New structure created"

# Show new structure
tree -L 2 src/ tests/ docs/ 2>/dev/null || find src/ tests/ docs/ -type d | sort
```

### Day 2-3: Consolidate Packages

```python
#!/usr/bin/env python3
# scripts/migration/consolidate_packages.py

"""
Consolidate duplicate packages into unified src/aican/ structure
"""

import os
import shutil
from pathlib import Path

REPO_ROOT = Path("/home/runner/work/AiCan_2.0/AiCan_2.0")
SRC_DIR = REPO_ROOT / "src" / "aican"

# Mapping of old locations to new locations
CONSOLIDATION_MAP = {
    # Agents
    "aican/agents": "src/aican/agents",
    "agents": "src/aican/agents",
    "aican_production/agents": "src/aican/agents",
    
    # Workflows
    "aican/workflows": "src/aican/workflows",
    "workflows": "src/aican/workflows",
    "aican_production/workflows": "src/aican/workflows",
    
    # Tools
    "aican/tools": "src/aican/tools",
    "tools": "src/aican/tools",
    "aican_production/tools": "src/aican/tools",
    
    # Core
    "aican/core": "src/aican/core",
    "aican/orchestrator": "src/aican/core/orchestrator",
    "aican/orchestration": "src/aican/core/orchestration",
    
    # Providers
    "providers": "src/aican/providers",
    "aican/providers": "src/aican/providers",
    
    # Monitoring
    "aican/monitoring": "src/aican/monitoring",
    "observability": "src/aican/monitoring/observability",
    
    # Utils
    "aican/utils": "src/aican/utils",
}

def consolidate_package(old_path: str, new_path: str):
    """Consolidate a package from old location to new location"""
    old_dir = REPO_ROOT / old_path
    new_dir = REPO_ROOT / new_path
    
    if not old_dir.exists():
        print(f"⏭️  Skipping {old_path} (doesn't exist)")
        return
    
    print(f"📦 Consolidating {old_path} → {new_path}")
    
    # Create new directory if needed
    new_dir.parent.mkdir(parents=True, exist_ok=True)
    
    # Copy files (git will handle as move later)
    for item in old_dir.rglob("*.py"):
        if "__pycache__" in str(item):
            continue
        
        rel_path = item.relative_to(old_dir)
        new_file = new_dir / rel_path
        new_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Check for duplicates
        if new_file.exists():
            print(f"  ⚠️  Duplicate: {rel_path} (manual merge required)")
            # Save as .duplicate for manual review
            shutil.copy2(item, str(new_file) + ".duplicate")
        else:
            shutil.copy2(item, new_file)
            print(f"  ✅ Copied: {rel_path}")

def main():
    print("🚀 Starting package consolidation...")
    print()
    
    for old_path, new_path in CONSOLIDATION_MAP.items():
        consolidate_package(old_path, new_path)
    
    print()
    print("✅ Consolidation complete!")
    print()
    print("Next steps:")
    print("1. Review .duplicate files for manual merge")
    print("2. Run: git add src/")
    print("3. Run: git rm -r aican_production/ agents/ workflows/ tools/")
    print("4. Run: scripts/migration/update_imports.py")
    print("5. Run: make test")

if __name__ == "__main__":
    main()
```

### Day 3-4: Update Import Paths

```python
#!/usr/bin/env python3
# scripts/migration/update_imports.py

"""
Update import paths after package consolidation
"""

import re
from pathlib import Path

REPO_ROOT = Path("/home/runner/work/AiCan_2.0/AiCan_2.0")

# Import path mappings
IMPORT_REPLACEMENTS = {
    r'from aican_production\.': 'from aican.',
    r'from agents\.': 'from aican.agents.',
    r'from workflows\.': 'from aican.workflows.',
    r'from tools\.': 'from aican.tools.',
    r'from providers\.': 'from aican.providers.',
    r'from observability\.': 'from aican.monitoring.observability.',
    r'import aican_production\.': 'import aican.',
    r'import agents\.': 'import aican.agents.',
    r'import workflows\.': 'import aican.workflows.',
    r'import tools\.': 'import aican.tools.',
}

def update_imports_in_file(filepath: Path):
    """Update import statements in a Python file"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        original_content = content
        
        # Apply all replacements
        for pattern, replacement in IMPORT_REPLACEMENTS.items():
            content = re.sub(pattern, replacement, content)
        
        # Only write if changed
        if content != original_content:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            return True
        
    except Exception as e:
        print(f"  ❌ Error processing {filepath}: {e}")
    
    return False

def main():
    print("🔄 Updating import paths...")
    print()
    
    updated_files = []
    
    # Update all Python files
    for py_file in REPO_ROOT.rglob("*.py"):
        # Skip excluded directories
        if any(x in str(py_file) for x in ['.git', '__pycache__', 'venv', '.venv', 'node_modules']):
            continue
        
        if update_imports_in_file(py_file):
            updated_files.append(py_file)
            print(f"  ✅ Updated: {py_file.relative_to(REPO_ROOT)}")
    
    print()
    print(f"✅ Updated {len(updated_files)} files")
    print()
    print("Next steps:")
    print("1. Run: make lint")
    print("2. Run: make test")
    print("3. Fix any import errors manually")
    print("4. Run: git add . && git commit -m 'refactor: update import paths'")

if __name__ == "__main__":
    main()
```

### Day 4-5: Update Configuration

```bash
#!/bin/bash
# scripts/migration/update_config.sh

echo "⚙️  Updating configuration files..."

# Update pyproject.toml
cat > pyproject.toml << 'EOF'
[build-system]
requires = ["setuptools>=61.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "aican"
version = "0.1.0"
description = "Production-ready multi-agent orchestration system"
readme = "README.md"
requires-python = ">=3.10"
license = {text = "MIT"}
authors = [
    {name = "AiCan Team", email = "team@aican.dev"}
]
keywords = ["ai", "agents", "orchestration", "llm", "workflow"]
classifiers = [
    "Development Status :: 4 - Beta",
    "Intended Audience :: Developers",
    "License :: OSI Approved :: MIT License",
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3.10",
    "Programming Language :: Python :: 3.11",
    "Programming Language :: Python :: 3.12",
]

dependencies = [
    "pydantic>=2.7,<3.0",
    "pydantic-settings>=2.3,<3.0",
    "httpx>=0.27,<1.0",
    "tenacity>=8.2,<9.0",
    "structlog>=24.1,<25.0",
    "opentelemetry-sdk>=1.26,<2.0",
    "opentelemetry-exporter-otlp>=1.26,<2.0",
    "prometheus-client>=0.20,<1.0",
    "aiohttp>=3.8,<4.0",
    "langgraph>=0.6,<1.0",
    "openai>=1.0,<2.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.2,<9.0",
    "pytest-cov>=5.0,<6.0",
    "pytest-asyncio>=0.23,<1.0",
    "mypy>=1.10,<2.0",
    "ruff>=0.4,<1.0",
    "black>=24.4,<25.0",
    "bandit>=1.7,<2.0",
    "pip-audit>=2.7,<3.0",
    "respx>=0.21,<1.0",
    "freezegun>=1.5,<2.0",
]

[tool.setuptools.packages.find]
where = ["src"]
include = ["aican*"]

[tool.ruff]
line-length = 100
target-version = "py310"
src = ["src"]

[tool.ruff.lint]
select = ["E", "W", "F", "I", "C4", "B"]
ignore = ["E501", "B008", "C901", "B904"]

[tool.black]
line-length = 100
target-version = ["py310"]
include = '\.pyi?$'

[tool.pytest.ini_options]
minversion = "6.0"
addopts = "-ra -q --strict-markers"
testpaths = ["tests"]
pythonpath = ["src"]

[tool.mypy]
python_version = "3.10"
mypy_path = "src"
ignore_missing_imports = true

[tool.coverage.run]
source = ["src/aican"]
omit = ["*/tests/*", "*/test_*", "*/__pycache__/*"]

[tool.coverage.report]
fail_under = 80
EOF

echo "✅ pyproject.toml updated"

# Update Makefile
cat > Makefile << 'EOF'
.PHONY: install lint format typecheck test clean

install:
	pip install -U pip
	pip install -e .[dev]
	pre-commit install

lint:
	ruff check src/aican tests/

format:
	black src/aican tests/
	ruff check --fix src/aican tests/

typecheck:
	mypy src/aican

test:
	pytest tests/

test-cov:
	pytest tests/ --cov=src/aican --cov-report=html --cov-report=term

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name '*.pyc' -delete
	find . -type f -name '*.pyo' -delete
	find . -type d -name '*.egg-info' -exec rm -rf {} +
	rm -rf build/ dist/ .pytest_cache/ .coverage htmlcov/

security:
	bandit -r src/aican
	pip-audit

precommit:
	pre-commit run --all-files
EOF

echo "✅ Makefile updated"

# Update README.md with new structure
cat > README.md << 'EOF'
# AiCan – Production-Ready Multi-Agent Orchestration

A production-grade multi-agent orchestration system with enterprise infrastructure.

## Features

- **Reliable Workflows**: Retries, timeouts, checkpoints, graceful recovery
- **Agent Contracts**: Standardized interfaces with observability
- **Provider Abstraction**: Record/replay, budget enforcement, cost tracking
- **Full Observability**: Structured logging, Prometheus metrics, OpenTelemetry traces
- **Production Ready**: Comprehensive testing, CI/CD, security scanning

## Quick Start

```bash
# Install
make install

# Run tests
make test

# Start development
make format lint test
```

## Project Structure

```
AiCan_2.0/
├── src/aican/          # All source code
│   ├── agents/         # Agent implementations
│   ├── workflows/      # Workflow engine
│   ├── tools/          # Tool implementations
│   ├── core/           # Core orchestration
│   ├── providers/      # LLM providers
│   ├── monitoring/     # Observability
│   └── utils/          # Utilities
├── tests/              # All tests
│   ├── unit/           # Unit tests
│   ├── integration/    # Integration tests
│   └── e2e/            # End-to-end tests
├── docs/               # Documentation
├── scripts/            # Utility scripts
├── config/             # Configuration
└── examples/           # Usage examples
```

## Documentation

- [Getting Started](docs/getting-started/)
- [Architecture](docs/architecture/ARCHITECTURE.md)
- [API Reference](docs/reference/)
- [Contributing](docs/contributing/CONTRIBUTING.md)

## License

MIT License - see [LICENSE](LICENSE)
EOF

echo "✅ README.md updated"

git add pyproject.toml Makefile README.md
git commit -m "chore: update configuration for new structure

- Updated pyproject.toml with src/ layout
- Simplified Makefile
- Updated README.md with new structure
- Ready for Phase 2 completion"

echo "✅ Configuration update complete"
```

---

## Phase 3: Testing Improvements (Week 3)

```bash
#!/bin/bash
# scripts/migration/reorganize_tests.sh

echo "🧪 Reorganizing test structure..."

# Create new test structure
mkdir -p tests/{unit,integration,e2e,performance}/{agents,workflows,tools,core}

# Move existing tests
echo "Moving tests to new structure..."

# This requires manual review of each test file
echo "⚠️  Manual review required for test categorization"
echo ""
echo "Guidelines:"
echo "  - unit/: Fast tests, no external dependencies"
echo "  - integration/: Tests with external services (mocked)"
echo "  - e2e/: Full end-to-end tests"
echo "  - performance/: Benchmark and performance tests"
echo ""
echo "Example:"
echo "  tests/test_agent.py → tests/unit/agents/test_agent.py"
echo "  tests/test_agent_integration.py → tests/integration/agents/test_agent_integration.py"
```

---

## Phase 4: CI/CD Enhancement (Week 4)

```yaml
# .github/workflows/security-comprehensive.yml
name: Security Comprehensive Scan

on:
  push:
    branches: [main, develop]
  pull_request:
  schedule:
    - cron: '0 2 * * *'  # Daily at 2 AM

jobs:
  secrets-scan:
    name: Secrets Scanning
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      
      - name: Gitleaks Scan
        uses: gitleaks/gitleaks-action@v2
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
  
  dependency-scan:
    name: Dependency Vulnerability Scan
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.10'
      
      - name: Install dependencies
        run: |
          pip install pip-audit
      
      - name: Run pip-audit
        run: |
          pip-audit -r requirements.txt
  
  sbom-generation:
    name: Generate SBOM
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Generate SBOM
        uses: anchore/sbom-action@v0
        with:
          format: spdx-json
          artifact-name: sbom.spdx.json
      
      - name: Upload SBOM
        uses: actions/upload-artifact@v4
        with:
          name: sbom
          path: sbom.spdx.json
```

---

## Validation Checklist

### Phase 1 Validation
- [ ] Repository size < 10MB
- [ ] Total files < 20,000
- [ ] Archive files removed
- [ ] All workflows valid YAML
- [ ] All tests passing
- [ ] .gitignore comprehensive

### Phase 2 Validation
- [ ] Root directories ≤ 10
- [ ] No duplicate packages
- [ ] All imports working
- [ ] src/aican/ structure complete
- [ ] Configuration updated
- [ ] Documentation updated

### Phase 3 Validation
- [ ] Tests organized by type
- [ ] Test coverage ≥ 80%
- [ ] All tests passing
- [ ] Test time < 5 minutes

### Phase 4 Validation
- [ ] All workflows passing
- [ ] Security scans added
- [ ] Scheduled jobs working
- [ ] Performance benchmarks added

### Phase 5 Validation
- [ ] Documentation restructured
- [ ] Devcontainer working
- [ ] Setup wizard created
- [ ] API docs generated

---

## Rollback Plan

If anything goes wrong:

```bash
# Rollback to backup branch
git checkout backup/pre-restructuring-YYYYMMDD

# Or reset to specific commit
git reset --hard <commit-hash>

# Force push (only if necessary and coordinated with team)
git push --force origin main
```

---

## Success Metrics

Track these metrics before and after:

```bash
# Repository metrics
du -sh .                          # Size
find . -type f | wc -l           # File count
find . -type d -maxdepth 1 | wc -l  # Root dirs

# Build/test metrics
time make install                 # Install time
time make test                   # Test time
git clone --depth 1 <repo>       # Clone time

# Code quality
ruff check src/ | wc -l          # Linting issues
pytest --cov=src --cov-report=term  # Coverage
```

---

## Communication Plan

### Before Starting
- [ ] Notify all team members
- [ ] Document current state
- [ ] Create backup branch
- [ ] Freeze new PRs during migration

### During Migration
- [ ] Daily standup updates
- [ ] Slack/Discord announcements
- [ ] Update project board
- [ ] Document blockers

### After Completion
- [ ] Migration retrospective
- [ ] Update onboarding docs
- [ ] Training session for team
- [ ] Celebrate success! 🎉

---

## Support

For issues during migration:
- Check backup branch: `backup/pre-restructuring-YYYYMMDD`
- Review validation scripts: `scripts/migration/validate_*.sh`
- Consult main report: `REPOSITORY_RESTRUCTURING_REPORT.md`
- Create issue with `restructuring` label

---

**Document Version:** 1.0  
**Last Updated:** October 27, 2025  
**Maintainer:** AiCan Engineering Team
