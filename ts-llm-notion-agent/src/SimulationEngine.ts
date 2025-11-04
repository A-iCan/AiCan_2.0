// ts-llm-notion-agent/src/SimulationEngine.ts

import { GameEngine, Player } from './GameEngine.js';
import { HandEvaluator, HandType } from './HandEvaluator.js';
import * as fs from 'fs';

const NUM_SIMULATIONS = 10000;

interface SimulationResult {
  totalHands: number;
  randomStrategyWins: number;
  optimizedStrategyWins: number;
  winRateComparison: {
    random: number;
    optimized: number;
  };
  averageHandStrength: {
    random: { [key: string]: number };
    optimized: { [key: string]: number };
  };
  arrangementEfficiency: {
    optimizedStrategyValidArrangements: number;
  };
}

class SimulationEngine {
  public run(): void {
    let randomWins = 0;
    let optimizedWins = 0;
    const randomHandStrengths: { [key: string]: number[] } = {};
    const optimizedHandStrengths: { [key: string]: number[] } = {};
    let optimizedStrategyValidArrangements = 0;

    const game = new GameEngine(2);

    for (let i = 0; i < NUM_SIMULATIONS; i++) {
      game.dealCards();
      const players = game.getPlayers();
      const randomPlayer = players[0];
      const optimizedPlayer = players[1];

      const randomHands = randomPlayer.arrangeHands();
      const optimizedHands = optimizedPlayer.arrangeHandsOptimized();

      const randomFront = HandEvaluator.evaluateHand(randomHands.front);
      const randomMiddle = HandEvaluator.evaluateHand(randomHands.middle);
      const randomBack = HandEvaluator.evaluateHand(randomHands.back);

      const optimizedFront = HandEvaluator.evaluateHand(optimizedHands.front);
      const optimizedMiddle = HandEvaluator.evaluateHand(optimizedHands.middle);
      const optimizedBack = HandEvaluator.evaluateHand(optimizedHands.back);

      if (optimizedBack.value >= optimizedMiddle.value && optimizedMiddle.value >= optimizedFront.value) {
        optimizedStrategyValidArrangements++;
      }

      this.recordHandStrength(randomHandStrengths, randomBack.handType, randomMiddle.handType, randomFront.handType);
      this.recordHandStrength(optimizedHandStrengths, optimizedBack.handType, optimizedMiddle.handType, optimizedFront.handType);

      let randomScore = 0;
      let optimizedScore = 0;

      if (randomBack.value > optimizedBack.value) randomScore++;
      else optimizedScore++;

      if (randomMiddle.value > optimizedMiddle.value) randomScore++;
      else optimizedScore++;

      if (randomFront.value > optimizedFront.value) randomScore++;
      else optimizedScore++;

      if (randomScore > optimizedScore) {
        randomWins++;
      } else {
        optimizedWins++;
      }
    }

    const results: SimulationResult = {
      totalHands: NUM_SIMULATIONS,
      randomStrategyWins: randomWins,
      optimizedStrategyWins: optimizedWins,
      winRateComparison: {
        random: randomWins / NUM_SIMULATIONS,
        optimized: optimizedWins / NUM_SIMULATIONS,
      },
      averageHandStrength: {
        random: this.calculateAverageHandStrength(randomHandStrengths),
        optimized: this.calculateAverageHandStrength(optimizedHandStrengths),
      },
      arrangementEfficiency: {
        optimizedStrategyValidArrangements: optimizedStrategyValidArrangements / NUM_SIMULATIONS,
      },
    };

    fs.writeFileSync('binh0-results-simulation.json', JSON.stringify(results, null, 2));
    console.log('Simulation complete. Results saved to binh0-results-simulation.json');
  }

  private recordHandStrength(strengthMap: { [key: string]: number[] }, back: HandType, middle: HandType, front: HandType) {
    const backName = HandType[back];
    if (!strengthMap[backName]) strengthMap[backName] = [];
    strengthMap[backName].push(back.valueOf());

    const middleName = HandType[middle];
    if (!strengthMap[middleName]) strengthMap[middleName] = [];
    strengthMap[middleName].push(middle.valueOf());

    const frontName = HandType[front];
    if (!strengthMap[frontName]) strengthMap[frontName] = [];
    strengthMap[frontName].push(front.valueOf());
  }

  private calculateAverageHandStrength(strengthMap: { [key: string]: number[] }): { [key: string]: number } {
    const averages: { [key: string]: number } = {};
    for (const handType in strengthMap) {
      averages[handType] = strengthMap[handType].length / NUM_SIMULATIONS;
    }
    return averages;
  }
}

// To run the simulation directly
if (process.env.JEST_WORKER_ID === undefined) {
  const engine = new SimulationEngine();
  engine.run();
}
