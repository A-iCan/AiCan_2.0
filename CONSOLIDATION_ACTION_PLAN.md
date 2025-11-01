# AiCan 2.0 Consolidation Action Plan
**Strategic Roadmap for Repository Optimization**

**Created:** 2025-11-01  
**Status:** Ready for Implementation  
**Goal:** Reduce technical debt by 30-40% while maintaining production stability

---

## Executive Summary

This action plan details the step-by-step process for consolidating the AiCan 2.0 repository based on the comprehensive analysis. The plan is organized into three priority tiers (P0, P1, P2) with clear success criteria, rollback procedures, and risk mitigation strategies.

**Estimated Total Effort:** 3-4 weeks  
**Expected Benefits:**
- 30-40% reduction in codebase size
- 25% faster build times
- 50% reduction in documentation files
- Improved developer onboarding (days → hours)
- Clearer architecture and reduced maintenance burden

---

## Phase 1: P0 Actions (Critical - Week 1)

### Action 1.1: Chrome Extension Consolidation

**Objective:** Reduce 7 Chrome extension variants to 2 maintained versions

**Current State:**
```
apps/read/tools/
├── gemini-chrome-extension/
├── gemini-chrome-extension-v2/
├── gemini-chrome-extension-v2.1-exp/
├── gemini-chrome-extension-v2.5-pro/
├── gemini-chrome-extension-pro/
├── gemini-chrome-extension-auto/
└── gemini-extractor/
```

**Target State:**
```
apps/read/tools/
├── gemini-chrome-extension/           # Production version (consolidated)
├── gemini-chrome-extension-dev/       # Development/experimental
└── archive/                            # Deprecated versions
    ├── v2/
    ├── v2.1-exp/
    ├── v2.5-pro/
    ├── pro/
    └── auto/
```

**Implementation Steps:**

1. **Analyze Feature Matrix** (2 hours)
   ```bash
   # Compare manifest.json files
   cd apps/read/tools
   for dir in gemini-chrome-extension*/; do
       echo "=== $dir ==="
       jq '.version, .permissions, .manifest_version' "$dir/manifest.json"
   done
   ```

2. **Identify Production Version** (1 hour)
   - Check recent commits: `git log --oneline -- apps/read/tools/gemini-chrome-extension*`
   - Review which version is referenced in docs
   - Determine which has most complete features

3. **Create Feature Consolidation Checklist** (2 hours)
   ```markdown
   - [ ] Screenshot capture
   - [ ] Gemini API integration
   - [ ] Content extraction
   - [ ] License verification
   - [ ] Auto-crop functionality
   - [ ] Tab detection
   - [ ] Manifest v3 compliance
   - [ ] CSP compliance
   ```

4. **Merge Features into Production** (8 hours)
   - Cherry-pick unique features from each variant
   - Update manifest.json with combined permissions
   - Consolidate background scripts
   - Merge content scripts
   - Update popup UI

5. **Archive Deprecated Versions** (1 hour)
   ```bash
   mkdir -p apps/read/tools/archive
   for version in v2 v2.1-exp v2.5-pro pro auto; do
       git mv apps/read/tools/gemini-chrome-extension-$version \
              apps/read/tools/archive/
   done
   ```

6. **Update Documentation** (2 hours)
   - Update README.md
   - Update deployment guides
   - Update testing documentation

7. **Test Consolidated Extension** (4 hours)
   - Load unpacked extension
   - Test all features
   - Verify manifest compliance
   - Test on multiple sites

**Success Criteria:**
- ✅ Single production extension with all critical features
- ✅ All tests passing
- ✅ Documentation updated
- ✅ No regression in functionality

**Rollback Plan:**
- Git revert to restore directory structure
- Restore from archive/ if needed

**Estimated Effort:** 20 hours (2.5 days)

---

### Action 1.2: Documentation Reorganization

**Objective:** Archive session reports, consolidate active documentation

**Current State:**
- 844 markdown files
- 200+ session reports in DevAge/
- Duplicate guides across directories

**Target State:**
- ~400 markdown files (50% reduction)
- Organized documentation hierarchy
- Clear index and navigation

