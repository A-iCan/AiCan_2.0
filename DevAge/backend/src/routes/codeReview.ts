import { Router } from 'express';
import { z } from 'zod';
import { validate } from '../middlewares/validate.js';
import { analyzeLimiter } from '../rateLimit.js';
import { CodeReviewAgent } from '../services/codeReviewAgent.js';
import { logger } from '../logger.js';

const CodeReviewSchema = z.object({
  body: z.object({
    codeDiff: z.string().min(1, "codeDiff is required").max(50000, "codeDiff too large (max 50KB)"),
    metadata: z.object({
      prNumber: z.number().int().positive().optional(),
      repository: z.string().optional(),
      author: z.string().optional()
    }).optional()
  })
});

export const codeReviewRouter: Router = Router();

// Initialize the CodeReviewAgent (H58 experiment)
const codeReviewAgent = new CodeReviewAgent();

/**
 * POST /api/code-review
 *
 * H58 Experiment: AI Code Review Agent
 *
 * Request Body:
 * {
 *   "codeDiff": "git diff output or code snippet",
 *   "metadata": {
 *     "prNumber": 123,
 *     "repository": "A-iCan/AiCan_2.0",
 *     "author": "username"
 *   }
 * }
 *
 * Response:
 * {
 *   "ok": true,
 *   "review": {
 *     "summary": "...",
 *     "criticalIssues": [...],
 *     "majorIssues": [...],
 *     "minorIssues": [...],
 *     "strengths": [...],
 *     "recommendation": "APPROVE" | "APPROVE_WITH_COMMENTS" | "REQUEST_CHANGES",
 *     "metrics": {
 *       "latencyMs": 1234,
 *       "tokenCount": 3000,
 *       "estimatedCostUsd": 0.00075
 *     }
 *   }
 * }
 */
codeReviewRouter.post('/code-review', analyzeLimiter, validate(CodeReviewSchema), async (req, res) => {
  const { codeDiff, metadata } = (req as any).validated.body;

  logger.info({
    prNumber: metadata?.prNumber,
    repository: metadata?.repository,
    author: metadata?.author,
    diffLength: codeDiff.length
  }, 'Code review request received');

  try {
    const startTime = Date.now();
    const review = await codeReviewAgent.review({ codeDiff, metadata });
    const totalLatencyMs = Date.now() - startTime;

    logger.info({
      prNumber: metadata?.prNumber,
      totalLatencyMs,
      recommendation: review.recommendation,
      criticalIssuesCount: review.criticalIssues.length,
      majorIssuesCount: review.majorIssues.length,
      minorIssuesCount: review.minorIssues.length
    }, 'Code review completed successfully');

    return res.json({ ok: true, review });

  } catch (err) {
    logger.error({
      err,
      prNumber: metadata?.prNumber,
      repository: metadata?.repository
    }, 'Code review failed');

    if (err instanceof Error && err.message.includes('GEMINI_API_KEY')) {
      return res.status(503).json({
        error: 'SERVICE_UNAVAILABLE',
        details: 'AI code review service is not configured'
      });
    }

    return res.status(500).json({
      error: 'INTERNAL_ERROR',
      details: 'Code review failed. Please try again later.'
    });
  }
});
