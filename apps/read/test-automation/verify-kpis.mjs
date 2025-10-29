#!/usr/bin/env node
// KPI Gate Verification - enforces P0/P1/P2 thresholds
import fs from 'node:fs';
import path from 'node:path';

const THRESHOLDS = {
  P0: {
    capture_rate: 95,           // % of assets successfully captured
    sync_error_rate: 5,         // max % sync errors
    render_time_p95: 30000,     // ms
    audio_parity: 100,          // % - audio count MUST equal image count
  },
  P1: {
    cost_per_story: 0.10,       // USD
    ctr: 3.0,                   // % click-through rate
    rpm: 5.0,                   // revenue per mille
  },
  P2: {
    watch_time_avg: 180,        // seconds
    thumbnail_conversion: 8.0,  // %
  }
};

function validateKPIs(expFile) {
  if (!fs.existsSync(expFile)) {
    console.error(`❌ Experiment file not found: ${expFile}`);
    process.exit(1);
  }

  const exp = JSON.parse(fs.readFileSync(expFile, 'utf8'));
  const kpis = exp.kpis || {};
  
  let violations = [];

  // P0 checks
  if (kpis.capture_rate !== undefined && kpis.capture_rate < THRESHOLDS.P0.capture_rate) {
    violations.push(`P0: capture_rate ${kpis.capture_rate}% < ${THRESHOLDS.P0.capture_rate}%`);
  }
  if (kpis.sync_error_rate !== undefined && kpis.sync_error_rate > THRESHOLDS.P0.sync_error_rate) {
    violations.push(`P0: sync_error_rate ${kpis.sync_error_rate}% > ${THRESHOLDS.P0.sync_error_rate}%`);
  }
  if (kpis.render_time_p95 !== undefined && kpis.render_time_p95 > THRESHOLDS.P0.render_time_p95) {
    violations.push(`P0: render_time_p95 ${kpis.render_time_p95}ms > ${THRESHOLDS.P0.render_time_p95}ms`);
  }
  
  // CRITICAL: Audio parity check - audio count MUST equal image count
  if (kpis.audio_count !== undefined && kpis.image_count !== undefined) {
    if (kpis.audio_count !== kpis.image_count) {
      violations.push(`P0 CRITICAL: audio_parity FAIL - audio:${kpis.audio_count} !== images:${kpis.image_count}`);
    }
  }

  // P1 checks
  if (kpis.cost_per_story !== undefined && kpis.cost_per_story > THRESHOLDS.P1.cost_per_story) {
    violations.push(`P1: cost_per_story $${kpis.cost_per_story} > $${THRESHOLDS.P1.cost_per_story}`);
  }
  if (kpis.ctr !== undefined && kpis.ctr < THRESHOLDS.P1.ctr) {
    violations.push(`P1: CTR ${kpis.ctr}% < ${THRESHOLDS.P1.ctr}%`);
  }
  if (kpis.rpm !== undefined && kpis.rpm < THRESHOLDS.P1.rpm) {
    violations.push(`P1: RPM $${kpis.rpm} < $${THRESHOLDS.P1.rpm}`);
  }

  // P2 checks
  if (kpis.watch_time_avg !== undefined && kpis.watch_time_avg < THRESHOLDS.P2.watch_time_avg) {
    violations.push(`P2: watch_time_avg ${kpis.watch_time_avg}s < ${THRESHOLDS.P2.watch_time_avg}s`);
  }
  if (kpis.thumbnail_conversion !== undefined && kpis.thumbnail_conversion < THRESHOLDS.P2.thumbnail_conversion) {
    violations.push(`P2: thumbnail_conversion ${kpis.thumbnail_conversion}% < ${THRESHOLDS.P2.thumbnail_conversion}%`);
  }

  if (violations.length > 0) {
    console.error('❌ KPI Gate Violations:');
    violations.forEach(v => console.error(`   ${v}`));
    process.exit(1);
  }

  console.log('✅ All KPI gates passed');
  console.log(JSON.stringify({ status: 'pass', kpis, thresholds: THRESHOLDS }, null, 2));
}

// CLI usage
if (import.meta.url === `file://${process.argv[1]}`) {
  const expFile = process.argv[2] || 'experiments/EXP_TRACK_B_CDP_CAPTURE_005.json';
  validateKPIs(expFile);
}
