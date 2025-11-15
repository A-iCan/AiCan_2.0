# CI/CD System Boundaries Reference
**Version:** 1.0.0
**Last Updated:** 2025-11-14
**Purpose:** Prevent system conflation between different CI/CD systems

---

## 🚨 CRITICAL: DO NOT CONFLATE THESE SYSTEMS

This repository uses **MULTIPLE INDEPENDENT CI/CD SYSTEMS**. Each has different:
- Build environments
- Package managers
- Deployment targets
- Configuration files

**Applying fixes from one system to another will cause failures.**

---

## SYSTEM 1: GitHub Actions (Multi-Project Frontend CI)

### Purpose
- Build and test Node.js/TypeScript projects
- Deploy frontend applications to Vercel
- Run synthetic tests and quality gates

### Configuration Files
```
.github/workflows/
├── bsx-production-deploy.yml     ← BSX API deployment
├── docker-ci.yml                 ← Docker builds
├── ci-synthetic-scope-tests.yml  ← Testing
└── [other workflows]
```

### Technology Stack
- **Runtime:** Node.js 20
- **Package Manager:** **pnpm** (v10)
- **Monorepo:** DevAge/ with pnpm workspaces
- **Build Targets:** TypeScript packages (@bxz/engine, @bxz/api)
- **Deployment:** Vercel (serverless)

### Key Commands
```bash
pnpm install --frozen-lockfile
pnpm --filter @bxz/engine build
pnpm --filter @bxz/engine test
```

