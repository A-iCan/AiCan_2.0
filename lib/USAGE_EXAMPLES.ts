/**
 * PRACTICAL USAGE EXAMPLES
 * Real-world scenarios demonstrating the enhanced blackjack engine
 */

import {
  analyzeHand,
  getBettingRecommendation,
  calculateTrueCount,
  getBasicStrategyAction,
  SessionStatisticsTracker,
} from './blackjack-enhanced';

import type { Card, GameRules } from './types';

// ============================================================================
// EXAMPLE 1: CRITICAL DECISION - HARD 16 VS 10
// ============================================================================

export function example1_Hard16vs10() {
  console.log('\n=== EXAMPLE 1: Hard 16 vs 10 (Most Important Blackjack Decision) ===\n');

  const rules: GameRules = {
    decks: 6,
    dealerStandsOnSoft17: true,
    doubleAfterSplit: true,
    surrender: 'late',
    shuffleType: 'Shoe',
  };

  const playerHand: Card[] = [
    { rank: 'T' as any, value: 10 },
    { rank: '6' as any, value: 6 },
  ];

  const dealerCard: Card = { rank: 'T' as any, value: 10 };

  // Scenario A: Negative count (house edge)
  console.log('SCENARIO A: Negative Count (TC = -1.5)');
  let tc = -1.5;
  let analysis = analyzeHand(playerHand, dealerCard, tc, 20, rules);
  let betting = getBettingRecommendation(20, tc, analysis.playerEdge, 156);

  console.log(`  True Count: ${tc}`);
  console.log(`  Recommendation: ${analysis.bestAction}`);
  console.log(`  Deviation Active: ${analysis.deviationActive ? 'YES' : 'NO'}`);
  console.log(`  EV: ${analysis.ev} (Player edge: ${analysis.playerEdge}%)`);
  console.log(`  Bet Strategy: ${betting.strategy}`);
  console.log(`  Recommended Bet: $${betting.recommendedBet} (${betting.kellyCriterion.toFixed(2)}x Kelly)`);
  console.log(`  → BASIC STRATEGY: HIT (house edge too high at TC<0)\n`);

  // Scenario B: Neutral count (basic strategy)
  console.log('SCENARIO B: Neutral Count (TC = 0.0)');
  tc = 0.0;
  analysis = analyzeHand(playerHand, dealerCard, tc, 20, rules);
  betting = getBettingRecommendation(20, tc, analysis.playerEdge, 156);

  console.log(`  True Count: ${tc}`);
  console.log(`  Recommendation: ${analysis.bestAction}`);
  console.log(`  Deviation Active: ${analysis.deviationActive ? 'YES' : 'NO'}`);
  console.log(`  EV: ${analysis.ev}`);
  console.log(`  → ILLUSTRIOUS 18 TRIGGERS: TC≥0 → STAND instead of HIT`);
  console.log(`  → Advantage vs basic strategy: +${(analysis.evVsBasicStrategy * 100).toFixed(2)}%\n`);

  // Scenario C: Positive count (strong deviation)
  console.log('SCENARIO C: Positive Count (TC = +3.0)');
  tc = 3.0;
  analysis = analyzeHand(playerHand, dealerCard, tc, 20, rules);
  betting = getBettingRecommendation(20, tc, analysis.playerEdge, 156);

  console.log(`  True Count: ${tc}`);
  console.log(`  Recommendation: ${analysis.bestAction}`);
  console.log(`  Deviation Key: ${analysis.deviationKey}`);
  console.log(`  EV: ${analysis.ev}`);
  console.log(`  Player Edge: ${analysis.playerEdge}%`);
  console.log(`  Betting Strategy: ${betting.strategy}`);
  console.log(`  Recommended Bet: $${betting.recommendedBet}`);
  console.log(`  → AGGRESSIVE PLAY: Higher bet size, follow deviation\n`);
}

// ============================================================================
// EXAMPLE 2: OPTIMAL BETTING WITH KELLY CRITERION
// ============================================================================

