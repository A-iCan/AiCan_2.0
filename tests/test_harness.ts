// tests/test_harness.ts (optional but recommended)
import { Card, Rank, DealerRule } from '../src/types';
import { getAdvice } from '../src/lib/blackjack';

const c = (r: Rank): Card => ({ rank: r, suit: 'S' });

const cases = [
  { p:[c('T'),c('6')], d:c('T'), tc:0, rule:'s17', expect:'STAND', label:'16v10 @0' },
  { p:[c('T'),c('5')], d:c('T'), tc:4, rule:'s17', expect:'STAND', label:'15v10 @4' },
  { p:[c('T'),c('2')], d:c('3'), tc:2, rule:'s17', expect:'STAND', label:'12v3 @2' },
  { p:[c('T'),c('2')], d:c('2'), tc:3, rule:'s17', expect:'STAND', label:'12v2 @3' },
  { p:[c('9'),c('2')], d:c('A'), tc:1, rule:'s17', expect:'DOUBLE', label:'11vA @1' },
  { p:[c('5'),c('4')], d:c('2'), tc:1, rule:'s17', expect:'DOUBLE', label:'9v2 @1' },
  { p:[c('7'),c('2')], d:c('7'), tc:3, rule:'s17', expect:'DOUBLE', label:'9v7 @3' },
  { p:[c('6'),c('4')], d:c('T'), tc:4, rule:'s17', expect:'DOUBLE', label:'10v10 @4 (hard 10)' },
  { p:[c('T'),c('T')], d:c('6'), tc:4, rule:'s17', expect:'SPLIT', label:'T,T vs 6 @4' },
  { p:[c('T'),c('T')], d:c('5'), tc:6, rule:'s17', expect:'SPLIT', label:'T,T vs 5 @6' },
  { p:[c('T'),c('2')], d:c('4'), tc:1, rule:'s17', expect:'STAND', label:'12v4 @1 (BS=Stand, no dev)' },
  { p:[c('T'),c('2')], d:c('5'), tc:-2, rule:'s17', expect:'HIT', label:'12v5 @-2' },
  { p:[c('T'),c('2')], d:c('6'), tc:-1, rule:'s17', expect:'HIT', label:'12v6 @-1' },
  { p:[c('T'),c('3')], d:c('2'), tc:-1, rule:'s17', expect:'HIT', label:'13v2 @-1' },
  { p:[c('T'),c('3')], d:c('3'), tc:-2, rule:'s17', expect:'HIT', label:'13v3 @-2' },
  { p:[c('T'),c('6')], d:c('9'), tc:5, rule:'s17', expect:'SURRENDER', label:'16v9 @5 surrender' },
  // Basic Strategy tests
  { p:[c('A'),c('A')], d:c('T'), tc:0, rule:'s17', expect:'SPLIT', label:'A,A vs T always split' },
  { p:[c('8'),c('8')], d:c('A'), tc:0, rule:'s17', expect:'SPLIT', label:'8,8 vs A always split' },
  { p:[c('9'),c('9')], d:c('8'), tc:0, rule:'s17', expect:'SPLIT', label:'9,9 vs 8 split' },
  { p:[c('T'),c('T')], d:c('6'), tc:0, rule:'s17', expect:'STAND', label:'T,T vs 6 stand (BS)' },
];

let pass=0, fail=0;
for (const t of cases) {
  const got = getAdvice(t.p, t.d, t.tc, t.rule as DealerRule);
  if (got === t.expect) { 
    pass++; 
    console.log(`✅ ${t.label}`);
  } else { 
    fail++; 
    console.error(`❌ FAIL ${t.label}: got ${got} expected ${t.expect}`); 
  }
}

console.log(`\n=== Test Harness Results ===`);
console.log(`✅ Passed: ${pass}`);
console.log(`❌ Failed: ${fail}`);
console.log(`Total: ${pass + fail}`);

if (fail > 0) {
  console.error(`\n⚠️  ${fail} test(s) failed. Review failures above.`);
}

process.exit(fail ? 1 : 0);

