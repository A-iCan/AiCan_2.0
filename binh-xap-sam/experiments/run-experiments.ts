#!/usr/bin/env ts-node
/**
 * Rapid Experimentation Runner
 *
 * Usage:
 *   npm run experiment:baseline           # Establish baseline metrics
 *   npm run experiment:test hyp-001       # Test single hypothesis
 *   npm run experiment:pipeline           # Run full pipeline
 *
 * Authority: Standard Operating Procedure v24.1
 * Philosophy: AI-speed iteration with zero-regression guardrails
 */

import {
  establishBaseline,
  runExperiment,
  rapidExperimentationPipeline,
  HYPOTHESIS_CATALOG,
  ExperimentMetrics,
} from './scientific-method-framework';

async function main() {
  const args = process.argv.slice(2);
  const command = args[0] || 'help';

  console.log(`\n╔════════════════════════════════════════════════════╗`);
  console.log(`║  AiCan Dev Scientific Method - BSX Experiments   ║`);
  console.log(`║  Authority: SOP v24.1 | Zero-Regression Gates    ║`);
  console.log(`╚════════════════════════════════════════════════════╝\n`);

  switch (command) {
    case 'baseline':
      await runBaselineCommand(args);
      break;

    case 'test':
      await runTestCommand(args);
      break;

    case 'pipeline':
      await runPipelineCommand(args);
      break;

    case 'list':
      listHypotheses();
      break;

    case 'help':
    default:
      printHelp();
      break;
  }
}

async function runBaselineCommand(args: string[]) {
  const samples = parseInt(args[1]) || 300;
  console.log(`Establishing baseline with ${samples} samples...\n`);

  const baseline = await establishBaseline(samples);

  // Save to file for future experiments
  const fs = await import('fs');
  fs.writeFileSync(
    './experiments/baseline-metrics.json',
    JSON.stringify(baseline, null, 2)
  );

  console.log(`\n✅ Baseline established and saved to experiments/baseline-metrics.json`);
}

async function runTestCommand(args: string[]) {
  const hypothesisId = args[1];
  const samples = parseInt(args[2]) || 300;

  if (!hypothesisId) {
    console.error(`❌ Error: Hypothesis ID required`);
    console.log(`Usage: npm run experiment:test <hypothesis-id> [samples]`);
    console.log(`Example: npm run experiment:test hyp-001-early-termination 300\n`);
    listHypotheses();
    return;
  }

  // Load baseline
  const fs = await import('fs');
  let baseline: ExperimentMetrics;
  try {
    const baselineData = fs.readFileSync('./experiments/baseline-metrics.json', 'utf-8');
    baseline = JSON.parse(baselineData);
    console.log(`✅ Loaded baseline from experiments/baseline-metrics.json\n`);
  } catch (e) {
    console.log(`⚠️  No baseline found. Establishing baseline first...\n`);
    baseline = await establishBaseline(samples);
    fs.writeFileSync(
      './experiments/baseline-metrics.json',
      JSON.stringify(baseline, null, 2)
    );
  }

  // Find hypothesis
  const hypothesis = HYPOTHESIS_CATALOG.find(h => h.id === hypothesisId);
  if (!hypothesis) {
    console.error(`❌ Error: Hypothesis '${hypothesisId}' not found`);
    listHypotheses();
    return;
  }

  // Run experiment
  const outcome = await runExperiment(hypothesis, baseline, samples);

  // Save result
  const resultPath = `./experiments/results-${hypothesisId}.json`;
  fs.writeFileSync(resultPath, JSON.stringify(outcome, null, 2));

  console.log(`\n✅ Experiment complete! Results saved to ${resultPath}`);
  console.log(`\n╔════════════════════════════════════════════════════╗`);
  console.log(`║  VERDICT: ${outcome.verdict.padEnd(39)}║`);
  console.log(`║  ${outcome.reasoning.slice(0, 48).padEnd(48)}║`);
  console.log(`╚════════════════════════════════════════════════════╝\n`);
}

