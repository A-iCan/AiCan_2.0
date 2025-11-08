/**
 * Card Validation Utilities
 * Strong types & parsing for BSX analyzer
 * SOP v25.0 Compliant - Defensive guards to prevent undefined .length crashes
 */

import { z } from "zod";

export const CardCode = z.string().regex(/^(?:10|[2-9JQKA])[shdcSHDC♥♦♣♠]$/);

export const CardArray = z.array(CardCode).min(1);

// Response schema - always returns consistent shape (never undefined fields)
export const AnalyzeResponseSchema = z.object({
  ok: z.boolean(),
  success: z.boolean().optional(),
  result: z.object({
    arrangement: z.any().optional(),
    ev: z.number().optional(),
    recommendations: z.array(z.any()).default([]), // Always array, never undefined
    meta: z.record(z.any()).default({}), // Always object, never undefined
  }).optional(),
  error: z.string().optional(),
}).refine(
  (data) => data.ok === true || data.error !== undefined,
  { message: "Response must have either ok=true or error" }
);

export const BodySchema = z.object({
  mode: z.enum(["manual", "deal"]).default("manual"),
  cards: z.array(CardCode).length(13, { message: "Exactly 13 cards required" }),
  config: z.object({
    numSimulations: z.number().int().positive().optional(),
    opponentCount: z.number().int().positive().optional(),
    timeBudgetMs: z.number().int().positive().optional(),
  }).optional(),
});

export type AnalyzeBody = z.infer<typeof BodySchema>;
export type AnalyzeResponse = z.infer<typeof AnalyzeResponseSchema>;

/**
 * Parse cards from various input formats
 * Accepts: string ("As Kd Qh ..."), array, or comma-separated
 * Returns: Always an array (never undefined/null) - safe for .length access
 */
export function parseCards(input: string | string[] | undefined): string[] {
  // Guard: always return array, never undefined
  if (Array.isArray(input)) {
    return input.map(normalize).filter(Boolean);
  }
  
  // Accept "As Kd Qh ..." or "As,Kd,Qh,..." or "2H 3D 5S ..."
  const raw = (input ?? "").trim();
  if (!raw) return []; // Safe default: empty array
  
  // Split on commas or whitespace, normalize each token
  const tokens = raw.split(/[,\s]+/).map(t => t.trim()).filter(Boolean);
  const parsed: string[] = [];
  
  for (const token of tokens) {
    const normalized = normalize(token);
    if (normalized && normalized.length >= 2) {
      parsed.push(normalized);
    }
  }
  
  return parsed; // Always returns array, never undefined
}

/**
 * Normalize card code to standard format (rank + lowercase suit)
 */
function normalize(code: string): string {
  const c = (code ?? "").trim();
  if (!c) return "";
  
  // Normalize suits to lowercase letters s/h/d/c
  const suitMap: Record<string, string> = {
    "♠": "s", "♥": "h", "♦": "d", "♣": "c",
    S: "s", H: "h", D: "d", C: "c",
  };
  
  const rank = c.slice(0, -1).toUpperCase();
  const suit = suitMap[c.slice(-1)] ?? c.slice(-1).toLowerCase();
  
  return `${rank}${suit}`;
}

/**
 * Convert card code string to Card object
 */
export function cardCodeToCard(code: string): { suit: string; rank: string } | null {
  const normalized = normalize(code);
  if (!normalized || normalized.length < 2) return null;
  
  const rank = normalized.slice(0, -1);
  const suit = normalized.slice(-1);
  
  return { rank, suit };
}

/**
 * Convert array of card codes to Card objects
 * Always returns array (never undefined/null)
 */
export function cardCodesToCards(codes: string[]): Array<{ suit: string; rank: string }> {
  if (!Array.isArray(codes)) return [];
  return codes
    .map(cardCodeToCard)
    .filter((card): card is { suit: string; rank: string } => card !== null);
}

/**
 * Safe array length access - prevents undefined .length crashes
 */
export function safeLength<T>(arr: T[] | undefined | null): number {
  return Array.isArray(arr) ? arr.length : 0;
}