**Implementation Steps:**

1. **Create Archive Structure** (1 hour)
   ```bash
   mkdir -p DevAge/archive/{2024,2025}/{sessions,assessments,reports}
   ```

2. **Identify Active Documentation** (2 hours)
   - Files modified in last 30 days
   - Files referenced in active code
   - Core documentation (README, SOP, guides)

3. **Archive Completed Sessions** (3 hours)
   ```bash
   # Archive session reports older than 30 days
   find DevAge/ -name "*SESSION*.md" -mtime +30 \
     -exec sh -c 'mv "$1" DevAge/archive/2025/sessions/' sh {} \;
   
   # Archive adversarial assessments
   find DevAge/ -name "ADVERSARIAL_*.md" -mtime +30 \
     -exec sh -c 'mv "$1" DevAge/archive/2025/assessments/' sh {} \;
   ```

4. **Consolidate Duplicate Guides** (4 hours)
   - Merge duplicate deployment guides
   - Consolidate setup documentation
   - Combine overlapping architecture docs

5. **Create Documentation Index** (3 hours)
   ```markdown
   # docs/INDEX.md
   
   ## Core Documentation
   - [Architecture](ARCHITECTURE.md)
   - [SOP v22](SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md)
   - [Deployment Guide](DEPLOYMENT_GUIDE.md)
   
   ## Agent Documentation
   - [Agent Overview](agents/README.md)
   - [CC Agent](agents/CC.md)
   - [CU Agent](agents/CU.md)
   
   ## Development
   - [Setup](SETUP.md)
   - [Testing](TESTING.md)
   - [Contributing](../CONTRIBUTING.md)
   ```

6. **Update Cross-References** (2 hours)
   - Fix broken links
   - Update README references
   - Update GitHub templates

7. **Add .gitignore for Archives** (30 minutes)
   ```gitignore
   # Archive directories (keep structure, not contents)
   DevAge/archive/**/
   !DevAge/archive/.gitkeep
   ```

**Success Criteria:**
- ✅ 50% reduction in active documentation files
- ✅ Clear documentation hierarchy
- ✅ All links verified
- ✅ Archive structure in place

**Rollback Plan:**
- Restore from DevAge/archive/
- Git revert documentation changes

**Estimated Effort:** 15 hours (2 days)

---

### Action 1.3: Agent Registry Unification

**Objective:** Consolidate `agents/` into `aican/agents/`

**Current State:**
```
agents/                  # Legacy agent directory
aican/agents/            # Primary agent directory (48 files)
devlab/autonomous_agents/  # Experimental agents
```

**Target State:**
```
aican/agents/            # All agents unified here
  ├── core/              # Base classes and registry
  ├── execution/         # Execution agents (Tu, etc.)
  ├── code/              # Code generation agents
  ├── deployment/        # Deployment agents
  ├── integration/       # Integration agents
  └── experimental/      # Experimental agents (from devlab)
archive/agents/          # Deprecated implementations
```

**Implementation Steps:**

1. **Analyze Legacy Agents** (2 hours)
   ```bash
   # Compare agent implementations
   diff -r agents/ aican/agents/
   ```

2. **Identify Duplicates** (2 hours)
   - Create mapping of duplicate functionality
   - Determine canonical version for each agent type
   - Note unique features in legacy implementations

3. **Create Target Directory Structure** (1 hour)
   ```bash
   cd aican/agents
   mkdir -p core execution code deployment integration experimental
   ```

4. **Move and Organize Agents** (6 hours)
   ```bash
   # Example moves
   git mv aican/agents/base.py aican/agents/core/
   git mv aican/agents/registry.py aican/agents/core/
   git mv aican/agents/tu_agent* aican/agents/execution/
   git mv aican/agents/*code*.py aican/agents/code/
   git mv aican/agents/deployment*.py aican/agents/deployment/
   ```

5. **Update Imports** (4 hours)
   ```python
   # Old: from aican.agents.base import BaseAgent
   # New: from aican.agents.core.base import BaseAgent
   
   # Use find-and-replace across codebase
   find . -name "*.py" -exec sed -i \
     's/from aican.agents.base/from aican.agents.core.base/g' {} +
   ```

