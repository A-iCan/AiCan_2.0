// ts-llm-notion-agent/src/runSimulation.ts

import { createDeck, randomStrategy, greedyStrategy, balancedStrategy, Card, Hand, Strategy } from './ArrangementOptimizer.js';
import * as fs from 'fs';

const SIMULATION_COUNT = 100;

function runSimulation(strategy: Strategy, deck: Card[]): Hand[] {
    const results: Hand[] = [];
    for (let i = 0; i < SIMULATION_COUNT; i++) {
        // Shuffle the deck and draw 13 cards for each simulation run
        const shuffledDeck = [...deck].sort(() => Math.random() - 0.5);
        const playerHand = shuffledDeck.slice(0, 13);
        results.push(strategy(playerHand));
    }
    return results;
}

function main() {
    const deck = createDeck();
    const results = {
        random: runSimulation(randomStrategy, deck),
        greedy: runSimulation(greedyStrategy, deck),
        balanced: runSimulation(balancedStrategy, deck),
    };

    fs.writeFileSync('binh0-results-optimizer.json', JSON.stringify(results, null, 2));
    console.log('Simulation complete. Results saved to binh0-results-optimizer.json');
}

main();
