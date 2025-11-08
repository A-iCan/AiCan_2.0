import { z } from "zod";

/**
 * Card validation schema for Binh Xập Xám (Capsa Susun)
 * 
 * SOP Compliance: v24.1 § 3 (Governance and Auditability)
 * Framework: Fast Safe Simple Scalable (F2S2)
 * 
 * Valid card format: Rank + Suit
 * - Rank: 2-9, 10, J, Q, K, A
 * - Suit: c (clubs), d (diamonds), h (hearts), s (spades)
 * 
 * Examples: "As", "Kh", "10d", "7c"
 * 
 * Per California DOJ rules, Binh Xập Xám uses exactly 13 cards arranged 3-5-5.
 */
export const Card = z.string().regex(
  /^(10|[2-9]|[JQKA])[cdhs]$/i,
  "Use tokens like As, Kh, 10d, 7c (rank+suit)"
);

/**
 * Exactly 13 unique cards validation schema
 * 
 * Enforces:
 * - Exactly 13 cards (no more, no less)
 * - All cards must be unique (case-insensitive)
 * - All cards must match Card format
 */
export const Cards13 = z
  .array(Card)
  .length(13, "Please enter exactly 13 cards")
  .refine(
    (arr) => new Set(arr.map((c) => c.toUpperCase())).size === 13,
    "Cards must be unique"
  );

/**
 * Manual cards input schema (supports two input formats)
 * 
 * Option A: Single flat list of 13 cards
 * Option B: Pre-arranged 3-5-5 format
 */
export const ManualCardsSchema = z.object({
  // Option A: user enters a single flat list of 13 cards
  cards: Cards13,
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
export type Cards13Input = z.infer<typeof Cards13>;

/**
 * Tokenize raw string input into card tokens
 * 
 * Handles:
 * - Space-separated: "As Kh Qd Jc 10h"
 * - Comma-separated: "As,Kh,Qd,Jc,10h"
 * - Mixed: "As, Kh Qd, Jc 10h"
 * 
 * @param raw Raw string input from user
 * @returns Array of trimmed card tokens (may be empty or invalid)
 */
export function tokenizeCards(raw: string): string[] {
  if (!raw || typeof raw !== 'string') return [];
  
  return raw
    .trim()
    .split(/[,\s]+/)     // spaces or commas
    .map((t) => t.trim())
    .filter(Boolean);    // remove empty strings
}

/**
 * Validate and normalize card tokens
 * 
 * @param tokens Array of card token strings
 * @returns Validated Cards13Input or validation error
 */
export function validateCardTokens(tokens: string[]): { success: true; data: string[] } | { success: false; error: string } {
  const parsed = Cards13.safeParse(tokens);
  
  if (!parsed.success) {
    const messages = parsed.error.issues.map(i => i.message).join('; ');
    return { success: false, error: messages };
  }
  
  return { success: true, data: parsed.data };
}