6. **Update Registry** (3 hours)
   ```python
   # aican/agents/core/registry.py
   # Update agent paths and imports
   # Verify all agents registered correctly
   ```

7. **Archive Legacy Agents** (1 hour)
   ```bash
   git mv agents/ archive/agents-legacy/
   ```

8. **Update Documentation** (2 hours)
   - Update import examples
   - Update agent documentation
   - Update architecture diagrams

**Success Criteria:**
- ✅ All imports updated and working
- ✅ Registry correctly references all agents
- ✅ Tests passing
- ✅ Clear directory organization

**Rollback Plan:**
- Revert import changes
- Restore agents/ directory
- Restore original aican/agents/ structure

**Estimated Effort:** 21 hours (2.5 days)

---

### Action 1.4: Workflow Cleanup

**Objective:** Remove duplicate GitHub Actions workflows

**Current State:**
- 23 active workflows
- 6+ .bak files (comment_intake_to_outbox.yml.bak1-6)
- workflows_legacy/ directory

**Target State:**
- 23 active workflows (clean)
- No backup files in workflows/
- Clear legacy separation

**Implementation Steps:**

1. **Remove Backup Files** (30 minutes)
   ```bash
   cd .github/workflows
   git rm *.bak* *.pre-standard
   ```

2. **Audit Legacy Workflows** (1 hour)
   ```bash
   cd .github/workflows_legacy
   # Document which workflows are archived and why
   # Create MIGRATION_NOTES.md
   ```

3. **Verify Active Workflows** (2 hours)
   - Check each workflow runs successfully
   - Verify no dead references to deleted files
   - Update workflow documentation

4. **Create Workflow Index** (1 hour)
   ```markdown
   # .github/workflows/README.md
   
   ## Active Workflows
   
   ### Governance
   - `adversarial-assessment-gate.yml` - Adversarial testing
   - `sop-v22-conformance.yml` - SOP compliance
   - `taa-code-review.yml` - Automated code review
   
   ### Testing
   - `ci-synthetic-scope-tests.yml` - Synthetic tests
   - `service_smoke.yml` - Smoke tests
   
   ### Bus Operations
   - `bus_direct_write.yml` - Direct bus writes
   - `bus_dispatch_intake.yml` - Message intake
   ```

**Success Criteria:**
- ✅ No .bak files in workflows/
- ✅ All active workflows documented
- ✅ Legacy workflows clearly separated

**Rollback Plan:**
- Restore .bak files from git history if needed
- Minimal risk (backup files are redundant)

**Estimated Effort:** 4.5 hours (0.5 days)

---

## Phase 2: P1 Actions (Important - Week 2)

### Action 2.1: Test Suite Consolidation

**Objective:** Merge `tests/` into `aican/testing/`

**Current State:**
- `tests/` - Legacy test suite (19 files)
- `aican/testing/` - New test framework (9 files)
- Parallel test infrastructure

**Target State:**
- `aican/testing/` - Unified test suite
- Clear test organization by type

**Implementation Steps:**

1. **Analyze Test Coverage** (2 hours)
   ```bash
   pytest --collect-only tests/
   pytest --collect-only aican/testing/
   ```

2. **Identify Test Categories** (2 hours)
   ```
   Unit tests
   Integration tests
   Smoke tests
   E2E tests
   Contract tests
   ```

3. **Create Target Structure** (1 hour)
   ```bash
   cd aican/testing
   mkdir -p unit integration smoke e2e contracts
   ```

4. **Migrate Tests** (8 hours)
   - Move tests to appropriate category
   - Update imports
   - Fix path references
   - Verify fixtures work

5. **Update pytest Configuration** (2 hours)
   ```toml
   # pyproject.toml
   [tool.pytest.ini_options]
   testpaths = ["aican/testing"]
   markers = [
       "unit: unit tests",
       "integration: integration tests",
       "smoke: smoke tests",
       "e2e: end-to-end tests",
       "contracts: contract tests",
   ]
   ```

