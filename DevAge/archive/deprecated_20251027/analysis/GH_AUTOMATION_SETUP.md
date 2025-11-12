# GH Automation + GitHub Pages Setup

**Status:** ✅ Infrastructure Complete - Ready for Commit & Push  
**Created:** 2025-10-26  
**Correlation:** `cg-gh-automation-2025-10-26T00:04:30Z`

---

## What Was Created

### 1. GitHub Pages Workflow
**File:** `.github/workflows/publish-bus.yml`

**Purpose:** Automatically publishes bus/coordination artifacts to GitHub Pages on every push to main

**What it publishes:**
- `bus/outbox/bus_outbox.jsonl`
- `coordination/CG_ASSESS_CU.jsonl`
- `coordination/CU_LIVE_TRANSCRIPT.md`
- `SOP_v13.md` (rendered as HTML)
- `index.html` (navigation page)

**Trigger:** Pushes to main that change:
- `bus/outbox/**`
- `coordination/**`
- `SOP_v13.md`
- `.github/workflows/publish-bus.yml`

### 2. Auto-Push Script
**File:** `scripts/gh_auto_push.sh`

**Purpose:** Atomic commit & push of bus/coordination changes

**Usage:**
```bash
./scripts/gh_auto_push.sh
```

**What it does:**
1. Stages bus/outbox, coordination files (only if changed)
2. Commits with timestamp: `ops(auto): mirror bus & coordination [2025-10-26T02:10:00Z]`
3. Pushes to origin
4. Only commits if there are actual changes

### 3. .gitignore Updates
**File:** `.gitignore`

**Added exclusions:**
- `/bus/archive/` (rotation archives)
- `/bus/bridge/.offset` (bridge state)
- `*.jsonl.gz` (compressed logs)
- `/.vercel/` (serverless artifacts)
- `/serverless/.vercel/` (serverless artifacts)
- `.DS_Store` (macOS noise)

---

## Next Steps (For You/GH)

### Step 1: Authenticate GitHub CLI (One-Time)

```bash
gh auth login
```

Follow prompts:
- Choose: **HTTPS**
- Enable: **Git operations**
- Set as default: **Yes**

**Status:** Check with `gh auth status`

### Step 2: Commit the Changes

```bash
cd /Users/nguythe/DevAge
git commit -m "ops: publish bus/coordination via Pages; add gh auto-push script"
```

**Already staged:**
- `.github/workflows/publish-bus.yml`
- `scripts/gh_auto_push.sh`
- `.gitignore`
- `bus/outbox/bus_outbox.jsonl`

### Step 3: Push to GitHub

```bash
git push
```

This will:
- Push your changes to GitHub
- **Trigger the Pages workflow** (first run)
- Build and deploy the static site

### Step 4: Enable GitHub Pages (One-Time)

1. Go to: https://github.com/teano-uTTu-9788/AiCan_2.0/settings/pages
2. Under **"Build and deployment"**:
   - Source: **GitHub Actions** (select from dropdown)
3. Wait for the workflow to complete (check Actions tab)
4. Copy the **Pages URL** (will be like: `https://teano-uttu-9788.github.io/AiCan_2.0/`)

### Step 5: Share Pages URL with GG

Once the workflow completes, you'll have a public URL that GG can access directly:

```
https://teano-uttu-9788.github.io/AiCan_2.0/
https://teano-uttu-9788.github.io/AiCan_2.0/bus/outbox/bus_outbox.jsonl
https://teano-uttu-9788.github.io/AiCan_2.0/coordination/CG_ASSESS_CU.jsonl
https://teano-uttu-9788.github.io/AiCan_2.0/coordination/CU_LIVE_TRANSCRIPT.md
```

---

## Using Auto-Push Script (Ongoing)

After initial setup, whenever you want to push bus/coordination updates:

```bash
cd /Users/nguythe/DevAge
./scripts/gh_auto_push.sh
```

The script will:
- ✅ Only commit if there are changes
- ✅ Use atomic operations
- ✅ Auto-push to trigger Pages update
- ✅ Skip if no changes detected

---

## Architecture

```
┌─────────────────────────────────────────────────────┐
│  Local: bus/outbox/bus_outbox.jsonl                 │
│         coordination/CG_ASSESS_CU.jsonl             │
│         coordination/CU_LIVE_TRANSCRIPT.md          │
└────────────────┬────────────────────────────────────┘
                 │
                 │ git push (manual or via script)
                 ▼
┌─────────────────────────────────────────────────────┐
│  GitHub: main branch                                 │
└────────────────┬────────────────────────────────────┘
                 │
                 │ Triggers .github/workflows/publish-bus.yml
                 ▼
┌─────────────────────────────────────────────────────┐
│  GitHub Actions: Build static site                   │
│  - Copy JSONL files                                  │
│  - Render SOP to HTML                                │
│  - Create index.html                                 │
│  - Upload to Pages                                   │
└────────────────┬────────────────────────────────────┘
                 │
                 │ Deploy
                 ▼
┌─────────────────────────────────────────────────────┐
│  GitHub Pages: Public read-only mirror              │
│  https://teano-uttu-9788.github.io/AiCan_2.0/       │
│                                                      │
│  ✅ GG can access directly (no relay needed)        │
└─────────────────────────────────────────────────────┘
```

---

## KIO Analysis (from CG)

| Item | NNP | Decision | Rationale |
|------|-----|----------|-----------|
| GitHub CLI (`gh`) | 0.92 | **KEEP** | Canonical way to operate GitHub from terminal |
| GitHub Pages via Actions | 0.90 | **INTEGRATE** | Supported path for public read-only mirror |
| Copilot CLI assistance | 0.82 | **INTEGRATE** | Assistive for command generation/execution |
| IDE auto-push / agent uploads | 0.18 | **OMIT** | Breaks SOP boundaries, increases risk |

---

## SOP v13 Compliance

✅ **Agent Boundaries Respected:**
- CU: Created files, staged changes
- User/GH: Authenticates, commits, pushes
- GitHub Actions: Builds and deploys
- GG: Reads from public URL

✅ **Zero Manual Relay:**
- GG accesses Pages directly
- No user relay needed
- Always up-to-date after push

---

## Troubleshooting

### Pages not showing up?
1. Check Actions tab for workflow status
2. Verify Pages is enabled (Settings → Pages)
3. Ensure source is "GitHub Actions" not "Deploy from branch"

### `gh` command not found?
```bash
brew install gh
gh auth login
```

### Auto-push script fails?
```bash
# Check for uncommitted changes
git status

# Run script with debugging
bash -x scripts/gh_auto_push.sh
```

### Pages URL returns 404?
- Wait 1-2 minutes after first deploy
- Check workflow completed successfully
- Verify files exist in `site/` directory in Actions logs

---

## Success Criteria

✅ **Workflow runs successfully** (check Actions tab)  
✅ **Pages URL accessible** (returns 200 OK)  
✅ **JSONL files downloadable** (GG can fetch)  
✅ **Auto-push script works** (commits only when changes detected)  
✅ **GG can access without relay** (self-service)

---

**Ready to proceed with Steps 1-5 above!** 🚀

