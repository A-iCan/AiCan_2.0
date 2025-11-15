/**
 * TASK 006: Vietnamese Variant Rules Tests
 *
 * Validates doubled middle royalties and scoop bonus
 */

import { Card } from '../types.js';
import { DefaultRules, VietnameseRules } from '../rules.js';
import { scoreVsOpponent } from '../score.js';

describe('Vietnamese Rules - Doubled Middle Royalties', () => {
  test('Middle royalties are doubled compared to back royalties', () => {
    // Setup: Player has trips in middle, opponent has high cards everywhere
    const myBack: Card[] = ['AS','AH','AD','KS','KH']; // Full house AAA KK
    const myMid: Card[] = ['QS','QH','QD','JC','TC']; // Trips QQQ
    const myFront: Card[] = ['9C','8C','7C']; // High card

    const oppBack: Card[] = ['6S','5S','4S','3S','2D']; // High card
    const oppMid: Card[] = ['KC','QC','JH','TH','9H']; // High card
    const oppFront: Card[] = ['8H','7H','6H']; // High card

    // Score with Vietnamese rules
    const vnScore = scoreVsOpponent(
      myBack, myMid, myFront,
      oppBack, oppMid, oppFront,
      VietnameseRules
    );

    // Score with default rules
    const defaultScore = scoreVsOpponent(
      myBack, myMid, myFront,
      oppBack, oppMid, oppFront,
      DefaultRules
    );

    console.log(`Vietnamese rules score: ${vnScore}`);
    console.log(`Default rules score: ${defaultScore}`);

    // Vietnamese score should be higher due to doubled middle royalties
    expect(vnScore).toBeGreaterThan(defaultScore);
  });

  test('Vietnamese scoop bonus is 6 points', () => {
    expect(VietnameseRules.scoopBonus).toBe(6);
  });

  test('Default scoop bonus is 0 points', () => {
    expect(DefaultRules.scoopBonus).toBe(0);
  });

  test('Symmetry law still holds with Vietnamese rules', () => {
    const handA: Card[] = ['AS','KS','QS','JS','TS','9H','8H','7H','6H','5H','4C','3C','2C'];
    const handB: Card[] = ['AH','KH','QH','JH','TH','9D','8D','7D','6D','5D','4D','3D','2D'];

    const splitA = {
      back: handA.slice(0, 5),
      mid: handA.slice(5, 10),
      front: handA.slice(10, 13)
    };

    const splitB = {
      back: handB.slice(0, 5),
      mid: handB.slice(5, 10),
      front: handB.slice(10, 13)
    };

    const scoreAB = scoreVsOpponent(
      splitA.back, splitA.mid, splitA.front,
      splitB.back, splitB.mid, splitB.front,
      VietnameseRules
    );

    const scoreBA = scoreVsOpponent(
      splitB.back, splitB.mid, splitB.front,
      splitA.back, splitA.mid, splitA.front,
      VietnameseRules
    );

    // Symmetry: Score(A,B) + Score(B,A) = 0
    expect(scoreAB + scoreBA).toBe(0);
  });
});
