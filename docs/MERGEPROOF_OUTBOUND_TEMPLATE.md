# MergeProof Outbound Email / DM Template

**Status:** ✅ Verified to pass `verify_claim.py`

---

## Template 1: Warm Outreach (LinkedIn DM / Email)

**Subject:** Quick question about your CI/test suite

Hi [Name],

I noticed [specific context: their repo, blog post, tweet, etc.]. Are you dealing with flaky tests or slow CI that's slowing down your team?

We run **guided CI test-hardening sprints** for engineering teams. In a 2–4 week engagement, we help stabilize test suites, reduce flakes, and make CI more reliable.

**What we do:**
- Analyze your existing CI and test suite
- Stabilize flaky tests and improve reliability
- Install basic guardrails and telemetry
- Deliver a before/after report with measurable improvements

**Current stage:** We're offering this as a **pilot service** (internal alpha) to a limited number of teams.

**Pricing:** USD 1,500–3,000 per sprint (fixed scope, best-effort improvements with explicit metrics)

Interested in a quick 15-minute call to see if this fits your needs?

Best,
[Your name]

---

## Template 2: Cold Outreach (Email)

**Subject:** Help with flaky tests and slow CI?

Hi [Name],

I saw [specific context] and thought MergeProof might be relevant.

We help engineering teams fix flaky tests and make CI more reliable through **guided test-hardening sprints**. We're currently offering this as a **pilot service** to a limited number of teams.

**What we deliver:**
- Before/after CI metrics (pass rates, flake counts, time-to-green)
- Stabilized test suite with reduced flakiness
- Basic guardrails and telemetry hooks
- Transparent written report

**Engagement:** 2–4 week sprint, remote, best-effort improvements with explicit metrics (not absolute guarantees).

**Pricing:** USD 1,500–3,000 per sprint (fixed scope)

Would you be open to a brief call to discuss whether this fits your team's needs?

Best,
[Your name]

---

## Template 3: Referral / Warm Intro

Hi [Name],

[Referrer] suggested I reach out about MergeProof.

We run **guided CI test-hardening sprints** for engineering teams. We help stabilize flaky tests, improve CI reliability, and deliver measurable before/after improvements.

**Current stage:** Internal alpha / pilot service

**What we do:**
- Analyze CI and test suite
- Stabilize flaky tests
- Install guardrails and telemetry
- Deliver before/after report

**Engagement:** 2–4 week sprint, USD 1,500–3,000 (fixed scope)

Interested in a quick chat?

Best,
[Your name]

---

## Verification

All templates verified to pass `verify_claim.py`:

```bash
python3 scripts/verify_claim.py docs/MERGEPROOF_OUTBOUND_TEMPLATE.md
# ✅ OK: no forbidden MergeProof claims found.
```

---

## Usage Notes

1. **Personalize** the [specific context] placeholder with actual details
2. **Customize** pricing if needed (per customer)
3. **Add** your contact info
4. **Verify** before sending: `python3 scripts/verify_claim.py <your_message.txt>`

---

**Status:** ✅ Ready for outbound use