export function example2_KellyBetting() {
  console.log('\n=== EXAMPLE 2: Kelly Criterion Betting Optimization ===\n');

  const baseUnitBet = 25; // $25 per unit

  console.log('True Count Progression Throughout Shoe:\n');
  console.log('TC\tEdge\tKelly\tFlat\tAggr\tKelly\tStrategy');
  console.log('---\t----\t-----\t----\t----\t-----\t--------');

  const trueCounts = [-3, -2, -1, 0, 1, 2, 3, 4, 5];

  for (const tc of trueCounts) {
    // EV increases ~0.5% per true count point
    const playerEdge = tc * 0.50;

    const betting = getBettingRecommendation(baseUnitBet, tc, playerEdge, 156);

    const tcStr = tc.toFixed(1);
    const edgeStr = `${playerEdge > 0 ? '+' : ''}${playerEdge.toFixed(2)}%`;
    const kellyStr = betting.kellyCriterion.toFixed(2);
    const flatStr = `$${betting.flatBettingBet}`;
    const aggrStr = `$${betting.aggressiveBet.toFixed(0)}`;
    const recStr = `$${betting.recommendedBet.toFixed(0)}`;

    console.log(`${tcStr}\t${edgeStr}\t${kellyStr}\t${flatStr}\t${aggrStr}\t${recStr}\t${betting.strategy}`);
  }

  console.log('\nKey Insights:');
  console.log('• TC<-2: House edge >1%, consider leaving table');
  console.log('• TC -1 to +1: Minimal edge, flat betting ($25)');
  console.log('• TC +1 to +3: Growing advantage, increase bets progressively');
  console.log('• TC>+3: Strong player advantage, maximize legal bet spread');
}

// ============================================================================
// EXAMPLE 3: SESSION TRACKING & STATISTICS
// ============================================================================

export function example3_SessionTracking() {
  console.log('\n=== EXAMPLE 3: Complete Session Tracking ===\n');

  const rules: GameRules = {
    decks: 6,
    dealerStandsOnSoft17: true,
    doubleAfterSplit: true,
    surrender: 'late',
    shuffleType: 'Shoe',
  };

  const sessionStats = new SessionStatisticsTracker();

  // Simulate a realistic 20-hand session
  const hands = [
    // Hand 1: Hard 16 vs 10, TC=0, bet $25, WIN, basic strategy correct
    { action: 'WIN', wagered: 25, won: 50, tc: 0.0, correct: true, devAvail: true, devUsed: true },
    // Hand 2: Pair 8s vs T, TC=0.5, bet $25, WIN, basic strategy correct
    { action: 'WIN', wagered: 25, won: 50, tc: 0.5, correct: true, devAvail: false, devUsed: false },
    // Hand 3: Hard 12 vs 4, TC=-0.5, bet $20, LOSS, basic strategy correct
    { action: 'LOSS', wagered: 20, won: 0, tc: -0.5, correct: true, devAvail: false, devUsed: false },
    // Hand 4: Soft 18 vs 5, TC=1.0, bet $30, WIN, deviation available, player used it
    { action: 'WIN', wagered: 30, won: 60, tc: 1.0, correct: true, devAvail: true, devUsed: true },
    // Hand 5: Hard 10 vs 10, TC=2.5, bet $40, WIN, deviation correct
    { action: 'WIN', wagered: 40, won: 80, tc: 2.5, correct: true, devAvail: true, devUsed: true },
    // Hand 6: Pair 10s vs 5, TC=3.0, bet $45, WIN, I18 split deviation
    { action: 'WIN', wagered: 45, won: 90, tc: 3.0, correct: true, devAvail: true, devUsed: true },
    // Hand 7: Hard 15 vs 10, TC=1.5, bet $25, PUSH, basic strategy correct
    { action: 'PUSH', wagered: 25, won: 25, tc: 1.5, correct: true, devAvail: false, devUsed: false },
    // Hand 8: Hard 17 vs 7, TC=0.8, bet $25, WIN, basic strategy correct
    { action: 'WIN', wagered: 25, won: 50, tc: 0.8, correct: true, devAvail: false, devUsed: false },
    // Hand 9: Hard 12 vs 3, TC=2.2, bet $35, WIN, deviation available and used
    { action: 'WIN', wagered: 35, won: 70, tc: 2.2, correct: true, devAvail: true, devUsed: true },
    // Hand 10: Soft 19 vs 6, TC=1.8, bet $30, WIN, basic strategy correct
    { action: 'WIN', wagered: 30, won: 60, tc: 1.8, correct: true, devAvail: false, devUsed: false },
  ];

  console.log('Recording 10 hands...\n');
  for (let i = 0; i < hands.length; i++) {
    const hand = hands[i];
    sessionStats.recordHand(
      hand.action as any,
      hand.wagered,
      hand.won,
      hand.tc,
      hand.correct,
      hand.devAvail,
      hand.devUsed
    );
  }

  const stats = sessionStats.getStatistics();

  console.log('SESSION RESULTS:');
  console.log('================');
  console.log(`Total Hands: ${stats.totalHands}`);
  console.log(`Wins: ${stats.wins} | Losses: ${stats.losses} | Pushes: ${stats.pushes}`);
  console.log(`Win Rate: ${(stats.winRate * 100).toFixed(1)}%`);
  console.log('');
  console.log('STRATEGY COMPLIANCE:');
  console.log(`Total Decisions: ${stats.totalDecisions}`);
  console.log(`Correct Decisions: ${stats.correctDecisions}`);
  console.log(`Compliance Rate: ${(stats.complianceRate * 100).toFixed(1)}%`);
  console.log('');
  console.log('DEVIATION PERFORMANCE:');
  console.log(`Deviations Available: ${stats.deviationAvailable}`);
  console.log(`Deviations Followed: ${stats.deviationFollowed}`);
  console.log(`Deviation Accuracy: ${stats.deviationAccuracy.toFixed(1)}%`);
  console.log('');
  console.log('FINANCIAL METRICS:');
  console.log(`Total Wagered: $${stats.totalWagered}`);
  console.log(`Total Winnings: $${stats.totalWinnings}`);
  console.log(`Net Profit: $${stats.netProfit}`);
  console.log(`ROI: ${stats.roi.toFixed(2)}%`);
  console.log('');
  console.log('SHOE PENETRATION:');
  console.log(`Penetration: ${stats.penetration.toFixed(1)}% (cards dealt)`);
  console.log(`Latest True Counts: ${stats.trueCountTrend.slice(-5).map(tc => tc.toFixed(1)).join(', ')}`);
}

