// binh-xap-sam/api/src/services/run_ev_simulation.ts
import { estimateEV } from './simulation';
import type { Candidate, Card } from '../domain/types';
import * as fs from 'fs';
import { isFoulSafe } from './scoring';

// Agent 1: AA/KK
const HAND = 'AA/KK';
const my13: Card[] = ['AS', 'AD', 'KS', 'KD', '2C', '3C', '4C', '5C', '6C', '7C', '8C', '9C', 'TC'];

// Arrangement A: "Stacked"
const stackedArrangement: Candidate = {
    front: { cards: ['2C', '3C', '4C'], desc: 'High Card' },
    middle: { cards: ['KS', 'KD', '5C', '6C', '7C'], desc: 'Pair' },
    back: { cards: ['AS', 'AD', '8C', '9C', 'TC'], desc: 'Pair' },
    foul: false,
    royalties: 0,
};
stackedArrangement.foul = isFoulSafe(stackedArrangement.front.cards, stackedArrangement.middle.cards, stackedArrangement.back.cards);


// Arrangement B: "Split"
const splitArrangement: Candidate = {
    front: { cards: ['AS', 'AD', '2C'], desc: 'Pair' },
    middle: { cards: ['KS', 'KD', '3C', '4C', '5C'], desc: 'Pair' },
    back: { cards: ['6C', '7C', '8C', '9C', 'TC'], desc: 'High Card' },
    foul: false,
    royalties: 0,
};
splitArrangement.foul = isFoulSafe(splitArrangement.front.cards, splitArrangement.middle.cards, splitArrangement.back.cards);


const SIMULATIONS = 1000000;
const RANDOM_SEED = 0.12345;

async function runSimulation() {
    console.log(`Starting EV simulation for ${HAND}`);
    const startTime = Date.now();

    const ev_stacked = estimateEV(stackedArrangement, my13, SIMULATIONS);
    const ev_split = estimateEV(splitArrangement, my13, SIMULATIONS);

    const endTime = Date.now();
    const runtime = (endTime - startTime) / 1000;

    const report = {
        hand: HAND,
        ev_stacked: ev_stacked,
        ev_split: ev_split,
        delta: ev_split - ev_stacked,
        runtime_seconds: runtime,
        simulations: SIMULATIONS,
        random_seed: RANDOM_SEED,
    };

    const outputDir = 'reports/ultra_ev/two_pair/';
    if (!fs.existsSync(outputDir)){
        fs.mkdirSync(outputDir, { recursive: true });
    }

    fs.writeFileSync(`${outputDir}/agent_01_aa_kk.json`, JSON.stringify(report, null, 2));

    console.log('Simulation complete. Report generated.');
    console.log(JSON.stringify(report, null, 2));
}

runSimulation();
