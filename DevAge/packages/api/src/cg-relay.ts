/**
 * CG Relay Endpoint
 * 
 * Accepts BusEnvelope (schema v3) and triggers GitHub repository_dispatch
 * for coordination loop processing.
 * 
 * Task: CG Task A1 - Implement /api/cg-relay + coordination-dispatch hook
 * Correlation: cg-20251113-cg-relay-001
 */

import { z } from 'zod';
import type { Request, Response } from 'express';

// BusEnvelope schema validation (schema v3)
const BusEnvelopeSchema = z.object({
  schema: z.literal('v3'),
  priority: z.enum(['P0', 'P1', 'P2', 'P3']),
  idempotency_key: z.string().min(1),
  pointers: z.array(z.string().url()).min(1),
  payload: z.record(z.any()).optional()
});

type BusEnvelope = z.infer<typeof BusEnvelopeSchema>;

// Error types (no broad try/catch Exception)
export class ValidationError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'ValidationError';
  }
}

export class GitHubAPIError extends Error {
  constructor(
    message: string,
    public statusCode: number,
    public response?: any
  ) {
    super(message);
    this.name = 'GitHubAPIError';
  }
}

/**
 * Trigger GitHub repository_dispatch event
 */
async function triggerRepositoryDispatch(
  idempotencyKey: string,
  priority: string,
  pointers: string[],
  operationLabel: string
): Promise<void> {
  const githubToken = process.env.GITHUB_TOKEN;
  if (!githubToken) {
    throw new GitHubAPIError('GITHUB_TOKEN not configured', 500);
  }

  const repoOwner = process.env.GITHUB_REPO_OWNER || 'A-iCan';
  const repoName = process.env.GITHUB_REPO_NAME || 'AiCan_2.0';

  // Minimal payload (only idempotency_key, priority, pointers, operation label)
  const clientPayload = {
    idempotency_key: idempotencyKey,
    priority,
    pointers,
    operation: operationLabel
  };

  const url = `https://api.github.com/repos/${repoOwner}/${repoName}/dispatches`;
  const response = await fetch(url, {
    method: 'POST',
    headers: {
      'Accept': 'application/vnd.github+json',
      'Authorization': `Bearer ${githubToken}`,
      'X-GitHub-Api-Version': '2022-11-28',
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      event_type: 'coordination-dispatch',
      client_payload: clientPayload
    })
  });

  if (!response.ok) {
    const errorBody = await response.json().catch(() => ({}));
    throw new GitHubAPIError(
      `GitHub API error: ${response.statusText}`,
      response.status,
      errorBody
    );
  }
}

/**
 * CG Relay endpoint handler
 * POST /api/cg-relay
 */
export async function handleCGRelay(req: Request, res: Response): Promise<void> {
  const requestId = `cg-relay-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
  const startTime = Date.now();

  try {
    // Validate request body
    const validated = BusEnvelopeSchema.parse(req.body);
    const envelope: BusEnvelope = validated;

    // Log envelope for observability
    console.log(JSON.stringify({
      type: 'cg_relay_request',
      request_id: requestId,
      timestamp: new Date().toISOString(),
      idempotency_key: envelope.idempotency_key,
      priority: envelope.priority,
      pointers_count: envelope.pointers.length,
      has_payload: !!envelope.payload
    }));

    // Trigger repository_dispatch
    await triggerRepositoryDispatch(
      envelope.idempotency_key,
      envelope.priority,
      envelope.pointers,
      'cg-relay'
    );

    const latency = Date.now() - startTime;

    // Success response
    res.status(200).json({
      success: true,
      request_id: requestId,
      idempotency_key: envelope.idempotency_key,
      latency_ms: latency,
      message: 'Repository dispatch triggered successfully'
    });

    // Audit log
    console.log(JSON.stringify({
      type: 'cg_relay_success',
      request_id: requestId,
      timestamp: new Date().toISOString(),
      latency_ms: latency,
      idempotency_key: envelope.idempotency_key
    }));

  } catch (err) {
    const latency = Date.now() - startTime;

    // Handle specific error types (no broad catch)
    if (err instanceof z.ZodError) {
      console.error(JSON.stringify({
        type: 'cg_relay_validation_error',
        request_id: requestId,
        timestamp: new Date().toISOString(),
        errors: err.errors
      }));

      res.status(400).json({
        success: false,
        error: 'VALIDATION_ERROR',
        details: err.errors,
        request_id: requestId
      });
      return;
    }

    if (err instanceof ValidationError) {
      console.error(JSON.stringify({
        type: 'cg_relay_validation_error',
        request_id: requestId,
        timestamp: new Date().toISOString(),
        error: err.message
      }));

      res.status(400).json({
        success: false,
        error: 'VALIDATION_ERROR',
        message: err.message,
        request_id: requestId
      });
      return;
    }

    if (err instanceof GitHubAPIError) {
      console.error(JSON.stringify({
        type: 'cg_relay_github_error',
        request_id: requestId,
        timestamp: new Date().toISOString(),
        status_code: err.statusCode,
        error: err.message,
        response: err.response
      }));

      res.status(err.statusCode >= 500 ? 502 : err.statusCode).json({
        success: false,
        error: 'GITHUB_API_ERROR',
        message: err.message,
        request_id: requestId
      });
      return;
    }

    // Unexpected error - log and return 500
    console.error(JSON.stringify({
      type: 'cg_relay_unexpected_error',
      request_id: requestId,
      timestamp: new Date().toISOString(),
      error: err instanceof Error ? err.message : String(err),
      latency_ms: latency
    }));

    res.status(500).json({
      success: false,
      error: 'INTERNAL_ERROR',
      message: 'An unexpected error occurred',
      request_id: requestId
    });
  }
}

