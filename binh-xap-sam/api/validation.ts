import { z } from "zod";
import { Request, Response, NextFunction } from "express";
import { performance } from "node:perf_hooks";

// Card format: Rank + Suit (e.g., "AS", "TD", "7H")
const Card = z.string().regex(/^[2-9TJQKA][CDHS]$/i, "Invalid card format");

export const AnalyzeReqSchema = z.object({
  cards: z.array(Card)
    .length(13, "Must provide exactly 13 cards")
    .refine(
      a => new Set(a.map(c => c.toUpperCase())).size === 13,
      "Cards must be unique"
    ),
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
    console.warn('Validation failed', {
      latency_ms: Math.round(elapsed),
      error_rate_pct: 100,
      validation_errors: result.error.format(),
    });
    
    return res.status(400).json({
      error: "Invalid request",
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