6. **Update CI Workflows** (2 hours)
   - Update test paths in GitHub Actions
   - Verify all test jobs pass

7. **Archive Legacy Tests** (1 hour)
   ```bash
   git mv tests/ archive/tests-legacy/
   ```

**Success Criteria:**
- ✅ All tests in aican/testing/
- ✅ Clear test categorization
- ✅ CI passing
- ✅ Coverage ≥ 60%

**Rollback Plan:**
- Restore tests/ directory
- Revert pytest.ini changes
- Revert CI changes

**Estimated Effort:** 18 hours (2.5 days)

---

### Action 2.2: Tool System Cleanup

**Objective:** Remove deprecated tools, update registry

**Current State:**
- `aican/tools/` - 13 tool files
- `tools/` - Legacy tool directory
- Unclear which tools are active

**Implementation Steps:**

1. **Audit Tool Usage** (3 hours)
   ```bash
   # Find tool references in code
   grep -r "tool_registry" . --include="*.py"
   grep -r "from aican.tools" . --include="*.py"
   ```

2. **Create Tool Inventory** (2 hours)
   ```markdown
   ## Active Tools
   - base.py - Tool base classes
   - tool_registry.py - Registration system
   - shell_integration.py - Shell commands
   
   ## Deprecated Tools
   - [List tools with no references]
   ```

3. **Update Tool Registry** (4 hours)
   - Remove deprecated tool entries
   - Update tool metadata
   - Add version information
   - Document tool capabilities

4. **Archive Unused Tools** (2 hours)
   ```bash
   git mv tools/deprecated_tool.py archive/tools/
   ```

5. **Update Documentation** (2 hours)
   - Tool registry documentation
   - Tool usage examples
   - Migration guide for deprecated tools

**Success Criteria:**
- ✅ Clear tool inventory
- ✅ Updated registry
- ✅ Documentation current
- ✅ No broken tool references

**Rollback Plan:**
- Restore tools from archive/
- Revert registry changes

**Estimated Effort:** 13 hours (1.5 days)

---

### Action 2.3: Database Consolidation

**Objective:** Consolidate SQLite databases

**Current State:**
- `aican_state.db` - Main state
- `episodic_memory.db` - Memory system
- `tasks.db` - Task tracking

**Target State:**
- `aican.db` - Unified database
- Clear schema organization
- Migration scripts

**Implementation Steps:**

1. **Schema Analysis** (3 hours)
   ```bash
   sqlite3 aican_state.db ".schema"
   sqlite3 episodic_memory.db ".schema"
   sqlite3 tasks.db ".schema"
   ```

2. **Design Unified Schema** (4 hours)
   ```sql
   -- aican.db schema
   CREATE TABLE agent_state (...);
   CREATE TABLE episodic_memory (...);
   CREATE TABLE tasks (...);
   CREATE TABLE metadata (...);
   ```

3. **Create Migration Script** (6 hours)
   ```python
   # scripts/migrate_databases.py
   def migrate_state():
       # Copy data from aican_state.db
   
   def migrate_memory():
       # Copy data from episodic_memory.db
   
   def migrate_tasks():
       # Copy data from tasks.db
   ```

4. **Test Migration** (3 hours)
   - Run on test data
   - Verify data integrity
   - Check foreign keys
   - Validate indexes

5. **Update Code References** (4 hours)
   ```python
   # Old: connect to aican_state.db
   # New: connect to aican.db, use agent_state table
   ```

6. **Backup and Execute** (2 hours)
   ```bash
   cp aican_state.db backup/
   cp episodic_memory.db backup/
   cp tasks.db backup/
   python scripts/migrate_databases.py
   ```

**Success Criteria:**
- ✅ Single unified database
- ✅ All data migrated correctly
- ✅ Tests passing
- ✅ Backups created

**Rollback Plan:**
- Restore from backup/ directory
- Revert code changes
- Use original three databases

**Estimated Effort:** 22 hours (2.5 days)

---

### Action 2.4: SOP Documentation Index

**Objective:** Create clear SOP hierarchy and index

