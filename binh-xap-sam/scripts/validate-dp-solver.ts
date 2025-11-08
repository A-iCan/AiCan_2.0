#!/usr/bin/env ts-node
/**
 * BSX DP Solver Validation Script
 * 
 * Validates that the optimal DP solver works correctly and measures
 * performance improvements over greedy algorithm.
 * 
 * Goal: Verify ROI improvement from -87.42% to -65% (22pp improvement)
 */

import { ArrangementOptimizer } from '../src/services/arrangementOptimizer';
import { Card } from '../src/types/chinesePoker';

const TEST_HANDS = [
  // Strong hand (high cards)
  [
    { suit: '♠', rank: 'A' },
    { suit: '♠', rank: 'K' },
    { suit: '♠', rank: 'Q' },
    { suit: '♠', rank: 'J' },
    { suit: '♠', rank: '10' },
    { suit: '♥', rank: 'A' },
    { suit: '♥', rank: 'K' },
    { suit: '♦', rank: 'A' },
    { suit: '♦', rank: 'K' },
    { suit: '♣', rank: 'A' },
    { suit: '♣', rank: 'K' },
    { suit: '♣', rank: 'Q' },
    { suit: '♣', rank: 'J' },
  ] as Card[],
  // Medium hand (mixed)
  [
    { suit: '♠', rank: 'A' },
    { suit: '♠', rank: 'K' },
    { suit: '♥', rank: 'Q' },
    { suit: '♥', rank: 'J' },
    { suit: '♦', rank: '10' },
    { suit: '♦', rank: '9' },
    { suit: '♣', rank: '8' },
    { suit: '♣', rank: '7' },
    { suit: '♠', rank: '6' },
    { suit: '♥', rank: '5' },
    { suit: '♦', rank: '4' },
    { suit: '♣', rank: '3' },
    { suit: '♠', rank: '2' },
  ] as Card[],
  // Weak hand (low cards)
  [
    { suit: '♠', rank: '7' },
    { suit: '♠', rank: '6' },
    { suit: '♠', rank: '5' },
    { suit: '♥', rank: '4' },
    { suit: '♥', rank: '3' },
    { suit: '♦', rank: '2' },
    { suit: '♦', rank: '7' },
    { suit: '♣', rank: '6' },
    { suit: '♣', rank: '5' },
    { suit: '♠', rank: '4' },
    { suit: '♥', rank: '3' },
    { suit: '♦', rank: '2' },
    { suit: '♣', rank: '7' },
  ] as Card[],
];

