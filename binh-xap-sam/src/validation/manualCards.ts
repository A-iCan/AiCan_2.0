import { z } from "zod";

// Card format: Rank + Suit (e.g., "AS", "TD", "7H")
const Card = z.string().regex(/^[2-9TJQKA][CDHS]$/i, "Use codes like AS, TD, 7H");

export const ManualCardsSchema = z.object({
  // Option A: user enters a single flat list of 13 cards
  cards: z.array(Card).length(13, "Enter exactly 13 unique cards")
       .refine(a => new Set(a.map(c => c.toUpperCase())).size === 13, "Cards must be unique"),
}).or(
  // Option B: user sets 3-5-5 directly
  z.object({
    front: z.array(Card).length(3, "Front must have 3 cards"),
    middle: z.array(Card).length(5, "Middle must have 5 cards"),
    back:  z.array(Card).length(5, "Back must have 5 cards"),
  }).superRefine((v, ctx) => {
    const all = [...v.front, ...v.middle, ...v.back].map(c => c.toUpperCase());
    if (new Set(all).size !== 13) {
      ctx.addIssue({ code: "custom", message: "Cards must be unique across rows" });
    }
  })
);

export type ManualCardsInput = z.infer<typeof ManualCardsSchema>;