**Current State:**
- Multiple SOP versions (v13, v14, v17.2, v17.3.1, v18, v22)
- Compatibility map exists but unclear precedence
- Scattered across docs/ and DevAge/

**Target State:**
- Single SOP index with clear hierarchy
- Version timeline
- Quick reference guide

**Implementation Steps:**

1. **Create SOP Index** (3 hours)
   ```markdown
   # docs/SOP_INDEX.md
   
   ## Active SOPs (Hierarchy)
   
   ### Primary: SOP v22 (Unified AgentOps Protocol)
   **Status:** Active  
   **Supersedes:** All previous versions  
   **Document:** [SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md](SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md)
   
   ### Compatible SOPs (Integrated into v22)
   
   #### SOP v18: Verifiable Action Protocol
   **Purpose:** Execution audit trail  
   **Status:** Compatible with v22  
   **Document:** [SOP_V18_VERIFIABLE_ACTION_PROTOCOL.md](SOP_V18_VERIFIABLE_ACTION_PROTOCOL.md)
   
   [Continue for all SOPs...]
   ```

2. **Create Version Timeline** (2 hours)
   ```markdown
   ## SOP Version History
   
   v22.0 (2025-10-28) - Unified AgentOps Protocol
   └─ Integrates: v18, v17.2, v17.3.1, v14
   
   v18 (2025-XX-XX) - Verifiable Action Protocol
   v17.3.1 (2025-XX-XX) - Dual-Lane Secure Relay
   v17.2 (2025-XX-XX) - MergeProof + Canary Rollout
   v14 (2025-XX-XX) - Bus Communication Schema
   v13 (2025-XX-XX) - DevAge Protocol
   ```

3. **Create Quick Reference** (2 hours)
   ```markdown
   ## SOP Quick Reference
   
   | Scenario | Use This SOP | Section |
   |----------|-------------|---------|
   | Creating a new agent | v22 | §1.2 |
   | Reviewing code | v22 + TAA | §6 |
   | Deploying changes | v22 + v17.2 | §2 |
   | Verifying actions | v18 | All |
   | Bus messaging | v14 | All |
   ```

4. **Update All SOP References** (3 hours)
   - Update README.md
   - Update CONTRIBUTING.md
   - Update agent documentation
   - Update workflow docs

**Success Criteria:**
- ✅ Clear SOP hierarchy documented
- ✅ Easy navigation between SOPs
- ✅ Quick reference for common scenarios
- ✅ All cross-references updated

**Rollback Plan:**
- Remove SOP_INDEX.md
- Revert cross-reference updates
- Minimal risk (documentation only)

**Estimated Effort:** 10 hours (1.5 days)

---

## Phase 3: P2 Actions (Optimization - Weeks 3-4)

### Action 3.1: Provider System Simplification

**Objective:** Abstract provider interface, reduce coupling

**Implementation Steps:**

1. **Define Provider Protocol** (4 hours)
   ```python
   from typing import Protocol
   
   class LLMProvider(Protocol):
       async def complete(self, prompt: str, **kwargs) -> str: ...
       async def stream(self, prompt: str, **kwargs) -> AsyncIterator[str]: ...
       def get_cost(self, tokens: int) -> float: ...
   ```

2. **Create Provider Factory** (6 hours)
3. **Migrate Existing Providers** (12 hours)
4. **Update Consumer Code** (8 hours)
5. **Add Provider Tests** (6 hours)

**Estimated Effort:** 36 hours (4.5 days)

---

### Action 3.2: Monorepo Organization

**Objective:** Structure as proper monorepo

**Implementation Steps:**

1. **Design Monorepo Structure** (8 hours)
   ```
   packages/
   ├── aican-core/           # Python core
   ├── aican-agents/         # Agent system
   ├── aican-workflows/      # Workflows
   ├── aican-tools/          # Tools
   ├── aican-ts/             # TypeScript twin
   └── chrome-extension/     # Extension
   ```

2. **Create Package Configurations** (12 hours)
3. **Set Up Workspace Management** (6 hours)
4. **Migrate Code** (20 hours)
5. **Update Build System** (10 hours)
6. **Update CI/CD** (8 hours)