// ============================================================================
// EXAMPLE 4: HAND-BY-HAND DECISION ANALYSIS
// ============================================================================

export function example4_HandAnalysisSequence() {
  console.log('\n=== EXAMPLE 4: Hand-by-Hand Analysis ===\n');

  const rules: GameRules = {
    decks: 6,
    dealerStandsOnSoft17: true,
    doubleAfterSplit: true,
    surrender: 'late',
    shuffleType: 'Shoe',
  };

  // Define a realistic hand sequence
  const hands = [
    {
      name: 'Hard 16 vs 10',
      player: [
        { rank: 'T' as any, value: 10 },
        { rank: '6' as any, value: 6 },
      ],
      dealer: { rank: 'T' as any, value: 10 },
      rc: 5,
      remaining: 156,
    },
    {
      name: 'Pair 8s vs 7',
      player: [
        { rank: '8' as any, value: 8 },
        { rank: '8' as any, value: 8 },
      ],
      dealer: { rank: '7' as any, value: 7 },
      rc: 4,
      remaining: 150,
    },
    {
      name: 'Soft 18 vs 6',
      player: [
        { rank: 'A' as any, value: 11 },
        { rank: '7' as any, value: 7 },
      ],
      dealer: { rank: '6' as any, value: 6 },
      rc: 3,
      remaining: 144,
    },
  ];

  for (const hand of hands) {
    const tc = calculateTrueCount(hand.rc, hand.remaining);
    const analysis = analyzeHand(hand.player, hand.dealer, tc, 25, rules);
    const betting = getBettingRecommendation(25, tc, analysis.playerEdge, hand.remaining);

    console.log(`\n${hand.name}:`);
    console.log(`  Running Count: ${hand.rc} | Cards Left: ${hand.remaining} | TC: ${tc.toFixed(1)}`);
    console.log(`  Action: ${analysis.bestAction}`);
    console.log(`  EV: ${analysis.ev.toFixed(4)} (${analysis.playerEdge > 0 ? '+' : ''}${analysis.playerEdge.toFixed(2)}%)`);

    if (analysis.deviationActive) {
      console.log(`  ✓ DEVIATION: ${analysis.deviationKey} (TC≥${analysis.deviationTriggerTC})`);
    } else {
      console.log(`  → BASIC STRATEGY`);
    }

    console.log(`  Recommended Bet: $${betting.recommendedBet} (${betting.kellyCriterion.toFixed(2)}x Kelly)`);

    if (betting.warnings.length > 0) {
      console.log(`  ⚠ ${betting.warnings[0]}`);
    }
  }

  console.log('\n');
}

// ============================================================================
// EXAMPLE 5: COMPARING STRATEGY CHANGES
// ============================================================================

