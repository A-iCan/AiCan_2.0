# Technical Debt Backlog - AiCan 2.0
**Generated:** 2025-11-16
**Priority:** CRITICAL → LOW

---

## COMPLETED ✅

### 1. Requirements.txt Duplicate Dependencies
- **Status:** COMPLETED
- **Action Taken:** Removed 3 duplicate `anthropic>=0.25.0` entries, consolidated `python-dateutil` to v2.8.2
- **Impact:** Clean dependencies, no version conflicts
- **Files Changed:** `requirements.txt`

### 2. Config Directory Consolidation
- **Status:** COMPLETED
- **Action Taken:** Merged `/configs/` into `/config/`, updated all imports
- **Impact:** Single configuration directory, reduced confusion
- **Files Changed:**
  - Moved: `configs/*` → `config/`
  - Updated imports in: `providers/base.py`, `tests/test_provider_replay.py`
  - Removed: `/configs/` directory

---

## REMAINING CRITICAL ITEMS

### 3. Orchestration/Orchestrator Architecture Conflict
- **Status:** DEFERRED (Complex)
- **Severity:** CRITICAL
- **Issue:** Two separate orchestration systems with different APIs
  - `/aican/orchestration/` - Anthropic orchestrator-worker pattern (3 files)
  - `/aican/orchestrator/` - Production orchestrator with error handling (9 files)
- **Impact:** 16 files import from `aican.orchestration`, architectural confusion
- **NPS Score:** orchestration=0.67 (INTEGRATE), orchestrator=1.67 (KEEP)
- **Recommended Action:**
  1. Audit all 16 files importing from `aican.orchestration`
  2. Create migration plan to `aican.orchestrator`
  3. Implement backward-compatible wrapper
  4. Gradually migrate imports
  5. Remove `/aican/orchestration/` after full migration
- **Estimated Effort:** 6-8 hours
- **Risk:** HIGH (breaking changes to orchestration layer)

**Files Importing from aican.orchestration:**
```
examples/demonstrate_solid_workflow.py
scripts/deploy_aican.py
tools/enterprise_dashboard.py
tools/setup_workflow.py
workflows/aican_enhanced_workflow_system.py
workflows/aican_workflow_engine.py
workflows/aican_workflow_final.py
aican/core/p1_integration.py
aican/deployment/enterprise_deployer.py
aican/orchestration/__init__.py
aican/orchestration/bus_integration.py
aican/system_integration.py
aican/testing/comprehensive_test_framework.py
aican/tools/workflow_integration.py
aican/workflows/complete_workflow_system.py
aican/workflows/event_driven_workflow.py
```

### 4. Social Media Agent Duplication
- **Status:** REQUIRES ANALYSIS
- **Severity:** CRITICAL
- **Issue:** Social media agents exist in two locations with DIFFERENT implementations
  - `/agents/social/` - Larger implementations (facebook: 6.1K, instagram: 8.3K)
  - `/aican/agents/social/` - Better architecture with base class (facebook: 5.8K, instagram: 6.0K, base: 3.9K)
- **Impact:** Confusion about canonical location, potential feature divergence
- **NPS Score:** 0.74 (INTEGRATE)
- **Recommended Action:**
  1. Detailed diff analysis of both implementations
  2. Identify unique features in `/agents/social/` (larger files suggest more features)
  3. Identify architectural improvements in `/aican/agents/social/` (base class)
  4. INTEGRATE: Merge features from `/agents/social/` into `/aican/agents/social/`
  5. Preserve base class architecture from `/aican/agents/social/`
  6. Update all imports
  7. Remove `/agents/social/` directory
- **Estimated Effort:** 3-4 hours
- **Risk:** MEDIUM (need to preserve all functionality)

### 5. Agent Directory Root vs Package Conflict
- **Status:** REQUIRES PLANNING
- **Severity:** CRITICAL
- **Issue:** Specialized agents in root `/agents/` vs core agents in `/aican/agents/`
  - Root `/agents/` subdirectories: 9 specialized agent types
    - codebase_pruner, cost_monitoring_agent, monitoring_agent
    - operational_monitoring_agent, product_agent, social
    - social_media_agent, taa_system, test_case_generator
  - `/aican/agents/` contains 70+ Python files with core agent implementations