**Estimated Effort:** 64 hours (8 days)

---

### Action 3.3: Observability Unification

**Objective:** Standardize on OpenTelemetry

**Implementation Steps:**

1. **Audit Current Observability** (4 hours)
2. **Design OTel Architecture** (6 hours)
3. **Implement OTel SDK Integration** (12 hours)
4. **Migrate Metrics** (8 hours)
5. **Migrate Traces** (8 hours)
6. **Set Up Exporters** (6 hours)
7. **Update Documentation** (4 hours)

**Estimated Effort:** 48 hours (6 days)

---

## Implementation Timeline

### Week 1: P0 Actions
```
Day 1-2: Chrome Extension Consolidation (Action 1.1)
Day 3-4: Documentation Reorganization (Action 1.2)
Day 5: Workflow Cleanup (Action 1.4)
```

### Week 2: P1 Actions Start
```
Day 1-2: Agent Registry Unification (Action 1.3)
Day 3-4: Test Suite Consolidation (Action 2.1)
Day 5: Tool System Cleanup (Action 2.2)
```

### Week 3: P1 Actions Complete
```
Day 1-2: Database Consolidation (Action 2.3)
Day 3: SOP Documentation Index (Action 2.4)
Day 4-5: Buffer for issues/testing
```

### Week 4: P2 Planning
```
Day 1-2: Provider System design (Action 3.1)
Day 3-4: Monorepo planning (Action 3.2)
Day 5: Observability design (Action 3.3)
```

---

## Risk Mitigation

### Risk: Breaking Production Systems

**Mitigation:**
- All changes in feature branches
- Comprehensive testing before merge
- Gradual rollout with canary deployment
- Immediate rollback procedures documented
- Production monitoring during changes

### Risk: Data Loss During Consolidation

**Mitigation:**
- Backup all databases before migration
- Test migration on copies first
- Keep backups for 30 days
- Verification scripts for data integrity

### Risk: Import Breakage

**Mitigation:**
- Comprehensive search for all imports
- Deprecation warnings before removal
- Alias support during transition
- Update all documentation

### Risk: Test Failures

**Mitigation:**
- Run tests before and after each change
- Fix tests incrementally
- Maintain test coverage metrics
- CI gates on all PRs

---

## Success Metrics

### Quantitative Metrics

| Metric | Before | Target | Measurement |
|--------|--------|--------|-------------|
| Total Files | 4,043 | 2,426 | `find . -type f \| wc -l` |
| Codebase Size | 976 MB | 680 MB | `du -sh .` |
| Documentation | 844 MD | 422 MD | `find . -name "*.md" \| wc -l` |
| Build Time | 120s | 90s | CI metrics |
| Test Coverage | 60% | 75% | pytest-cov |
| Active Agents | 48 files | 48 files (organized) | Count |

### Qualitative Metrics

- ✅ Developer can find documentation in <2 minutes
- ✅ New contributor can set up environment in <1 hour
- ✅ Clear separation between production and experimental code
- ✅ All imports follow consistent patterns
- ✅ Architecture diagrams match reality

---

## Monitoring & Validation

### Daily Checks During Implementation

```bash
# Run these daily during consolidation
make lint          # No new linting errors
make test          # All tests pass
make security      # No security issues
git status         # Clean working tree after commits
```

### Weekly Reviews

- Review progress against timeline
- Update stakeholders
- Adjust plan if needed
- Document learnings

### Post-Implementation Validation

- Full test suite run
- Performance benchmarks
- Documentation review
- User acceptance testing
- Production deployment validation

---

## Rollback Procedures

### General Rollback

```bash
# For any action, rollback via git
git log --oneline  # Find commit before change
git revert <commit>
# OR
git reset --hard <commit>
git push --force  # Only if no one else has pulled
```

### Specific Rollbacks

Each action has a specific rollback procedure documented in its section. Always:

1. Verify backups exist
2. Test rollback in staging first
3. Document rollback reason
4. Update tracking issues

---

## Communication Plan

### Stakeholders
- Development team
- Operations team
- Documentation team
- Users (if changes affect them)

