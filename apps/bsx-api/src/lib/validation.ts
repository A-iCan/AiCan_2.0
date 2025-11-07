import { z } from "zod";

export const Card = z.string().regex(/^(2|3|4|5|6|7|8|9|10|J|Q|K|A)[SHDC]$/);
export const Three = z.array(Card).length(3);
export const Five  = z.array(Card).length(5);
export const Thirteen = z.array(Card).length(13);

export type CardT = z.infer<typeof Card>;

export function dedupeAndValidate13(cards: string[]) {
  const parsed = Thirteen.parse(cards);
  const set = new Set(parsed);
  if (set.size !== 13) throw new Error("Duplicate cards detected");
  return parsed as CardT[];
}