- **Impact:** Unclear boundaries, import confusion, architectural inconsistency
- **NPS Score:** agents (root)=0.74 (INTEGRATE), aican/agents=1.62 (KEEP)
- **Recommended Action:**
  1. INTEGRATE all specialized agents into `/aican/agents/specialized/` subdirectory
  2. Structure:
     ```
     /aican/agents/
     ├── base.py (canonical base class)
     ├── specialized/
     │   ├── monitoring/
     │   │   ├── cost_monitoring.py
     │   │   ├── operational_monitoring.py
     │   │   └── general_monitoring.py
     │   ├── testing/
     │   │   └── test_case_generator.py
     │   ├── codebase/
     │   │   └── pruner.py
     │   ├── social_media/
     │   │   ├── base.py
     │   │   ├── facebook_agent.py
     │   │   └── instagram_agent.py
     │   ├── product/
     │   └── taa_system/
     └── [70+ core agent files]
     ```
  3. Update all imports from `agents.*` to `aican.agents.specialized.*`
  4. Remove root `/agents/` directory
- **Estimated Effort:** 8-12 hours
- **Risk:** MEDIUM-HIGH (many imports to update)

---

## HIGH PRIORITY ITEMS

### 6. Deployment Directory Duplication
- **Status:** NOT STARTED
- **Severity:** HIGH
- **Issue:** `/deployment/` vs `/deployments/` directories
  - `/deployment/` - Karaoke production deployment and scripts
  - `/deployments/` - Contains only `claude_deployment_manager.py`
- **Recommended Action:** INTEGRATE `/deployments/*` into `/deployment/`, remove `/deployments/`
- **Estimated Effort:** 1 hour
- **Risk:** LOW

### 7. Tools/Utils Boundary Ambiguity
- **Status:** REQUIRES POLICY DEFINITION
- **Severity:** HIGH
- **Issue:** Unclear boundaries between root and package tools/utils
  - `/tools/` - 55 files (ops/dev tools)
  - `/aican/tools/` - 14 files (production tools)
  - `/utils/` - 4 files
  - `/aican/utils/` - 4 files
- **Recommended Action:**
  1. Define clear policy:
     - Production code (ships with package) → `/aican/tools/`, `/aican/utils/`
     - Development/ops tools (not packaged) → `/tools/`, `/scripts/`
  2. Migrate files according to policy
  3. Remove redundant root `/utils/` (if dev-only, merge to `/tools/`)
  4. Document in ARCHITECTURE.md
- **Estimated Effort:** 4-6 hours
- **Risk:** MEDIUM

### 8. Workflow Test Consolidation
- **Status:** REQUIRES AUDIT
- **Severity:** HIGH
- **Issue:** 11 workflow test files with 9,000+ lines total, likely duplicate coverage
  - `test_workflow_system_comprehensive.py` (2,716 lines)
  - `test_complete_workflow.py` (1,731 lines)
  - `test_aican_workflow_comprehensive.py` (1,320 lines)
  - `test_workflow_integration.py` (980 lines)
  - Plus 7 more...
- **Impact:** Slow CI/CD, maintenance burden
- **Recommended Action:**
  1. Audit all workflow tests for duplicate coverage
  2. INTEGRATE common fixtures into `/tests/fixtures/`
  3. Consolidate to 3-4 focused workflow test files:
     - `test_workflow_core.py` - Core workflow functionality
     - `test_workflow_integration.py` - Integration tests
     - `test_workflow_performance.py` - Performance benchmarks
  4. Remove redundant tests
- **Estimated Effort:** 8-12 hours
- **Risk:** MEDIUM (must maintain coverage)
- **Expected Improvement:** 20%+ faster test execution

### 9. Docker Compose Proliferation
- **Status:** REQUIRES CONSOLIDATION
- **Severity:** HIGH
- **Issue:** 14 separate docker-compose files without clear pattern
  - `docker-compose.agent-runtime.yml`
  - `docker-compose.agents.yml`
  - `config/docker-compose.production.yml`
  - `config/docker-compose.vietnamese-karaoke.yml`
  - Plus 10 more...
- **Recommended Action:**
  1. Create base `docker-compose.yml` with common services
  2. Use environment-specific overrides:
     - `docker-compose.production.yml`
     - `docker-compose.development.yml`
     - `docker-compose.test.yml`
  3. Use `extends` pattern for specialized configs
  4. Document usage in README
- **Estimated Effort:** 6-8 hours
- **Risk:** MEDIUM (deployment configuration)

---

## MEDIUM PRIORITY ITEMS

