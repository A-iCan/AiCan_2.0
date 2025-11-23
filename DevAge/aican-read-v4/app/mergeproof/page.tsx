'use client';

import React from 'react';
import Link from 'next/link';

export default function MergeProofLandingPage() {
  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-white">
      {/* Hero Section */}
      <section className="container mx-auto px-4 py-20 text-center">
        <h1 className="text-5xl font-bold text-slate-900 mb-6">
          Code & test integrity audits for your main repo
        </h1>
        <p className="text-xl text-slate-600 mb-8 max-w-3xl mx-auto">
          We clone your repo, enforce a clean checkout at a specific commit, run your test harness, and return a risk score and ALLOW/BLOCK/NEEDS_REVIEW verdict – backed by a fully reproducible audit trail.
        </p>
        <div className="flex gap-4 justify-center">
          <a
            href="mailto:mergeproof@example.com?subject=Request%20a%20Red-Flag%20Audit"
            className="bg-blue-600 text-white px-8 py-3 rounded-lg font-semibold hover:bg-blue-700 transition"
          >
            Request a Red-Flag Audit
          </a>
          <Link
            href="/mergeproof/case-study"
            className="bg-white text-blue-600 px-8 py-3 rounded-lg font-semibold border-2 border-blue-600 hover:bg-blue-50 transition"
          >
            Download Sample Report
          </Link>
        </div>
      </section>

      {/* Section 1: Who MergeProof is for */}
      <section className="container mx-auto px-4 py-16">
        <h2 className="text-3xl font-bold text-slate-900 mb-6">
          Stop guessing whether it's safe to merge.
        </h2>
        
        <div className="bg-yellow-50 border-l-4 border-yellow-500 p-6 rounded mb-6">
          <h3 className="text-xl font-bold text-yellow-900 mb-4">When MergeProof is not the right tool</h3>
          <ul className="list-disc list-inside space-y-2 text-yellow-800 mb-4">
            <li>You need a full legal GDPR/CCPA or HIPAA compliance audit.</li>
            <li>Your main issues are Web Vitals / Lighthouse / SEO optimization.</li>
            <li>You don't have any kind of automated test suite yet.</li>
          </ul>
          <p className="text-yellow-800 text-sm">
            In those cases, we're happy to point you to partners, but MergeProof is focused on repos with at least a minimal test harness.
          </p>
        </div>
        
        <div className="bg-blue-50 border-l-4 border-blue-500 p-6 rounded mb-6">
          <h3 className="text-xl font-bold text-blue-900 mb-4">How is this different from just running CI?</h3>
          <ul className="list-disc list-inside space-y-2 text-blue-800">
            <li><strong>CI tells you whether your tests passed.</strong> MergeProof asks: <em>do your tests actually give you confidence to merge this commit?</em></li>
            <li><strong>We add a risk score and ALLOW/BLOCK verdict</strong> on top of your existing tests.</li>
            <li><strong>We capture enough metadata</strong> for you to reproduce and compare audits over time.</li>
          </ul>
        </div>
        
        <p className="text-lg text-slate-700 mb-6">
          MergeProof is for small engineering teams and AI-heavy codebases that:
        </p>
        <ul className="list-disc list-inside space-y-3 text-slate-700 mb-6">
          <li>Rely on a growing test suite but don't fully trust it.</li>
          <li>Have AI agents or juniors pushing changes into critical services.</li>
          <li>Need defensible evidence when they say, "this branch is safe to ship."</li>
        </ul>
        <p className="text-lg font-semibold text-slate-900">
          If your main branch is one bad merge away from a fire drill, you're the right fit.
        </p>
      </section>

      {/* Section 2: Powerfully simple */}
      <section className="bg-slate-100 py-16">
        <div className="container mx-auto px-4">
          <h2 className="text-3xl font-bold text-slate-900 mb-4 text-center">Powerfully simple</h2>
          <p className="text-lg text-slate-700 mb-8 text-center max-w-3xl mx-auto">
            Three core capabilities that make MergeProof different from "just more CI":
          </p>

          <div className="grid md:grid-cols-3 gap-8 mb-12">
            <div className="bg-white p-6 rounded-lg shadow">
              <h3 className="text-xl font-bold text-slate-900 mb-4">🔍 Code & Test Health</h3>
              <ul className="list-disc list-inside space-y-2 text-slate-700">
                <li>Test suite pass/fail and flakiness signals</li>
                <li>Coverage and hotspot analysis (where implemented)</li>
                <li>Detection of brittle or high-risk test patterns</li>
                <li>Summary of test gaps impacting merge safety</li>
              </ul>
            </div>

            <div className="bg-white p-6 rounded-lg shadow">
              <h3 className="text-xl font-bold text-slate-900 mb-4">⚖️ Risk & Verdict Engine</h3>
              <ul className="list-disc list-inside space-y-2 text-slate-700">
                <li>Scalar risk score (0.0–1.0) for the audited commit</li>
                <li>ALLOW / NEEDS_REVIEW / BLOCK verdict</li>
                <li>Severity-tagged findings (e.g., HIGH/MED/LOW)</li>
                <li>Suggestions for hardening tests around high-risk areas</li>
              </ul>
            </div>

            <div className="bg-white p-6 rounded-lg shadow">
              <h3 className="text-xl font-bold text-slate-900 mb-4">📚 Reproducible Audit Trail</h3>
              <ul className="list-disc list-inside space-y-2 text-slate-700">
                <li>Client & engine commit IDs recorded for every run</li>
                <li>Environment metadata (Python version, platform, engine version)</li>
                <li>Machine-readable summary (<code className="bg-slate-100 px-1 rounded">summary.json</code>)</li>
                <li>Human-readable report (<code className="bg-slate-100 px-1 rounded">report.md</code>) you can share internally</li>
              </ul>
            </div>
          </div>
        </div>
      </section>

      {/* Section 3: What you get */}
      <section className="container mx-auto px-4 py-16">
        <h2 className="text-3xl font-bold text-slate-900 mb-8">The MergeProof Red-Flag Audit</h2>
          <p className="text-lg text-slate-700 mb-8">
            A focused engagement on <strong>one repo and branch</strong> (e.g., <code className="bg-slate-200 px-2 py-1 rounded">main</code> or <code className="bg-slate-200 px-2 py-1 rounded">production</code>):
          </p>

          <div className="grid md:grid-cols-2 gap-8 mb-8">
            <div className="bg-white p-6 rounded-lg shadow">
              <h3 className="text-xl font-bold text-slate-900 mb-4">1. Reproducible test & risk run</h3>
              <ul className="list-disc list-inside space-y-2 text-slate-700">
                <li>We clone your repo.</li>
                <li>Enforce a clean checkout of the target branch.</li>
                <li>Capture the exact <code className="bg-slate-100 px-1 rounded">client_commit</code> SHA we audited.</li>
                <li>Run your test harness and additional checks under the MergeProof engine.</li>
              </ul>
            </div>

            <div className="bg-white p-6 rounded-lg shadow">
              <h3 className="text-xl font-bold text-slate-900 mb-4">2. Risk score & verdict</h3>
              <ul className="list-disc list-inside space-y-2 text-slate-700">
                <li>Scalar <strong>risk score</strong> from 0.0 to 1.0.</li>
                <li>Human-meaning verdict:
                  <ul className="list-disc list-inside ml-4 mt-2">
                    <li><code className="bg-green-100 text-green-800 px-1 rounded">ALLOW</code> – tests and checks pass with no red flags.</li>
                    <li><code className="bg-yellow-100 text-yellow-800 px-1 rounded">NEEDS_REVIEW</code> – issues that require human judgment.</li>
                    <li><code className="bg-red-100 text-red-800 px-1 rounded">BLOCK</code> – we recommend you do <em>not</em> merge without fixes.</li>
                  </ul>
                </li>
              </ul>
            </div>

            <div className="bg-white p-6 rounded-lg shadow">
              <h3 className="text-xl font-bold text-slate-900 mb-4">3. Red-Flag report (5–10 pages)</h3>
              <ul className="list-disc list-inside space-y-2 text-slate-700">
                <li>Executive summary in plain language.</li>
                <li>Top <strong>N red flags</strong> with:
                  <ul className="list-disc list-inside ml-4 mt-2">
                    <li>Observed behavior</li>
                    <li>Why it matters</li>
                    <li>Suggested remediation</li>
                  </ul>
                </li>
                <li>Appendix with key metrics (test failures, hotspots, etc.).</li>
              </ul>
            </div>

            <div className="bg-white p-6 rounded-lg shadow">
              <h3 className="text-xl font-bold text-slate-900 mb-4">4. 60-minute debrief call</h3>
              <ul className="list-disc list-inside space-y-2 text-slate-700">
                <li>Walkthrough of the report.</li>
                <li>Q&A with your tech lead.</li>
                <li>Optional discussion of a follow-up audit after fixes.</li>
              </ul>
            </div>
          </div>

          <div className="bg-blue-50 border-l-4 border-blue-600 p-6 rounded">
            <p className="text-lg font-semibold text-slate-900">
              Pricing: From <strong className="text-blue-600">$1,000–$1,500</strong> per repo (depending on size and urgency).
            </p>
          </div>
        </div>
      </section>

      {/* Section 4: What You Receive */}
      <section className="bg-slate-50 py-16">
        <div className="container mx-auto px-4">
          <h2 className="text-3xl font-bold text-slate-900 mb-8">What You Receive</h2>
          <p className="text-lg text-slate-700 mb-8">
            Every MergeProof Red-Flag Audit includes:
          </p>

          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            <div className="bg-white p-6 rounded-lg border-l-4 border-blue-600">
              <strong className="block text-lg text-slate-900 mb-2">📄 Red-Flag Report (Markdown or PDF)</strong>
              <p className="text-slate-700 text-sm">
                Executive summary with risk score and verdict. Ranked findings with severity and impact. Pointers to files/tests involved in each finding.
              </p>
            </div>

            <div className="bg-white p-6 rounded-lg border-l-4 border-blue-600">
              <strong className="block text-lg text-slate-900 mb-2">🧪 Reproducibility Bundle</strong>
              <p className="text-slate-700 text-sm">
                <code className="bg-slate-100 px-1 rounded">summary.json</code> with metrics, risk, and findings. Trial index linking commit IDs, engine version, and logs. Instructions to rerun the audit on the same commit.
              </p>
            </div>

            <div className="bg-white p-6 rounded-lg border-l-4 border-blue-600">
              <strong className="block text-lg text-slate-900 mb-2">💻 Code & Test Recommendations</strong>
              <p className="text-slate-700 text-sm">
                Concrete suggestions for hardening tests (what to test, where to add coverage). Optional example patterns/snippets where appropriate.
              </p>
            </div>

            <div className="bg-white p-6 rounded-lg border-l-4 border-blue-600">
              <strong className="block text-lg text-slate-900 mb-2">📊 Optional: Before/After Comparison</strong>
              <p className="text-slate-700 text-sm">
                For clients who schedule a re-audit after fixes. Compare risk score and verdict before vs after changes.
              </p>
            </div>

            <div className="bg-white p-6 rounded-lg border-l-4 border-blue-600">
              <strong className="block text-lg text-slate-900 mb-2">💬 30-Day Q&A Support</strong>
              <p className="text-slate-700 text-sm">
                Email/Slack access for questions about findings and how to respond.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Section 5: Why MergeProof */}
      <section className="container mx-auto px-4 py-16">
        <h2 className="text-3xl font-bold text-slate-900 mb-8">
          Why teams use MergeProof instead of "just more CI"
        </h2>

        <div className="space-y-8">
          <div>
            <h3 className="text-2xl font-bold text-slate-900 mb-4">
              1. Pinned to a real commit and engine version
            </h3>
            <p className="text-slate-700 mb-4">
              Most CI logs are hard to reconstruct after the fact. MergeProof is designed for forensic reproducibility:
            </p>
            <ul className="list-disc list-inside space-y-2 text-slate-700 mb-4">
              <li>We record your <strong>client commit</strong> (<code className="bg-slate-100 px-1 rounded">client_commit</code> SHA).</li>
              <li>The <strong>engine commit and version</strong> that ran the audit.</li>
            </ul>
            <p className="text-slate-700 italic">
              You can always answer, <em>"What exactly did we test, and with what?"</em>
            </p>
          </div>

          <div>
            <h3 className="text-2xl font-bold text-slate-900 mb-4">
              2. Research-grade trial protocol
            </h3>
            <p className="text-slate-700 mb-4">
              We treat each audit as a <strong>trial</strong>:
            </p>
            <ul className="list-disc list-inside space-y-2 text-slate-700 mb-4">
              <li>Double-blind subject IDs (<code className="bg-slate-100 px-1 rounded">SUBJECT_CHARLIE</code>, <code className="bg-slate-100 px-1 rounded">SUBJECT_DELTA</code>, …) for internal research.</li>
              <li>A trial index file that links all artifacts.</li>
            </ul>
            <p className="text-slate-700">
              A separate <strong>scientific gate</strong> script verifies that <code className="bg-slate-100 px-1 rounded">summary.json</code>, environment logs, and aggregates agree on key fields. We run that gate before we deliver a report.
            </p>
          </div>

          <div>
            <h3 className="text-2xl font-bold text-slate-900 mb-4">
              3. Human-interpretable risk, not just raw logs
            </h3>
            <p className="text-slate-700 mb-4">
              CI gives you logs; MergeProof gives you a <strong>verdict + narrative</strong>:
            </p>
            <ul className="list-disc list-inside space-y-2 text-slate-700">
              <li>A single risk score to compare runs over time.</li>
              <li>A verdict you can use in process ("BLOCK", "NEEDS_REVIEW", "ALLOW").</li>
              <li>Findings framed in terms of operational, maintainability, and test integrity risk.</li>
            </ul>
          </div>
        </div>
      </section>

      {/* Section 6: How it works */}
      <section className="bg-slate-50 py-16">
        <div className="container mx-auto px-4">
          <h2 className="text-3xl font-bold text-slate-900 mb-8">How a Red-Flag Audit works</h2>
          
          <div className="grid md:grid-cols-2 gap-8">
            <div>
              <h3 className="text-xl font-bold text-slate-900 mb-4">Step 1 – Intake</h3>
              <p className="text-slate-700 mb-4">You answer a short form:</p>
              <ul className="list-disc list-inside space-y-2 text-slate-700">
                <li>Repo URL (GitHub, GitLab, or self-hosted).</li>
                <li>Target branch.</li>
                <li>How you currently run tests (command, env).</li>
                <li>Any areas you're particularly worried about.</li>
              </ul>
            </div>

            <div>
              <h3 className="text-xl font-bold text-slate-900 mb-4">Step 2 – Engine run</h3>
              <p className="text-slate-700 mb-4">We:</p>
              <ul className="list-disc list-inside space-y-2 text-slate-700">
                <li>Clone your repo into a dedicated workspace.</li>
                <li>Enforce a clean checkout and record commits.</li>
                <li>Run the MergeProof engine and capture metrics.</li>
                <li>Store everything in an internal trial index.</li>
              </ul>
            </div>

            <div>
              <h3 className="text-xl font-bold text-slate-900 mb-4">Step 3 – Analysis & report</h3>
              <p className="text-slate-700 mb-4">We review findings and assemble a Red-Flag report:</p>
              <ul className="list-disc list-inside space-y-2 text-slate-700">
                <li>1–2 pages executive summary.</li>
                <li>3–5 pages of prioritized findings.</li>
                <li>1–3 pages of metrics and appendices.</li>
              </ul>
            </div>

            <div>
              <h3 className="text-xl font-bold text-slate-900 mb-4">Step 4 – Debrief & next steps</h3>
              <p className="text-slate-700 mb-4">We meet with your team to:</p>
              <ul className="list-disc list-inside space-y-2 text-slate-700">
                <li>Walk the report.</li>
                <li>Answer questions.</li>
                <li>Discuss integration and follow-up audits.</li>
              </ul>
            </div>
          </div>
        </div>
      </section>

      {/* Section 7: Roadmap */}
      <section className="container mx-auto px-4 py-16">
        <h2 className="text-3xl font-bold text-slate-900 mb-8">Roadmap</h2>
        <p className="text-slate-700 mb-6">
          We're actively building:
        </p>
        <ul className="list-disc list-inside space-y-3 text-slate-700 mb-6">
          <li><strong>Self-serve CLI & CI integration</strong> – To let you run MergeProof in your own pipelines with a single config.</li>
          <li><strong>Multi-repo risk dashboards</strong> – To track risk scores and verdicts across services over time.</li>
          <li><strong>AI-assisted remediation suggestions</strong> – To propose candidate patches for some classes of findings.</li>
        </ul>
        <p className="text-slate-700">
          Today, MergeProof is delivered as a <strong>high-touch audit service</strong>. As we productize more of the engine, existing clients will have early access to self-serve features.
        </p>
      </section>

      {/* CTA Section */}
      <section className="bg-blue-600 text-white py-16">
        <div className="container mx-auto px-4 text-center">
          <h2 className="text-3xl font-bold mb-6">Ready to see MergeProof on your repo?</h2>
          <p className="text-xl mb-8">
            Start with a single Red-Flag Audit on your most critical codebase.
          </p>
          <a
            href="mailto:mergeproof@example.com?subject=Request%20a%20Red-Flag%20Audit"
            className="bg-white text-blue-600 px-8 py-3 rounded-lg font-semibold hover:bg-blue-50 transition inline-block"
          >
            Request a Red-Flag Audit
          </a>
          <p className="mt-6 text-blue-100">
            We'll reply within one business day with a quick scoping estimate, proposed start date, and sample engagement letter.
          </p>
        </div>
      </section>
    </div>
  );
}

