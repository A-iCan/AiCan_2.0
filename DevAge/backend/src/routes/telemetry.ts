import { Router } from 'express';
import { z } from 'zod';
import { telemetryLimiter } from '../rateLimit.js';
import { validate } from '../middlewares/validate.js';
import { logger } from '../logger.js';

const TelemetrySchema = z.object({
  body: z.object({
    event: z.string(),
    ts: z.number().int().optional(),
    props: z.record(z.any()).optional()
  })
});

export const telemetryRouter: Router = Router();

telemetryRouter.post('/telemetry', telemetryLimiter, validate(TelemetrySchema), (req, res) => {
  const { event, ts, props } = (req as any).validated.body;
  
  // Log telemetry event with "info" level
  logger.info({ event, ts: ts ?? Date.now(), props }, 'telemetry');
  
  return res.json({ ok: true });
});
