// tests/harness.ts
import { CASES, Case } from './matrix.js';
import { Rank } from '../lib/types.js';
import {
  createCard, getBestAction, calculateTrueCount,
} from '../lib/blackjack.js';
import type { GameRules } from '../lib/types.js';

import fs from 'node:fs';
import path from 'node:path';

type Rules = GameRules;

const RULES: Rules = {
  decks: 6, 
  dealerStandsOnSoft17: true, 
  doubleAfterSplit: true,
  surrender: 'late', 
  shuffleType: 'Shoe'
};

function toCards(r: Rank[]) { 
  return r.map(createCard); 
}

function runOne(c: Case) {
  const player = toCards(c.player);
  const dealer = [createCard(c.dealer)];
  const action = getBestAction(player, dealer, c.tc, RULES);
  return { label: c.label, action };
}

function runSuite() {
  const out = CASES.map(runOne);
  return out;
}

// --- Snapshot gate ---
const SNAP = path.join(process.cwd(), 'tests', 'baseline.snapshot.json');
const WRITE = process.argv.includes('--write-baseline');

const results = runSuite();

if (WRITE || !fs.existsSync(SNAP)) {
  fs.writeFileSync(SNAP, JSON.stringify(results, null, 2));
  console.log('✅ Wrote baseline snapshot:', SNAP);
  process.exit(0);
}

const baseline = JSON.parse(fs.readFileSync(SNAP, 'utf8')) as ReturnType<typeof runSuite>;

let failed = 0;
results.forEach((r, i) => {
  const b = baseline[i];
  if (!b || b.label !== r.label || b.action !== r.action) {
    failed++;
    console.error(`❌ ${r.label}\n  expected: ${b?.action}\n  actual:   ${r.action}`);
  }
});

if (failed) {
  console.error(`\n❌ CRITICAL: ${failed} regression(s) detected.`);
  process.exit(1);
}

console.log(`✅ PASS: ${results.length} checks, 0 regression`);

