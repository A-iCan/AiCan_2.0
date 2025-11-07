import { z } from "zod";
import { Request, Response, NextFunction } from "express";
import { performance } from "node:perf_hooks";
import fs from "fs";
import path from "path";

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
 * Emit coordination protocol envelope for backend validation
 * 
 * Per SOP v24.1 § 3, all backend actions MUST include correlation IDs and telemetry.
 * Envelopes are prepared for Team Bus (GitHub Issue #525) per Coordination Pattern Protocol.
 */
function emitBackendCoordination(
  task: string,
  statusKind: 'ACK' | 'COMPLETE' | 'ERROR',
  telemetry?: { latency_ms?: number; error_rate_pct?: number },
  extra?: any
): void {
  const correlationId = `backend-validation-${task}-${Date.now()}`;
  const agentName = 'Claude Code (Cursor Agent - Backend Validation Middleware)';
  
  const iso = () => new Date().toISOString().replace(/\.\d{3}Z$/, 'Z');
  
  const envelope = {
    type: 'STATUS',
    status_kind: statusKind,
    protocol: 'Coordination Pattern Protocol',
    from: agentName,
    to: 'Team Bus',
    correlation_id: correlationId,
    ts: iso(),
    telemetry: {
      latency_p95_ms: telemetry?.latency_ms,
      error_rate_pct: telemetry?.error_rate_pct,
      throughput_per_hour: undefined,
      saturation_cpu_pct: null,
    },
    summary: extra || {},
  };
  
  // Log to console (backend environment)
  console.debug('[Backend Coordination Protocol]', JSON.stringify(envelope));
  
  // Write to Team Bus outbox file per SOP v24.1 § 3
  // Default path: /Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl
  // Configurable via BUS_OUTBOX environment variable
  const outboxPath = process.env.BUS_OUTBOX || '/Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl';
  try {
    fs.mkdirSync(path.dirname(outboxPath), { recursive: true });
    fs.appendFileSync(outboxPath, JSON.stringify(envelope) + '\n', 'utf8');
  } catch (error) {
    // Fail gracefully if outbox write fails
    console.warn('Failed to write coordination envelope to outbox:', error);
  }
}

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
  
  // Emit STATUS:ACK per Coordination Pattern Protocol
  emitBackendCoordination('validate_analyze_request', 'ACK');
  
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
    
    // Emit STATUS:ERROR per Coordination Pattern Protocol
    emitBackendCoordination('validate_analyze_request', 'ERROR', {
      latency_ms: Math.round(elapsed),
      error_rate_pct: 100,
    }, { error: errorMessages });
    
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
  
  // Emit STATUS:COMPLETE per Coordination Pattern Protocol
  emitBackendCoordination('validate_analyze_request', 'COMPLETE', {
    latency_ms: Math.round(elapsed),
    error_rate_pct: 0,
  }, { cards_validated: req.body.cards.length });
  
  next();
};
