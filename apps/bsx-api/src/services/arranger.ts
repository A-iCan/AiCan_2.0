import { Arrangement, enumerateSplits, isLegalTriple } from "../domain/types";

export function generateCandidates(cards: string[]): Arrangement[] {
  const deck = cards;
  const splits = enumerateSplits(deck);         // pre-pruned 3-5-5 splits
  const legal = splits.filter(isLegalTriple);   // Back > Middle > Front
  // Diverse set: keep top by strength class per bucket
  return pickDiverse(legal, 128);
}

function pickDiverse(arr: Arrangement[], cap: number): Arrangement[] {
  // Bucket by hand classes to avoid near-duplicates; keep strongest per bucket
  const byKey = new Map<string, Arrangement>();
  for (const a of arr) {
    const key = (a.front.class || "unknown") + "|" + (a.middle.class || "unknown") + "|" + (a.back.class || "unknown");
    const exist = byKey.get(key);
    if (!exist || (a.scoreTotal || 0) > (exist.scoreTotal || 0)) byKey.set(key, a);
  }
  return Array.from(byKey.values()).sort((a, b) => (b.scoreTotal || 0) - (a.scoreTotal || 0)).slice(0, cap);
}

