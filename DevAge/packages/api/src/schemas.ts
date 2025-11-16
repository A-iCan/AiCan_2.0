/**
 * Centralized Zod validation schemas for BXS API
 * Provides type-safe request validation with comprehensive error reporting
 */

import { z } from 'zod';

/**
 * Card string format: [2-9TJQKA][CDHS]
 * Examples: "2H", "AS", "TC", "KD"
 */
const CardStringSchema = z
  .string()
  .regex(/^[2-9TJQKA][CDHS]$/i, 'Invalid card format. Expected: [2-9TJQKA][CDHS]')
  .toUpperCase();

/**
 * 13-card hand: exactly 13 valid card strings
 */
const Hand13Schema = z
  .array(CardStringSchema)
  .length(13, 'Hand must contain exactly 13 cards')
  .refine(
    (cards) => new Set(cards).size === 13,
    'Hand cannot contain duplicate cards'
  );

/**
 * Arrangement: 5 back, 5 middle, 3 front
 */
export const ArrangementSchema = z.object({
  back: z.array(z.any()).length(5, 'Back must have exactly 5 cards'),
  middle: z.array(z.any()).length(5, 'Middle must have exactly 5 cards'),
  front: z.array(z.any()).length(3, 'Front must have exactly 3 cards')
});

/**
 * EV (Expected Value) result statistics
 */
export const EVResultSchema = z.object({
  mean: z.number().finite('Mean must be finite'),
  sd: z.number().nonnegative('Standard deviation must be non-negative'),
  n: z.number().int().positive('Sample count must be positive'),
  pScoop: z.number().min(0).max(1, 'Probability must be between 0 and 1')
});

/**
 * Beam search parameters for enumeration
 */
export const BeamParamsSchema = z.object({
  backTopK: z.number().int().positive('backTopK must be positive').optional(),
  middleTopK: z.number().int().positive('middleTopK must be positive').optional()
});

/**
 * POST /analyze request
 * Input: 13 cards, optional beam parameters
 * Output: Best arrangements with EV estimates
 */
export const AnalyzeRequestSchema = z.object({
  cards: Hand13Schema,
  beam: BeamParamsSchema.optional(),
  profile: z.string().optional().default('closedface')
});

export type AnalyzeRequest = z.infer<typeof AnalyzeRequestSchema>;

/**
 * POST /score request
 * Input: Two arrangements (mine vs opponent)
 * Output: Score breakdown and point allocation
 */
export const ScoreRequestSchema = z.object({
  mine: ArrangementSchema,
  opp: ArrangementSchema,
  profile: z.string().optional().default('closedface')
});

export type ScoreRequest = z.infer<typeof ScoreRequestSchema>;

/**
 * POST /ev request
 * Input: My arrangement, number of Monte Carlo samples
 * Output: EV with confidence intervals
 */
export const EVRequestSchema = z.object({
  mine: ArrangementSchema,
  samples: z.number().int().positive('Samples must be positive').max(10000).optional().default(1000),
  profile: z.string().optional().default('closedface')
});

export type EVRequest = z.infer<typeof EVRequestSchema>;

/**
 * POST /explain request
 * Input: Arrangement with EV stats and candidate count
 * Output: LLM-generated strategic assessment
 */
export const ExplainRequestSchema = z.object({
  arrangement: ArrangementSchema,
  ev: EVResultSchema,
  candidateCount: z.number().int().positive('Candidate count must be positive')
});

export type ExplainRequest = z.infer<typeof ExplainRequestSchema>;

/**
 * Safe parse wrapper that logs errors
 */
export function safeParseRequest<T>(
  schema: z.ZodSchema<T>,
  data: any,
  requestId: string,
  endpoint: string
): { success: true; data: T } | { success: false; errors: z.ZodError<any> } {
  const result = schema.safeParse(data);

  if (!result.success) {
    console.log(
      JSON.stringify({
        timestamp: new Date().toISOString(),
        level: 'warn',
        message: 'validation_error',
        requestId,
        endpoint,
        error_count: result.error.issues.length,
        errors: result.error.issues.map((issue) => ({
          path: issue.path.join('.'),
          message: issue.message,
          code: issue.code
        }))
      })
    );
  }

  return result.success ? { success: true, data: result.data } : { success: false, errors: result.error };
}
