import { z } from "zod";
import { Request, Response, NextFunction } from "express";
import { performance } from "node:perf_hooks";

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
 * NOTE: Backend accepts '10' format (user-friendly), but internal Rank type uses 'T'
 * Conversion from '10' to 'T' happens in frontend before sending to backend optimizer
 * 
 * Per California DOJ rules, Binh Xập Xám uses exactly 13 cards arranged 3-5-5.
 */
const Card = z.string().regex(
  /^(10|[2-9]|[JQKA])[cdhs]$/i,
  "Use tokens like As, Kh, 10d, 7c (rank+suit)"
);

/**
 * Exactly 13 unique cards validation schema
 */
const Cards13 = z
  .array(Card)
  .length(13, "Must provide exactly 13 cards")
  .refine(
    (arr) => new Set(arr.map((c) => c.toUpperCase())).size === 13,
    "Cards must be unique"
  );

export const AnalyzeReqSchema = z.object({
  cards: Cards13,
});

export type AnalyzeRequest = z.infer<typeof AnalyzeReqSchema>;

/**
 * Express middleware to validate analyze request payload
 * 
 * SOP Compliance: v24.1 § 3 (Governance and Auditability)
 * Framework: Fast Safe Simple Scalable (F2S2), Non-Negative Production (NNP)
 * 
 * Fast: O(n) validation with Zod (n = 13 cards max)
 * Safe: Type-safe validation prevents runtime errors
 * Simple: Single responsibility - validate input shape
 * Scalable: Stateless middleware, no shared state
 * 
 * Prevents "Cannot read properties of undefined" errors by validating before access
 */
export const validateAnalyze = (req: Request, res: Response, next: NextFunction) => {
  const startTime = performance.now();
  
  const result = AnalyzeReqSchema.safeParse(req.body);
  
  if (!result.success) {
    const elapsed = performance.now() - startTime;
    
    // Emit telemetry for failed validation (SOP v24.1 § 3)
    const errorMessages = result.error.issues.map(i => i.message).join('; ');
    
    console.warn('Validation failed', {
      latency_ms: Math.round(elapsed),
      error_rate_pct: 100,
      validation_errors: result.error.format(),
      user_message: errorMessages,
    });
    
    return res.status(400).json({
      error: "Invalid request",
      message: errorMessages,
      details: result.error.format()
    });
  }
  
  // Replace with parsed, normalized data
  req.body = result.data;
  
  const elapsed = performance.now() - startTime;
  
  // Emit telemetry for successful validation (SOP v24.1 § 3)
  console.debug('Validation succeeded', {
    latency_ms: Math.round(elapsed),
    error_rate_pct: 0,
    cards_validated: req.body.cards.length,
  });
  
  next();
};