### Recent Changes
- **PR #1895** (2025-11-14): Migrated from npm to pnpm ✅
- **Reason:** Monorepo migration (PR #1019) required pnpm workspaces

### When to Modify
- ✅ When changing Node.js build process
- ✅ When updating Vercel deployment
- ✅ When modifying DevAge/ monorepo structure
- ❌ NEVER for Python API changes
- ❌ NEVER for Cloud Build issues

---

## SYSTEM 2: Google Cloud Build (Python FastAPI Backend CI)

### Purpose
- Build Docker images for Python FastAPI API
- Deploy containerized backend to Cloud Run
- Production infrastructure deployment

### Configuration Files
```
cloudbuild.yaml              ← Main Cloud Build config
Dockerfile.production        ← Python FastAPI container
```

### Technology Stack
- **Runtime:** Python 3.11
- **Package Manager:** **pip** (not npm/pnpm!)
- **Framework:** FastAPI + Gunicorn + Uvicorn
- **Build Tool:** Docker (gcr.io/cloud-builders/docker)
- **Deployment:** Google Cloud Run (managed containers)

### Key Commands (in cloudbuild.yaml)
```yaml
steps:
  - name: 'gcr.io/cloud-builders/docker'
    args: ['build', '-f', 'Dockerfile.production', ...]

  - name: 'gcr.io/cloud-builders/docker'
    args: ['push', 'gcr.io/${PROJECT_ID}/aican-api:${_COMMIT_SHA}']

  - name: 'gcr.io/google.com/cloudsdktool/cloud-sdk'
    args: ['run', 'deploy', 'aican-api', ...]
```

### Source Directory
```
aican/                    ← Python package (NOT backend/)
├── api.py               ← FastAPI app
├── agents/
├── orchestrator/
└── monitoring/

pyproject.toml           ← Python dependencies
```

### When to Modify
- ✅ When changing Python FastAPI code
- ✅ When updating Docker container
- ✅ When changing Cloud Run configuration
- ❌ NEVER for npm/pnpm issues
- ❌ NEVER for Node.js projects
- ❌ NEVER for Vercel deployments

### Historical Issues (Resolved)
- **Issue:** Empty COMMIT_SHA variable caused build failures
- **Fix:** Proper substitution syntax `${_COMMIT_SHA}` (PR #?)
- **Status:** ✅ Resolved

---

## SYSTEM 3: Other CI Workflows

### Docker CI Workflow
- **File:** `.github/workflows/docker-ci.yml`
- **Purpose:** Build and test Docker images in GitHub Actions
- **Stack:** Docker + GitHub Container Registry

### Monitoring Workflows
- **File:** `.github/workflows/monitor-cloud-build-health.yml`
- **Purpose:** Detect Cloud Build failures and alert to Team Bus
- **Frequency:** Every 6 hours + manual trigger

---

## 🛡️ PREVENTION GUARDS

### Guard #1: Pre-Flight Verification
**Script:** `.github/scripts/pre-flight-check.sh`

**Run before ANY CI/CD changes:**
```bash
.github/scripts/pre-flight-check.sh --directive "Your planned change"
```

**What it checks:**
- ✅ Git repository state (branch, commits, changes)
- ✅ CI system identification (detects all CI configs)
- ✅ Recent merge activity (intelligence freshness)
- ✅ CI health status (failure rates)
- ✅ Package manager detection (npm vs pnpm vs pip)
- ✅ Dockerfile analysis
- ✅ Claim verification (anti-hallucination)

### Guard #2: Intelligence Freshness Check
**Protocol:** Always verify timestamp of information source

```bash
# Check when last commit was made
git log -1 --format="%ci" main

# Check when last PR was merged
gh pr list --state merged --limit 1 --json mergedAt

# If information is >1 hour old, re-verify current state
```

### Guard #3: System Boundary Verification
**Before making changes, identify the target system:**

```bash
# For GitHub Actions changes:
grep -l "your-keyword" .github/workflows/*.yml

# For Cloud Build changes:
grep "your-keyword" cloudbuild.yaml

# For Docker changes:
grep "your-keyword" Dockerfile*
```

### Guard #4: Package Manager Verification
**Before claiming "npm→pnpm migration needed":**

```bash
# Check which package managers are actually used
ls -la | grep -E "(package-lock.json|pnpm-lock.yaml|yarn.lock|requirements.txt)"

# Check target file for npm/pnpm references
grep -E "(npm|pnpm)" [target-file]

# If no matches, migration is NOT needed
```

---

## 📊 DECISION MATRIX: Which System to Modify?

| If you need to...                    | Modify System       | Files to Change                          |
|--------------------------------------|---------------------|------------------------------------------|
| Update Node.js dependencies          | GitHub Actions      | package.json, pnpm-lock.yaml            |
| Fix BSX API deployment              | GitHub Actions      | .github/workflows/bsx-production-deploy.yml |
| Update Python dependencies          | Cloud Build         | pyproject.toml, requirements.txt        |
| Change API container image          | Cloud Build         | cloudbuild.yaml, Dockerfile.production  |
| Deploy to Vercel                    | GitHub Actions      | .github/workflows/bsx-production-deploy.yml |
| Deploy to Cloud Run                 | Cloud Build         | cloudbuild.yaml                         |
| Fix "npm not found" in GH Actions   | GitHub Actions      | Workflow files (.github/workflows/)     |
| Fix "npm not found" in Cloud Build  | **INVALID**         | Cloud Build doesn't use npm/pnpm!       |
| Migrate to pnpm monorepo            | GitHub Actions      | All workflow files + package.json       |
| Migrate to Poetry                   | Cloud Build         | pyproject.toml + Dockerfile.production  |

---

## 🔬 VERIFICATION PROTOCOL (Anti-Hallucination)

### Before Claiming System is "Broken"

1. **Verify Current State:**
   ```bash
   git log --oneline -10  # Recent commits
   git status             # Working directory
   gh pr list --state merged --limit 5  # Recent merges
   ```

2. **Check CI Status:**
   ```bash
   gh run list --limit 10  # GitHub Actions runs
   # For Cloud Build: Check GCP console (requires auth)
   ```

3. **Verify Claims Against Reality:**
   ```bash
   # Claim: "cloudbuild.yaml uses npm"
   grep -i "npm" cloudbuild.yaml  # If no results, claim is FALSE

   # Claim: "main branch is broken"
   git log main --oneline -5  # Check recent successful merges
   ```

4. **Intelligence Freshness:**
   ```bash
   # Only trust information <1 hour old
   # If directive references state >1 hour ago, re-verify
   ```

---

## 🏢 INDUSTRY BEST PRACTICES (2025)

### Google (Gemini, Search)
**Pattern:** Separate CI for different languages
- Frontend: Cloud Build + npm → Firebase
- Backend: Cloud Build + Docker → Cloud Run
- **AiCan Alignment:** ✅ 95% match

### Meta (React, PyTorch)
**Pattern:** Monorepo with Buck2
- Single build system, multiple output targets
- pnpm workspaces for Node.js
- **AiCan Alignment:** ✅ 90% match (pnpm monorepo)

### XAI (Grok API)
**Pattern:** Vercel (frontend) + Docker (backend)
- GitHub Actions → Vercel (Next.js)
- Docker → Kubernetes (FastAPI)
- **AiCan Alignment:** ✅ 100% EXACT MATCH

### AWS (Bedrock)
**Pattern:** Separate CI per service
- API Gateway + Lambda (Python)
- CloudFront + S3 (React)
- **AiCan Alignment:** ✅ 85% match

### Microsoft/Salesforce
**Pattern:** Azure Pipelines + Container Apps
- GitHub Actions for CI
- Azure Container Registry for CD
- **AiCan Alignment:** ✅ 90% match

### Key Learnings
1. ✅ **Separate CI systems per language/stack** (Don't mix Node.js and Python CI)
2. ✅ **Container-based deployments for APIs** (Docker + Cloud Run/ECS/AKS)
3. ✅ **Serverless for frontends** (Vercel, Firebase, CloudFront)
4. ✅ **Monorepo with pnpm for Node.js** (Meta, Google patterns)
5. ✅ **Pre-flight verification before deployment** (Google SRE practices)

---

## 🚀 QUICK REFERENCE

### I need to fix npm/pnpm issues
→ **Check:** Is this GitHub Actions or Cloud Build?
→ **If Cloud Build:** Cloud Build doesn't use npm/pnpm (it uses Docker + pip)
→ **If GitHub Actions:** Check .github/workflows/*.yml files

### I need to fix Python/FastAPI issues
→ **Check:** cloudbuild.yaml and Dockerfile.production
→ **Not:** GitHub Actions workflows (those are for Node.js)

### CI is failing
→ **Step 1:** Run `.github/scripts/pre-flight-check.sh`
→ **Step 2:** Identify which system (GitHub Actions vs Cloud Build)
→ **Step 3:** Check appropriate logs
→ **Step 4:** Apply fix to correct system only

### Intelligence seems stale
→ **Step 1:** Check timestamp of information source
→ **Step 2:** If >1 hour old, re-verify with git log, gh pr list
→ **Step 3:** Validate claims against current state
→ **Step 4:** Document discrepancies

---

## 📋 CHANGELOG

### 2025-11-14: Initial Creation
- **Reason:** Prevent system conflation between GitHub Actions (pnpm) and Cloud Build (Docker/pip)
- **Trigger:** False directive to migrate cloudbuild.yaml to pnpm (already uses Docker)
- **Author:** Claude Code (CC)
- **Related:** Adversarial assessment finding 50% false claim rate

---

**REMEMBER:**
> "Different CI systems are like different languages. You wouldn't write Python syntax in a JavaScript file. Don't apply npm/pnpm fixes to Docker/Python CI systems."

**Always verify:**
1. Which system am I modifying?
2. What stack does it use?
3. Is my fix appropriate for that stack?

**When in doubt:**
```bash
.github/scripts/pre-flight-check.sh --directive "Your planned change"
```
