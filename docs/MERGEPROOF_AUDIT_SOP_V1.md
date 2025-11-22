# SOP – MergeProof Red-Flag Repo Audit v1

**Goal:** Given a repo URL from a client, produce a professional red-flag report in 1–3 hours of focused work.

---

## Step 1 – Prepare

1. **Confirm:**
   - Repo URL
   - Branch / ref
   - Client contact + company name

2. **Create a working directory for this audit:**
   - `DevAge/audits/{CLIENT}-{REPO}-{DATE}/`

---

## Step 2 – Run the automated audit

From repo root:

```bash
python scripts/run_mergeproof_audit.py \
  --repo-url "<CLIENT_REPO_URL>" \
  --branch "<BRANCH_OR_REF>" \
  --output-dir "DevAge/audits/{CLIENT}-{REPO}-{DATE}"
```

Expected outputs in the audit dir:

* `summary.json`
* `report.md` (professional template, partially filled)

**Note:** The report is automatically generated from `summary.json` using the professional template. You'll polish it manually in Step 3.

---

## Step 3 – Manual review (60–90 min)

Open `report.md` and:

1. **Executive Summary**
   * Edit the verdict paragraph to be specific to this repo.
   * Replace generic strengths with 2–3 real positives you observed.

2. **Top Red-Flag Findings**
   * Pick 3–5 findings from `summary.json` and your own judgment.
   * Rewrite titles, "what we observed", "why this is a red flag", and remediation bullets so they are concrete and helpful.

3. **Additional Issues & Quick Wins**
   * Add any extra issues you noticed.
   * Add 3–10 quick wins (dependency upgrades, test hygiene, logging consistency).

4. **Recommended Next Steps**
   * Define 2–3 actions for the next 7 days.
   * Define 2–3 actions for the next 30 days.

---

## Step 4 – Deliverable

1. **Convert `report.md` to PDF** (e.g., using pandoc or your editor's export).

2. **Email the client:**
   * Attach PDF.
   * Offer a 30-minute call to walk through the findings.
   * Include a one-line reminder of the scope and value delivered.

---

## Step 5 – Internal log

In `DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml` (or similar), record:

* Client name (or anonymized code).
* Repo name.
* Date.
* Time spent (automated + manual).
* Price charged.
* Outcome: paid? follow-up work? referral?

This closes the loop on the **Scientific Monetization Loop**.

---

## Troubleshooting

**Pipeline hangs:**
- Check for large repos (>100MB) – may need longer timeout
- Check for hanging tests – may need to skip slow test suites

**Report generation fails:**
- Fallback: manual copy-paste from `summary.json` into template
- Check template path: `docs/MERGEPROOF_RED_FLAG_REPORT_TEMPLATE.md`

**Missing data in report:**
- Some fields require manual review (strengths, detailed findings)
- Use generic placeholders as starting point, refine manually