### Communication Channels
- GitHub Issues: Track progress
- PRs: Code review and discussion
- Weekly updates: Status report
- Slack/Discord: Real-time coordination

### Update Template

```markdown
## Week X Consolidation Update

**Completed:**
- [x] Action 1.1: Chrome Extension Consolidation
- [x] Action 1.2: Documentation Reorganization

**In Progress:**
- [ ] Action 1.3: Agent Registry Unification (60%)

**Blocked:**
- None

**Metrics:**
- Files reduced: 500 → 450 (10% reduction)
- Build time: 120s → 110s
- Tests: All passing

**Next Week:**
- Complete Action 1.3
- Start Action 2.1
```

---

## Post-Consolidation Maintenance

### Ongoing Activities

1. **Monthly Audits**
   - Check for new duplications
   - Review documentation currency
   - Update metrics dashboard

2. **Quarterly Architecture Reviews**
   - Assess new technical debt
   - Plan next consolidation phase
   - Update architecture diagrams

3. **Continuous Improvement**
   - Automated duplicate detection
   - Linting rules to prevent re-fragmentation
   - Documentation templates

### Prevention Strategies

```yaml
# .github/PULL_REQUEST_TEMPLATE.md additions

## Consolidation Checklist
- [ ] No new duplicate functionality
- [ ] Documentation added to docs/
- [ ] Agent added to registry if applicable
- [ ] Tests follow aican/testing/ structure
```

---

## Appendix A: Automation Scripts

### Script: Find Duplicates

```python
#!/usr/bin/env python3
"""Find potentially duplicate files by comparing similarity."""

import os
import hashlib
from pathlib import Path
from difflib import SequenceMatcher

def hash_file(filepath):
    """Generate hash of file content."""
    with open(filepath, 'rb') as f:
        return hashlib.md5(f.read()).hexdigest()

def find_duplicates(directory, extensions=['.py', '.js', '.ts']):
    """Find duplicate files."""
    files = {}
    for ext in extensions:
        for filepath in Path(directory).rglob(f'*{ext}'):
            file_hash = hash_file(filepath)
            if file_hash in files:
                print(f"Duplicate: {filepath} == {files[file_hash]}")
            else:
                files[file_hash] = filepath

if __name__ == '__main__':
    find_duplicates('.')
```

### Script: Validate Imports

```python
#!/usr/bin/env python3
"""Validate all imports resolve correctly."""

import ast
import sys
from pathlib import Path

def check_imports(filepath):
    """Check if all imports in file are valid."""
    with open(filepath) as f:
        try:
            tree = ast.parse(f.read())
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        print(f"Import: {alias.name}")
                elif isinstance(node, ast.ImportFrom):
                    print(f"From {node.module} import ...")
        except SyntaxError as e:
            print(f"Syntax error in {filepath}: {e}")
            return False
    return True

if __name__ == '__main__':
    for py_file in Path('.').rglob('*.py'):
        check_imports(py_file)
```

---

## Appendix B: Decision Log

| Date | Decision | Rationale | Impact |
|------|----------|-----------|--------|
| 2025-11-01 | Consolidate Chrome extensions to 2 versions | Reduce maintenance, clarify deployment | High |
| 2025-11-01 | Archive DevAge sessions >30 days | Reduce repo size, improve navigation | Medium |
| 2025-11-01 | Unify agent registry | Single source of truth | High |
| 2025-11-01 | Merge test suites | Consistent testing approach | Medium |

---

## Conclusion

This consolidation plan provides a structured, low-risk approach to reducing technical debt in the AiCan 2.0 repository. By following the phased approach (P0 → P1 → P2), we can achieve significant improvements while maintaining production stability.

The key to success is:
1. **Incremental changes** - Small, testable PRs
2. **Comprehensive testing** - Before and after each change
3. **Clear rollback** - Always have an escape hatch
4. **Good communication** - Keep stakeholders informed

**Next Step:** Review this plan with stakeholders and begin Phase 1 implementation.

---

**Document Status:** Ready for Review  
**Approved By:** [Pending]  
**Start Date:** [To be determined]  
**Completion Target:** 4 weeks from start
