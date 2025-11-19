# MergeProof Monetization Audit Template

This template is used when verifying that every public MergeProof claim is backed by data stored in the repo.

- Project registry: `DevAge/monetization/PROJECTS.yaml`
- Notebook: `DevAge/monetization/notebook/SCIENCE_NOTEBOOK_MERGEPROOF.md`
- Raw data: `DevAge/monetization/data/mergeproof/`

## 1. Meta

- Audit id: AUDIT-YYYYMMDD-NN
- Auditor: (name/handle)
- Date (UTC):
- Git commit: (hash of audited state)

## 2. Claims Inventory

| Claim id | Channel | Text snippet | Project id | Experiment id(s) | Status |
|----------|---------|-------------|------------|------------------|--------|
|          |         |             |            |                  |        |

## 3. Evidence Check

For each claim:
1. Locate project entry in `PROJECTS.yaml`.
2. Verify referenced notebook + experiment sections exist.
3. Confirm raw logs exist with non-zero rows.
4. Recompute key metrics (reply rate, LCP drop, etc.).
5. Mark claim as VERIFIED / PARTIAL / UNBACKED.

## 4. Conclusions & Actions

- ✅ Claims safe to publish:
- ⚠️ Claims needing weakened language:
- ❌ Claims to remove immediately:

Document follow-up experiments or data collection required.
