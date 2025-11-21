# GH Actions Outage SOP — Scientific Gate & Monetization Guardrails

**Owner:** CC (Claude Code) / CG (Coordination)
**Status:** Active whenever GitHub Actions are disabled for the org
**SOP ID:** gh-actions-outage-20251120
**Last Updated:** 2025-11-21T06:30:00Z

> This SOP documents how to keep the Scientific Gate, Scientific Pruner, and monetization experiments safe and consistent **when GitHub Actions is partially or fully disabled at the org level**. It is designed to prevent the false sense of safety that comes from assuming CI is running when it is not.

---

## 1. When does this SOP apply?

You must follow this SOP for *all* PRs that touch code, workflows, monetization, or bus configuration if **any** of the following are true:

1. Org Settings → Actions shows Actions as disabled or blocked for `A-iCan/AiCan_2.0`.
2. New PRs show **no GitHub Actions checks** under the "Checks" tab, even though `.github/workflows/*.yml` exists.
3. The Scientific Gate workflow (`aican-scientific-gate.yml`) never appears in Checks.

As soon as any of the above is true, treat CI as **offline**.

---

## 2. Team Bus status broadcast

When you confirm an outage, post a bus-fenced message on Team Bus (Issue #2398), for example:

```
BUS-FENCE
{
  "type": "STATUS",
  "payload": {
    "id": "gh-actions-outage-20251120",
    "scope": "A-iCan/AiCan_2.0",
    "status": "ACTIONS_OUTAGE_CONFIRMED",
    "details": "GitHub Actions disabled at org level; all CI and scientific gates are offline. Manual SOP required for merges."
  }
}
BUS-FENCE
```

When Actions are confirmed healthy and the Scientific Gate has run successfully at least once on a test PR, post the recovery message:

```
BUS-FENCE
{
  "type": "STATUS",
  "payload": {
    "id": "gh-actions-outage-20251120",
    "scope": "A-iCan/AiCan_2.0",
    "status": "ACTIONS_RECOVERED",
    "details": "GitHub Actions re-enabled; Scientific Gate running on PRs again. Manual outage SOP downgraded to optional."
  }
}
BUS-FENCE
```

---

## 3. Manual Scientific Gate (offline)

When CI is down, **every PR** must pass this manual gate before merge.

### 3.1. Local env setup

From repo root:

```bash
python -m venv .venv
source .venv/bin/activate        # or .venv\Scripts\activate on Windows
pip install -U pip
pip install -e .[dev,test]       # or your standard dev install instructions
```

### 3.2. Run the offline gate

On the PR branch:

```bash
python scripts/offline_scientific_gate.py
```

If that script fails or is not available / up to date, fall back to:

```bash
pytest
python -m compileall .
```

Add the result to the PR description:

```
scientific_gate:
  status: PASS
  run_by: <github-username>
  command: python scripts/offline_scientific_gate.py
  timestamp_utc: 2025-11-20T19:45:00Z
```

If anything fails, status must be `FAIL` and the PR must **not** be merged.

---

## 4. Manual Scientific Pruner (monetization experiments)

For any PR that touches monetization experiments or pricing:

* `DevAge/monetization/EXPERIMENTS_*.yaml`
* `DevAge/monetization/MERGEPROOF_PRICING.md`
* `scripts/mergeproof/*`
* `aican/monetization/*`
* `capabilities/mergeproof_monetization/*`

Run:

```bash
python scripts/scientific_pruner.py --dry-run
```

If the pruner indicates experiments that should be pruned/demoted:

* Either include those pruner changes in this PR, **or**
* Explicitly justify in the PR body why they are being deferred.

Add to the PR body:

```
pruner:
  status: PASS
  dry_run: true
  notes: |
    No experiments crossed negative NNP or guardrail thresholds.
```

If pruner reveals issues and you choose to defer, status should be `WARN` with clear notes.

---

## 5. Manual monetization safety checklist

For monetization-related PRs:

1. **Margin guardrail**

   * Confirm all new offers preserve ≥ 40% gross margin at the experiment level.
   * If any experiment intentionally dips below this for learning, mark it `status: experimental` and limit exposure (narrow targeting, low traffic).

2. **Experiment hygiene**

   * Each experiment must have: hypothesis, primary metric, sample-size expectation, and an explicit rollback condition.
   * No experiment may be simultaneously labeled `experimental` and `production`.

3. **Event bus safety**

   * For new events like `MERGEPROOF_MONETIZATION:*`, ensure:
     * No secrets or sensitive PII in payload.
     * Payload conforms to the CAP schema (type, version, timestamp, IDs, pointers).
     * Prefer IDs/URLs over raw blobs of data.

Add a section:

```
monetization_safety:
  status: PASS
  notes: |
    All new MergeProof events follow CAP schema.
    Margin guardrails checked (>= 40%).
```

---

## 6. Merge policy while Actions are down

1. **No direct pushes to `main`.** Everything goes through PRs.
2. At least **one human reviewer** (ideally TU) must review and explicitly ACK the `scientific_gate`, `pruner`, and `monetization_safety` sections.
3. For monetization-critical changes (pricing, outbound experiments, bus routing), require **two approvals** or an explicit comment from the Monetization Lead.
4. Auto-merge remains **disabled** until:
   * GitHub confirms Actions are re-enabled, **and**
   * `aican-scientific-gate.yml` has successfully run on a test PR.

---

## 7. Hardening once Actions return

After Actions are restored, plan these follow-ups:

1. Add a tiny scheduled `ci-health` workflow that just:
   * Runs a no-op Python command.
   * Posts a STATUS event to the Team Bus if it fails N times in a row.

2. Add a sample `pre-push` hook script in `devtools/hooks/pre-push` that runs `offline_scientific_gate.py` for large changes (opt-in for contributors).

3. Extend `aican-scientific-gate.yml` so it *also* checks:
   * That this SOP exists and was edited in the last X months.
   * That monetization experiments still satisfy core guardrails.

This way, the outage SOP itself is pulled into the scientific-gate safety net.

---

## 8. Current status (as of 2025-11-21)

- **GitHub Actions Status:** DISABLED at org level
- **Scientific Gate Workflow:** `.github/workflows/aican-scientific-gate.yml` exists but is **NOT RUNNING**
- **Manual Gate Tool:** `scripts/offline_scientific_gate.py` is the operational ground truth
- **Scientific Pruner:** `scripts/scientific_pruner.py` is operational locally
- **Team Bus:** Issue #2398 is the coordination SSOT; all status directives must be posted there

**Enforcement:** This SOP is **mandatory** for all merges to `main` until GitHub Actions are confirmed restored and healthy.

---

## 9. Quick reference: Pre-merge checklist

- [ ] Branch passes `python scripts/offline_scientific_gate.py`
- [ ] If monetization-related: pruner output included in PR description
- [ ] If monetization-related: margin guardrails (≥40%) confirmed
- [ ] No secrets, PII, or hardcoded credentials in the PR
- [ ] At least one human review ACK on the PR
- [ ] (If critical monetization) Two approvals or Monetization Lead sign-off
- [ ] Status sections filled in (scientific_gate, pruner, monetization_safety)
