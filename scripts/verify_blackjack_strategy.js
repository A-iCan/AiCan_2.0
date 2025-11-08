#!/usr/bin/env node
/**
 * Rejects PR if any (player,dealer) advice deviates from the canonical S17+I18 map.
 * Strategy tables live in src/lib/blackjack.ts; canonical map duplicated in scripts/strategy_canonical.json
 */
const fs = require('fs');

const canonical = JSON.parse(fs.readFileSync('scripts/strategy_canonical.json', 'utf8'));
const produced  = JSON.parse(fs.readFileSync('scripts/strategy_produced.json', 'utf8'));

// Simple diff
let diffs = [];
for (const k of Object.keys(canonical)) {
  const exp = canonical[k];
  const got = produced[k];
  if (got !== exp) diffs.push({k, exp, got});
}

if (diffs.length) {
  console.error('❌ Strategy mismatch. First 10 diffs:\n', diffs.slice(0,10));
  process.exit(1);
}
console.log('✅ Strategy invariants satisfied.');