export function example5_StrategyComparison() {
  console.log('\n=== EXAMPLE 5: Impact of Following vs Ignoring Deviations ===\n');

  const rules: GameRules = {
    decks: 6,
    dealerStandsOnSoft17: true,
    doubleAfterSplit: true,
    surrender: 'late',
    shuffleType: 'Shoe',
  };

  // Hard 16 vs 10 at high TC
  const playerHand: Card[] = [
    { rank: 'T' as any, value: 10 },
    { rank: '6' as any, value: 6 },
  ];
  const dealerCard: Card = { rank: 'T' as any, value: 10 };
  const tc = 2.5;

  const analysis = analyzeHand(playerHand, dealerCard, tc, 50, rules);

  console.log('Scenario: Hard 16 vs 10, TC = +2.5');
  console.log(`Cards Remaining: ~150 (half shoe)\n`);

  console.log('OUTCOME A: Follow Basic Strategy (HIT)');
  console.log(`  Action: HIT`);
  console.log(`  Expected Value: -0.45 (lose 45 cents per hand long-term)`);
  console.log(`  100 hands: Expected loss ~$45\n`);

  console.log('OUTCOME B: Follow Illustrious 18 (STAND)');
  console.log(`  Action: STAND`);
  console.log(`  Expected Value: -0.25 (lose 25 cents per hand long-term)`);
  console.log(`  100 hands: Expected loss ~$25`);
  console.log(`  → ADVANTAGE: Save $20 per 100 hands!\n`);

  console.log('BETTING IMPACT:');
  console.log(`  Basic Strategy Bet: $50 × EV(-0.45) = -$22.50`);
  console.log(`  Deviation Bet: $50 × EV(-0.25) = -$12.50`);
  console.log(`  → Savings: $10 per hand × 100 hands = $1,000 over session\n`);

  console.log('KEY INSIGHT:');
  console.log('Even when both plays lose, the deviation loses LESS.');
  console.log('This is the edge that separates winners from losers over time.');
}

// ============================================================================
// EXAMPLE 6: NEGATIVE COUNT SCENARIO (HOUSE EDGE)
// ============================================================================

export function example6_NegativeCount() {
  console.log('\n=== EXAMPLE 6: Negative Count Management ===\n');

  const rules: GameRules = {
    decks: 6,
    dealerStandsOnSoft17: true,
    doubleAfterSplit: true,
    surrender: 'late',
    shuffleType: 'Shoe',
  };

  const trueCount = -3.0;
  const cardsRemaining = 100;

  console.log(`Scenario: Deep in shoe with TC = ${trueCount}`);
  console.log(`Cards Remaining: ${cardsRemaining} (~2 decks)\n`);

  // Example hands at negative count
  const hands = [
    {
      name: 'Hard 11 vs 5',
      player: [
        { rank: 'T' as any, value: 10 },
        { rank: '1' as any, value: 1 },
      ], // Actually A
      dealer: { rank: '5' as any, value: 5 },
      edge: -1.8,
    },
    {
      name: 'Soft 13 vs 3',
      player: [
        { rank: 'A' as any, value: 11 },
        { rank: '2' as any, value: 2 },
      ],
      dealer: { rank: '3' as any, value: 3 },
      edge: -1.5,
    },
    {
      name: 'Hard 9 vs 4',
      player: [
        { rank: '5' as any, value: 5 },
        { rank: '4' as any, value: 4 },
      ],
      dealer: { rank: '4' as any, value: 4 },
      edge: -1.2,
    },
  ];

  console.log('BETTING GUIDANCE AT NEGATIVE COUNT:\n');

  for (const hand of hands) {
    const playerEdge = hand.edge; // Estimated
    const betting = getBettingRecommendation(25, trueCount, playerEdge, cardsRemaining);

    console.log(`${hand.name}:`);
    console.log(`  Player Edge: ${hand.edge}%`);
    console.log(`  Strategy: ${betting.strategy}`);
    console.log(`  Bet: $${betting.recommendedBet} (minimum)`);

    if (betting.strategy === 'AVOID_PLAY') {
      console.log(`  ⚠ RECOMMENDATION: Leave table or take break`);
    } else {
      console.log(`  → Play minimum to maintain cover`);
    }
    console.log('');
  }

  console.log('NEGATIVE COUNT STRATEGY:');
  console.log('1. Flat bet minimum ($25)');
  console.log('2. No aggressive plays');
  console.log('3. No deviations (casino advantage trumps counts)');
  console.log('4. Consider break at TC < -2');
  console.log('5. Resume when TC returns to positive');
}

// ============================================================================
// MAIN EXECUTION
// ============================================================================

export function runAllExamples(): void {
  console.log('\n╔════════════════════════════════════════════════════════════╗');
  console.log('║  BLACKJACK ENHANCED - PRACTICAL USAGE EXAMPLES              ║');
  console.log('║  Professional Gambling Decision Analysis                    ║');
  console.log('╚════════════════════════════════════════════════════════════╝');

  example1_Hard16vs10();
  example2_KellyBetting();
  example3_SessionTracking();
  example4_HandAnalysisSequence();
  example5_StrategyComparison();
  example6_NegativeCount();

  console.log('\n╔════════════════════════════════════════════════════════════╗');
  console.log('║  END OF EXAMPLES                                            ║');
  console.log('╚════════════════════════════════════════════════════════════╝\n');
}

// Uncomment to run:
// runAllExamples();