async function runPipelineCommand(args: string[]) {
  const samples = parseInt(args[1]) || 300;

  console.log(`Running full experimentation pipeline with ${samples} samples per experiment...\n`);

  // Load or establish baseline
  const fs = await import('fs');
  let baseline: ExperimentMetrics;
  try {
    const baselineData = fs.readFileSync('./experiments/baseline-metrics.json', 'utf-8');
    baseline = JSON.parse(baselineData);
    console.log(`✅ Loaded baseline from experiments/baseline-metrics.json\n`);
  } catch (e) {
    console.log(`⚠️  No baseline found. Establishing baseline first...\n`);
    baseline = await establishBaseline(samples);
    fs.writeFileSync(
      './experiments/baseline-metrics.json',
      JSON.stringify(baseline, null, 2)
    );
  }

  // Run pipeline
  const outcomes = await rapidExperimentationPipeline(baseline, HYPOTHESIS_CATALOG, samples);

  // Save results
  const resultsPath = './experiments/pipeline-results.json';
  fs.writeFileSync(resultsPath, JSON.stringify(outcomes, null, 2));

  console.log(`\n✅ Pipeline complete! Results saved to ${resultsPath}`);

  // Summary table
  console.log(`\n╔═══════════════════════════════════════════════════════════════════╗`);
  console.log(`║  EXPERIMENTATION PIPELINE RESULTS                                 ║`);
  console.log(`╠═══════════════════════════════════════════════════════════════════╣`);

  for (const outcome of outcomes) {
    const hypothesis = HYPOTHESIS_CATALOG.find(h => h.id === outcome.hypothesisId);
    if (!hypothesis) continue;

    const roiDelta = outcome.improvement.roiDelta >= 0
      ? `+${outcome.improvement.roiDelta.toFixed(2)}pp`
      : `${outcome.improvement.roiDelta.toFixed(2)}pp`;

    const latencyDelta = outcome.improvement.latencyDelta >= 0
      ? `+${outcome.improvement.latencyDelta.toFixed(0)}ms`
      : `${outcome.improvement.latencyDelta.toFixed(0)}ms`;

    console.log(`║  ${outcome.verdict.padEnd(10)} │ ${hypothesis.name.slice(0, 28).padEnd(28)} │ ${roiDelta.padEnd(8)} │ ${latencyDelta.padEnd(8)} ║`);
  }

  console.log(`╚═══════════════════════════════════════════════════════════════════╝\n`);

  // Deployment recommendation
  const keepVerdicts = outcomes.filter(o => o.verdict === 'KEEP');
  if (keepVerdicts.length > 0) {
    const best = keepVerdicts[0];
    const hypothesis = HYPOTHESIS_CATALOG.find(h => h.id === best.hypothesisId);
    console.log(`\n🚀 DEPLOYMENT RECOMMENDATION:`);
    console.log(`   Deploy: ${hypothesis?.name}`);
    console.log(`   Expected: ${hypothesis?.expectedImprovement}`);
    console.log(`   Measured: +${best.improvement.roiDelta.toFixed(2)}pp ROI, ${best.improvement.latencyDelta.toFixed(0)}ms latency\n`);
  } else {
    console.log(`\n⚠️  No KEEP verdicts found. Best candidate:`);
    const best = outcomes[0];
    const hypothesis = HYPOTHESIS_CATALOG.find(h => h.id === best.hypothesisId);
    console.log(`   ${hypothesis?.name}: ${best.verdict}`);
    console.log(`   ${best.reasoning}\n`);
  }
}

function listHypotheses() {
  console.log(`\n╔═══════════════════════════════════════════════════════════════════╗`);
  console.log(`║  HYPOTHESIS CATALOG                                               ║`);
  console.log(`╠═══════════════════════════════════════════════════════════════════╣`);

  for (const hyp of HYPOTHESIS_CATALOG) {
    console.log(`║  ${hyp.id.padEnd(30)} │ ${hyp.priority.padEnd(3)} │ ${hyp.estimatedEffort.padEnd(10)} ║`);
    console.log(`║     ${hyp.name.padEnd(60)}║`);
    console.log(`║     Expected: ${hyp.expectedImprovement.padEnd(50)}║`);
    console.log(`╠═══════════════════════════════════════════════════════════════════╣`);
  }

  console.log(`╚═══════════════════════════════════════════════════════════════════╝\n`);
}

function printHelp() {
  console.log(`USAGE:`);
  console.log(`  npm run experiment:baseline [samples]        Establish baseline (default: 300 samples)`);
  console.log(`  npm run experiment:test <id> [samples]       Test single hypothesis`);
  console.log(`  npm run experiment:pipeline [samples]        Run full pipeline`);
  console.log(`  npm run experiment:list                      List all hypotheses`);
  console.log(``);
  console.log(`EXAMPLES:`);
  console.log(`  npm run experiment:baseline 500              Run 500 games for baseline`);
  console.log(`  npm run experiment:test hyp-001 300          Test early termination hypothesis`);
  console.log(`  npm run experiment:pipeline 1000             Full pipeline with 1000 samples each`);
  console.log(``);
  console.log(`HYPOTHESIS IDS:`);
  HYPOTHESIS_CATALOG.forEach(h => {
    console.log(`  ${h.id.padEnd(35)} ${h.name}`);
  });
  console.log(``);
}

// Run main
main().catch(console.error);