### 10. Large File Refactoring
- **Status:** NOT STARTED
- **Severity:** MEDIUM
- **Issue:** 10 files >1500 lines (up to 2,716 lines)
  - Violates Single Responsibility Principle
  - Hard to maintain, test, and debug
- **NPS Score:** 0.79 (KEEP but refactor)
- **Recommended Action:** Refactor files >1500 lines to <500 lines per file
- **Estimated Effort:** 20-30 hours
- **Risk:** MEDIUM

### 11. CI/CD Workflow Cleanup
- **Status:** NOT STARTED
- **Severity:** MEDIUM
- **Issue:** 113 total workflows (39 active + 38 legacy + 36 archived)
- **NPS Score:** Legacy workflows = 0.46 (OMIT)
- **Recommended Action:**
  1. Audit active workflows for redundancy
  2. OMIT `/workflows_archive/` after 90-day retention
  3. OMIT `/.github/workflows_legacy/` after confirming no dependencies
  4. Consolidate active workflows to <50
- **Estimated Effort:** 10-15 hours
- **Risk:** LOW-MEDIUM

### 12. JavaScript Monorepo Setup
- **Status:** NOT STARTED
- **Severity:** MEDIUM
- **Issue:** 19 separate JS/TS projects without monorepo structure
- **NPS Score:** 0.90 (KEEP and consolidate)
- **Recommended Action:**
  1. Set up Turborepo or Nx monorepo
  2. Migrate 19 projects
  3. Share common dependencies
  4. Set up unified build/test scripts
- **Estimated Effort:** 12-16 hours
- **Risk:** MEDIUM

### 13. Python Dependency Consolidation
- **Status:** NOT STARTED
- **Severity:** MEDIUM
- **Issue:** 9 separate requirements files across projects
- **Recommended Action:**
  1. Migrate all to `/pyproject.toml` with optional dependency groups
  2. Use Poetry or similar for dependency management
  3. Remove standalone `requirements*.txt` files (except root for backward compat)
- **Estimated Effort:** 3-4 hours
- **Risk:** LOW

---

## LOW PRIORITY ITEMS

### 14. Commented-Out Code Removal
- **Status:** NOT STARTED
- **Severity:** LOW
- **Issue:** 7 files with substantial commented code
- **NPS Score:** 0.60 (OMIT)
- **Recommended Action:** Remove commented code (git history preserves)
- **Estimated Effort:** 1-2 hours
- **Risk:** VERY LOW

### 15. Pass Statement Audit
- **Status:** NOT STARTED
- **Severity:** LOW
- **Issue:** 251 `pass` statements in `/aican/` (many legitimate, some may be stubs)
- **Recommended Action:** Audit each, complete or document incomplete implementations
- **Estimated Effort:** 4-6 hours
- **Risk:** LOW

### 16. Script Main Block Migration
- **Status:** NOT STARTED
- **Severity:** LOW
- **Issue:** 113 files with `if __name__ == "__main__":` in `/aican/` package
- **Recommended Action:** Migrate to `/scripts/` or proper CLI entry points
- **Estimated Effort:** 3-4 hours
- **Risk:** LOW

### 17. Backup File Cleanup
- **Status:** NOT STARTED
- **Severity:** LOW
- **Issue:** Backup files in `/backup/` and `/DevAge/bus/*.backup`
- **NPS Score:** 0.40 (OMIT after verification)
- **Recommended Action:** OMIT after verifying current files are stable
- **Estimated Effort:** 15 minutes
- **Risk:** VERY LOW

---

## SUMMARY

**Total Estimated Effort:** 71-107 hours (1.7-2.6 weeks for 1 developer)

**Completed So Far:** 2-3 hours (requirements.txt, config consolidation)
**Remaining:** 68-104 hours

**Recommended Execution Order:**
1. **Week 1:** Items #3-5 (Critical architectural issues)
2. **Week 2:** Items #6-9 (High priority consolidations)
3. **Week 3-4:** Items #10-13 (Medium priority improvements)
4. **Week 5:** Items #14-17 (Low priority cleanup)

**Success Metrics:**
- Python files: 817 → <750 (10%+ reduction)
- CI/CD workflows: 113 → <50 (55%+ reduction)
- Config directories: 2 → 1 (✅ DONE)
- Agent directories: 2 → 1 (pending)
- Orchestration directories: 2 → 1 (pending)
- Test execution time: -20% (target)

**Next Session Priorities:**
1. Social media agent consolidation (#4)
2. Orchestration/orchestrator migration planning (#3)
3. Agent directory consolidation execution (#5)
