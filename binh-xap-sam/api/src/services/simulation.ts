// api/src/services/simulation.ts

// Monte-Carlo EV estimator for a Candidate arrangement.

import type { Card, Candidate } from "../domain/types";
import { compare3, compare5, isFoulSafe, royalties3, royalties5 } from "./scoring";
import { generateCandidates } from "./arranger";

// Minimal deck utilities (local, to avoid extra deps)
const RANKS = ["2","3","4","5","6","7","8","9","T","J","Q","K","A"];
const SUITS = ["S","H","D","C"];
const DECK: Card[] = RANKS.flatMap(r => SUITS.map(s => (r==="T" ? "T" : r) + s)) as Card[]; // Accept "T" rank

function getDeck(): Card[] { return DECK.slice(); }

function shuffle<T>(a: T[], rnd = Math.random): T[] {
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(rnd() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

export type RulesCfg = {
  scoopBonus?: number;     // default 3 (so sweep = rowsWon(3) + 3 = 6)
  foulAgainstClean?: number; // default -6 (lose 6 to clean opponent)
};

const DEFAULT: Required<RulesCfg> = { scoopBonus: 3, foulAgainstClean: -6 };

// Single H2H unit scoring between two legal or fouled candidates
export function headToHeadUnits(me: Candidate, opp: Candidate, cfg: RulesCfg = {}): number {
  const C = { ...DEFAULT, ...cfg };
  const foulMe = isFoulSafe(me.front.cards, me.middle.cards, me.back.cards);
  const foulOpp = isFoulSafe(opp.front.cards, opp.middle.cards, opp.back.cards);

  if (foulMe && foulOpp) return 0;
  if (foulMe && !foulOpp) {
    return C.foulAgainstClean - (royalties3(opp.front.cards) + royalties5(opp.middle.cards, "middle") + royalties5(opp.back.cards, "back"));
  }
  if (!foulMe && foulOpp) {
    return -C.foulAgainstClean + (royalties3(me.front.cards) + royalties5(me.middle.cards, "middle") + royalties5(me.back.cards, "back"));
  }

  // Both clean: compare rows (1 unit per row) + scoop bonus, then royalties net
  let rows = 0;
  // Top/front (3)
  const t = compare3(me.front.cards, opp.front.cards);
  if (t > 0) rows += 1; else if (t < 0) rows -= 1;
  // Middle/back (5)
  const m = compare5(me.middle.cards, opp.middle.cards);
  if (m > 0) rows += 1; else if (m < 0) rows -= 1;
  const b = compare5(me.back.cards, opp.back.cards);
  if (b > 0) rows += 1; else if (b < 0) rows -= 1;

  let units = rows;
  if (rows === 3) units += C.scoopBonus;
  if (rows === -3) units -= C.scoopBonus;

  const myRoy = royalties3(me.front.cards) + royalties5(me.middle.cards, "middle") + royalties5(me.back.cards, "back");
  const opRoy = royalties3(opp.front.cards) + royalties5(opp.middle.cards, "middle") + royalties5(opp.back.cards, "back");
  units += (myRoy - opRoy);
  return units;
}

/**
 * Estimate EV (units) of `me` vs. simulated opponents dealt from the dead deck.
 * Opponents are arranged greedily with your existing `generateCandidates(opp, 1)`.
 */
export function estimateEV(me: Candidate, my13: Card[], sims = 2000, cfg: RulesCfg = {}): number {
  const dead = new Set(my13);
  const deck = getDeck().filter(c => !dead.has(c));
  let total = 0;

  for (let s = 0; s < sims; s++) {
    const d = shuffle(deck.slice());
    const opp13 = d.slice(0, 13) as Card[];
    const oppCands = generateCandidates(opp13, 1, 1); // beamBack=1, beamMid=1 for greedy opponent
    if (!oppCands.length) continue;
    // Score opponent candidate
    const opp = oppCands[0];
    opp.foul = isFoulSafe(opp.front.cards, opp.middle.cards, opp.back.cards);
    opp.royalties = royalties3(opp.front.cards) + royalties5(opp.middle.cards, "middle") + royalties5(opp.back.cards, "back");
    total += headToHeadUnits(me, opp, cfg);
  }
  return total / sims;
}

