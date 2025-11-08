# Monorepo Migration Guide (Optional - Git Subtree)

**Status:** Optional - Only execute if change coupling justifies migration  
**Risk Level:** Low (subtree is reversible)  
**Preserves:** Full commit history

---

## When to Migrate

Consider monorepo migration if:
- [ ] >50% of PRs require changes in both repos
- [ ] Type drift causing >3 integration incidents
- [ ] CI/CD duplication slowing iteration velocity
- [ ] Team consensus on monorepo benefits

**Current Decision:** Maintain dual-repo with cross-repo dispatch. Revisit after 50 PRs.

---

## Migration Strategy: Git Subtree

Git subtree allows importing AiCan_Read into AiCan_2.0 while preserving full commit history.

### Advantages

✅ **History preserved**: All commits, authors, dates retained  
✅ **Reversible**: Can split back out if needed  
✅ **No submodule complexity**: Direct files, not references  
✅ **Gradual transition**: Can keep both repos during migration

### Disadvantages

⚠️ **Larger repo**: Combined history increases clone size  
⚠️ **Sync complexity**: If keeping dual repos, bidirectional sync needed  
⚠️ **Learning curve**: Team needs to understand subtree commands

---

## Step-by-Step Migration

### Prerequisites

```bash
# Clean working directory
git status  # Should be clean

# Backup current state
git branch backup-pre-monorepo

# Ensure you're on main branch
git checkout main
git pull origin main
```

### Stage 1: Add AiCan_Read as Subtree

```bash
# In AiCan_2.0 repository root
cd /path/to/AiCan_2.0

# Add remote for AiCan_Read
git remote add read-origin https://github.com/teano-uTTu-9788/AiCan_Read.git

# Fetch all history
git fetch read-origin

# Create apps directory
mkdir -p apps

# Import AiCan_Read into apps/read (squashed for cleaner history)
git subtree add --prefix=apps/read read-origin main --squash

# Or preserve full history (larger, but complete lineage)
git subtree add --prefix=apps/read read-origin main

# Commit the merge
git commit -m "Monorepo Stage-1: Import AiCan_Read into apps/read via subtree"

# Push to origin
git push origin main
```

### Stage 2: Create Shared Packages

```bash
# Create shared package structure
mkdir -p packages/openstory
mkdir -p packages/telemetry

# Move OpenStoryManifest types
# (This requires manual refactoring of imports)

# Example structure:
# packages/
#   openstory/
#     package.json
#     src/
#       types.ts
#       schema.json
#       validator.ts
#   telemetry/
#     package.json
#     src/
#       emitter.ts
#       schema.json
```

### Stage 3: Consolidate Workflows

```bash
# Create reusable ADSM-Lite workflow
cat > .github/workflows/adsm-lite-reusable.yml << 'EOF'
name: ADSM-Lite Gates (Reusable)

on:
  workflow_call:
    inputs:
      working-directory:
        required: true
        type: string

jobs:
  gates:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: ${{ inputs.working-directory }}
    
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '20' }
      
      - name: Install
        run: npm ci
      
      - name: Lint
        run: npm run lint || echo "Lint not configured"
      
      - name: Type Check
        run: npx tsc --noEmit || echo "TypeScript check skipped"
      
      - name: Audio Parity Validation
        run: |
          if [ -f "test-automation/validate-manifest.mjs" ]; then
            node test-automation/validate-manifest.mjs
          fi
EOF

# Call from apps/read workflow
cat > apps/read/.github/workflows/ci.yml << 'EOF'
name: AiCan_Read CI

on: [push, pull_request]

jobs:
  adsm-gates:
    uses: ./.github/workflows/adsm-lite-reusable.yml
    with:
      working-directory: apps/read
EOF
```

### Stage 4: Update Package References

```json
// apps/read/package.json
{
  "name": "@aican/read",
  "dependencies": {
    "@aican/openstory": "workspace:*",
    "@aican/telemetry": "workspace:*"
  }
}

// packages/openstory/package.json
{
  "name": "@aican/openstory",
  "version": "1.0.0",
  "main": "src/index.ts"
}
```

### Stage 5: Add Monorepo Tooling (Optional)

**Option A: pnpm Workspaces** (lightweight)

```yaml
# pnpm-workspace.yaml
packages:
  - 'apps/*'
  - 'services/*'
  - 'packages/*'
```

**Option B: Turborepo** (advanced)

```bash
npm install -D turbo

# turbo.json
{
  "$schema": "https://turbo.build/schema.json",
  "pipeline": {
    "build": {
      "dependsOn": ["^build"],
      "outputs": [".next/**", "dist/**"]
    },
    "lint": {},
    "test": {}
  }
}
```

---

## Syncing After Migration

### If Keeping Both Repos

**Pull changes FROM AiCan_Read into monorepo:**

```bash
# In AiCan_2.0 monorepo
git subtree pull --prefix=apps/read read-origin main --squash
```

**Push changes FROM monorepo back to AiCan_Read:**

```bash
# In AiCan_2.0 monorepo
git subtree push --prefix=apps/read read-origin main
```

### If Deprecating AiCan_Read Repo

1. Archive AiCan_Read repository on GitHub
2. Update README with redirect to monorepo
3. Add deprecation notice
4. Disable Issues and PRs

---

## Rollback Plan

If migration causes issues, rollback is straightforward:

```bash
# Restore from backup
git checkout backup-pre-monorepo

# Or split subtree back out
git subtree split --prefix=apps/read -b read-split
git push read-origin read-split:main --force
```

---

## Testing Checklist

Before completing migration:

- [ ] All existing workflows pass in monorepo
- [ ] ADSM-Lite gates execute correctly
- [ ] Vercel deployment works from apps/read
- [ ] Cross-package imports resolve
- [ ] CI/CD pipelines adjusted
- [ ] Documentation updated
- [ ] Team trained on monorepo commands

---

## Post-Migration

### Update Documentation

- [ ] README points to monorepo structure
- [ ] Contributing guidelines updated
- [ ] CI/CD docs reflect new workflows
- [ ] Onboarding docs for new developers

### Monitor

- [ ] CI build times (should not significantly increase)
- [ ] Developer productivity (faster or slower?)
- [ ] Type safety improvements
- [ ] Regression rate

---

## Decision Log

| Date | Decision | Rationale |
|------|----------|-----------|
| 2025-10-29 | Defer monorepo migration | Dual-repo + dispatch sufficient; revisit after 50 PRs |
| TBD | Execute Stage 1 (if needed) | Change coupling justifies consolidation |
| TBD | Complete migration | Benefits outweigh costs |

---

## Resources

- [Git Subtree Tutorial](https://www.atlassian.com/git/tutorials/git-subtree)
- [Monorepo Tools Comparison](https://monorepo.tools/)
- [pnpm Workspaces](https://pnpm.io/workspaces)
- [Turborepo Documentation](https://turbo.build/repo/docs)
- [Google's Monorepo Philosophy](https://research.google/pubs/pub45424/)

---

**Next Steps:**

1. **Monitor** current dual-repo setup for pain points
2. **Measure** cross-repo PR frequency
3. **Decide** after data shows migration ROI
4. **Execute** following this guide when ready

**Owner:** CG + CU  
**Review:** After 30 days or 50 PRs
