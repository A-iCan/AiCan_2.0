// Phase 0 Task 1: Test file for GameEngine.ts

import GameEngine from '../src/GameEngine.js';
import * as fs from 'fs';

// This is not a real test, but a script to generate the output file.
const runSimulation = () => {
    const game = new GameEngine();
    game.dealCards(4);

    const results = game.players.map(player => {
        // For the simulation, we'll just use the dealt hand directly.
        // A real player would arrange the cards.
        const handValidation = game.validateHand(player.hand);
        return {
            playerId: player.id,
            hand: player.hand,
            validationResult: handValidation
        };
    });

    const output = {
        timestamp: new Date().toISOString(),
        simulation: "Binh Xap Sam Phase 0",
        results: results
    };

    fs.writeFileSync('binh0-results-gameengine.json', JSON.stringify(output, null, 2));
    console.log("Generated binh0-results-gameengine.json");
};

runSimulation();
