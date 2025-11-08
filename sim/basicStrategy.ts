/**
 * Minimal S17 (Dealer Stands on Soft 17) Basic Strategy
 * No splits in v1; double support included
 *
 * Strategy table mapping: [playerTotal-softFlag]-dealerUpcard => Action
 * softFlag: "H"=hard, "S"=soft
 * Actions: "H"=hit, "S"=stand, "D"=double else hit
 */

export type Action = "H" | "S" | "D";

function key(total: number, soft: boolean, up: number): string {
  return `${total}-${soft ? "S" : "H"}-${up}`;
}

// Upcard mapping: 2..10, Ace=11
const A = 11;

const T = new Map<string, Action>();

// Hard totals (5-21)
for (let u = 2; u <= A; u++) {
  // Hard 5-8: always hit
  for (let t = 5; t <= 8; t++) T.set(key(t, false, u), "H");

  // Hard 9: Double vs 3-6, else hit
  T.set(key(9, false, 2), "H");
  for (let u2 = 3; u2 <= 6; u2++) T.set(key(9, false, u2), "D");
  for (let u2 of [7, 8, 9, 10, A]) T.set(key(9, false, u2), "H");

  // Hard 10: Double vs 2-9, else hit
  for (let u2 = 2; u2 <= 9; u2++) T.set(key(10, false, u2), "D");
  for (let u2 of [10, A]) T.set(key(10, false, u2), "H");

  // Hard 11: Double always (vs Ace too in many charts)
  T.set(key(11, false, u), "D");

  // Hard 12: Stand vs 4-6, else hit
  for (let u2 of [4, 5, 6]) T.set(key(12, false, u2), "S");
  for (let u2 of [2, 3, 7, 8, 9, 10, A]) T.set(key(12, false, u2), "H");

  // Hard 13-16: Stand vs 2-6, else hit
  for (let t = 13; t <= 16; t++) {
    for (let u2 of [2, 3, 4, 5, 6]) T.set(key(t, false, u2), "S");
    for (let u2 of [7, 8, 9, 10, A]) T.set(key(t, false, u2), "H");
  }

  // Hard 17+: Stand
  for (let t = 17; t <= 21; t++) T.set(key(t, false, u), "S");
}

// Soft totals (13-21)
for (let u = 2; u <= A; u++) {
  // Soft 13-14: Double vs 5-6, else hit
  for (let t of [13, 14]) {
    for (let u2 of [5, 6]) T.set(key(t, true, u2), "D");
    for (let u2 of [2, 3, 4, 7, 8, 9, 10, A]) T.set(key(t, true, u2), "H");
  }

  // Soft 15-16: Double vs 4-6, else hit
  for (let t of [15, 16]) {
    for (let u2 of [4, 5, 6]) T.set(key(t, true, u2), "D");
    for (let u2 of [2, 3, 7, 8, 9, 10, A]) T.set(key(t, true, u2), "H");
  }

  // Soft 17: Double vs 3-6, else hit
  for (let u2 of [3, 4, 5, 6]) T.set(key(17, true, u2), "D");
  for (let u2 of [2, 7, 8, 9, 10, A]) T.set(key(17, true, u2), "H");

  // Soft 18: Stand vs 2,7,8; Double vs 3-6; Hit vs 9,10,A
  for (let u2 of [2, 7, 8]) T.set(key(18, true, u2), "S");
  for (let u2 of [3, 4, 5, 6]) T.set(key(18, true, u2), "D");
  for (let u2 of [9, 10, A]) T.set(key(18, true, u2), "H");

  // Soft 19+: Stand
  for (let t of [19, 20, 21]) T.set(key(t, true, u), "S");
}

export function decideBasic(
  total: number,
  soft: boolean,
  dealerUpcard: number
): Action {
  return T.get(key(total, soft, dealerUpcard)) ?? "H";
}
