import { z } from "zod";
import { Request, Response, NextFunction } from "express";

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
 * Prevents "Cannot read properties of undefined" errors by validating before access
 */
export const validateAnalyze = (req: Request, res: Response, next: NextFunction) => {
  const result = AnalyzeReqSchema.safeParse(req.body);
  
  if (!result.success) {
    return res.status(400).json({
      error: "Invalid request",
      details: result.error.format()
    });
  }
  
  // Replace with parsed, normalized data
  req.body = result.data;
  next();
};

