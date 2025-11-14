// packages/engine/src/conformance.spec.ts
import { describe, it, expect } from 'vitest';
import { isLegalArrangement } from './legality';
import { Card } from './types';

function cs(xs: [number,string][]): Card[] { 
  return xs.map(([r,s])=>({ r: r as any, s: s as any })); 
}

describe('Conformance Tests: Legality Engine', () => {
  
  // Golden Test: Pair-kicker false-foul (from CG analysis)
  it('Front QQx vs Middle QQxxx with worse kickers is legal', () => {
    const front = cs([[12,'H'],[12,'D'],[14,'C']]); // Q,Q,A
    const middle = cs([[12,'S'],[12,'C'],[7,'C'],[4,'D'],[2,'S']]); // Q,Q,7,4,2
    const back = cs([[14,'H'],[13,'H'],[11,'H'],[10,'H'],[9,'H']]); // A,K,J,T,9 flush
    expect(isLegalArrangement({ back, middle, front })).toBe(true);
  });

  // Golden Test: Trips rank bridge (from CG analysis)
  it('Front 999 vs Middle trips 888 is foul', () => {
    const front = cs([[9,'C'],[9,'D'],[9,'S']]); // 9,9,9
    const middle = cs([[8,'C'],[8,'D'],[8,'S'],[2,'H'],[3,'D']]); // 8,8,8,2,3
    const back = cs([[14,'H'],[13,'H'],[11,'H'],[10,'H'],[9,'H']]); // A,K,J,T,9 flush
    expect(isLegalArrangement({ back, middle, front })).toBe(false);
  });

  // Test: Back must be >= Middle
  it('Back flush < Middle straight flush is foul', () => {
    const back = cs([[14,'H'],[13,'H'],[11,'H'],[10,'H'],[9,'H']]); // A-K-J-T-9 flush
    const middle = cs([[14,'S'],[13,'S'],[12,'S'],[11,'S'],[10,'S']]); // A-K-Q-J-T straight flush
    const front = cs([[2,'C'],[3,'C'],[4,'C']]); // 2,3,4 high
    expect(isLegalArrangement({ back, middle, front })).toBe(false);
  });

  // Test: Middle trips >= Front trips (rank comparison)
  it('Middle trips 888 >= Front trips 777 is legal', () => {
    const back = cs([[14,'H'],[13,'H'],[11,'H'],[10,'H'],[9,'H']]); // Strong back
    const middle = cs([[8,'C'],[8,'D'],[8,'S'],[2,'H'],[3,'D']]); // 8,8,8
    const front = cs([[7,'C'],[7,'D'],[7,'S']]); // 7,7,7
    expect(isLegalArrangement({ back, middle, front })).toBe(true);
  });

  // Test: Middle pair >= Front pair (rank comparison)
  it('Middle pair KK >= Front pair QQ is legal', () => {
    const back = cs([[14,'H'],[13,'H'],[11,'H'],[10,'H'],[9,'H']]); // Strong back
    const middle = cs([[13,'C'],[13,'D'],[7,'S'],[4,'H'],[2,'D']]); // K,K,7,4,2
    const front = cs([[12,'C'],[12,'D'],[14,'S']]); // Q,Q,A
    expect(isLegalArrangement({ back, middle, front })).toBe(true);
  });

  // Test: Front high allows any middle
  it('Front high card allows any middle hand', () => {
    const back = cs([[14,'H'],[13,'H'],[11,'H'],[10,'H'],[9,'H']]); // Strong back
    const middle = cs([[8,'C'],[8,'D'],[8,'S'],[2,'H'],[3,'D']]); // Trips
    const front = cs([[2,'C'],[3,'D'],[4,'S']]); // High card
    expect(isLegalArrangement({ back, middle, front })).toBe(true);
  });
});