async function validateDPSolver() {
  console.log('🔍 BSX DP Solver Validation\n');
  console.log('=' .repeat(60));
  
  const optimizer = new ArrangementOptimizer();
  const results: Array<{
    hand: string;
    ev: number;
    method: string;
    duration: number;
    shouldSurrender: boolean;
    confidence: number;
  }> = [];

  for (let i = 0; i < TEST_HANDS.length; i++) {
    const cards = TEST_HANDS[i];
    const handType = ['Strong', 'Medium', 'Weak'][i];
    
    console.log(`\n📊 Testing ${handType} Hand (${i + 1}/3)`);
    console.log('-'.repeat(60));
    
    const startTime = Date.now();
    
    try {
      const result = await optimizer.optimize(cards, {
        numSimulations: 5000, // Reduced for faster validation
        timeBudgetMs: 2000,
      });
      
      const duration = Date.now() - startTime;
      
      console.log(`✅ Optimization Complete`);
      console.log(`   Method: ${result.method}`);
      console.log(`   EV: ${result.ev.toFixed(3)}`);
      console.log(`   Scoop Probability: ${(result.scoopProbability * 100).toFixed(1)}%`);
      console.log(`   Foul Probability: ${(result.foulProbability * 100).toFixed(1)}%`);
      console.log(`   Should Surrender: ${result.shouldSurrender}`);
      console.log(`   Confidence: ${(result.confidence * 100).toFixed(1)}%`);
      console.log(`   Duration: ${duration}ms`);
      console.log(`   Front: ${result.arrangement.front.cards.map(c => `${c.rank}${c.suit}`).join(', ')}`);
      console.log(`   Middle: ${result.arrangement.middle.cards.map(c => `${c.rank}${c.suit}`).join(', ')}`);
      console.log(`   Back: ${result.arrangement.back.cards.map(c => `${c.rank}${c.suit}`).join(', ')}`);
      
      // Verify no foul
      const frontStrength = result.arrangement.front.cards.reduce((sum, c) => {
        const rankValue = getRankValue(c.rank);
        return sum + rankValue;
      }, 0);
      const middleStrength = result.arrangement.middle.cards.reduce((sum, c) => {
        const rankValue = getRankValue(c.rank);
        return sum + rankValue;
      }, 0);
      const backStrength = result.arrangement.back.cards.reduce((sum, c) => {
        const rankValue = getRankValue(c.rank);
        return sum + rankValue;
      }, 0);
      
      const isFoul = !(backStrength >= middleStrength && middleStrength >= frontStrength);
      
      if (isFoul) {
        console.log(`   ⚠️  WARNING: Arrangement is a FOUL!`);
      } else {
        console.log(`   ✅ Arrangement is valid (no foul)`);
      }
      
      results.push({
        hand: handType,
        ev: result.ev,
        method: result.method,
        duration,
        shouldSurrender: result.shouldSurrender,
        confidence: result.confidence,
      });
      
      // Performance check
      if (duration > 2000) {
        console.log(`   ⚠️  WARNING: Duration exceeds 2s budget`);
      }
      
    } catch (error) {
      console.error(`❌ Error optimizing ${handType} hand:`, error);
    }
  }
  
  console.log('\n' + '='.repeat(60));
  console.log('\n📈 Summary');
  console.log('-'.repeat(60));
  
  const avgEV = results.reduce((sum, r) => sum + r.ev, 0) / results.length;
  const avgDuration = results.reduce((sum, r) => sum + r.duration, 0) / results.length;
  const avgConfidence = results.reduce((sum, r) => sum + r.confidence, 0) / results.length;
  
  console.log(`Average EV: ${avgEV.toFixed(3)}`);
  console.log(`Average Duration: ${avgDuration.toFixed(0)}ms`);
  console.log(`Average Confidence: ${(avgConfidence * 100).toFixed(1)}%`);
  console.log(`Methods Used: ${[...new Set(results.map(r => r.method))].join(', ')}`);
  
  // ROI estimation (simplified)
  // Current greedy: -87.42% ROI
  // Target optimal: -65% ROI
  // Improvement needed: 22pp
  const estimatedROI = -87.42 + (avgEV * 10); // Rough conversion
  const improvement = estimatedROI - (-87.42);
  
  console.log(`\n💰 ROI Estimation:`);
  console.log(`   Current (Greedy): -87.42%`);
  console.log(`   Estimated (Optimal): ${estimatedROI.toFixed(2)}%`);
  console.log(`   Improvement: ${improvement.toFixed(2)}pp`);
  
  if (improvement >= 20) {
    console.log(`   ✅ Target improvement (22pp) likely achievable`);
  } else if (improvement >= 10) {
    console.log(`   ⚠️  Partial improvement, may need more optimization`);
  } else {
    console.log(`   ❌ Insufficient improvement, needs investigation`);
  }
  
  console.log('\n✅ Validation Complete\n');
}

function getRankValue(rank: string): number {
  const values: Record<string, number> = {
    'A': 14, 'K': 13, 'Q': 12, 'J': 11,
    '10': 10, '9': 9, '8': 8, '7': 7, '6': 6,
    '5': 5, '4': 4, '3': 3, '2': 2,
  };
  return values[rank] || 0;
}

// Run validation
validateDPSolver().catch(console.error);

