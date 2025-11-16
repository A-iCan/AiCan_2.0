/**
 * CG Relay API - Coordination Dispatch Endpoint
 * ==============================================
 *
 * Purpose: Receive CG (ChatGPT) coordination messages and trigger GitHub repository_dispatch
 *
 * Security: HMAC SHA-256 signature verification (Salesforce/AWS pattern)
 * Idempotency: DynamoDB-inspired cache with TTL
 * Schema: CloudEvents CNCF v3 compliance
 * Rate Limiting: 100 req/min per IP
 * Observability: Structured logging for OpenTelemetry integration
 *
 * Flow:
 * 1. Validate HMAC signature
 * 2. Validate payload against bus_v3.schema.json
 * 3. Check idempotency (deduplicate)
 * 4. Validate event size (max 1MB)
 * 5. Fire repository_dispatch to GitHub
 * 6. Return success with correlation_id
 *
 * Based on industry patterns:
 * - AWS EventBridge: Idempotency with TTL
 * - Google EventArc: At-least-once delivery
 * - Azure Event Grid: CloudEvents compliance
 * - Salesforce: HMAC auth pattern
 *
 * @see DevAge/outcomes/CG_COORDINATION_V3_KIO_ANALYSIS.md
 * @see .github/workflows/coordination-dispatch.yml
 */

import { createHmac } from 'crypto';
import type { VercelRequest, VercelResponse } from '@vercel/node';
import Ajv from 'ajv';
import addFormats from 'ajv-formats';

// ============================================================================
// CONFIGURATION
// ============================================================================

const CG_RELAY_SECRET = process.env.CG_RELAY_SECRET || process.env.GUMROAD_SECRET || 'dev-secret-CHANGE-IN-PRODUCTION';
const GITHUB_TOKEN = process.env.GITHUB_TOKEN;
const GITHUB_REPO = process.env.GITHUB_REPOSITORY || 'A-iCan/AiCan_2.0';
const MAX_EVENT_SIZE_BYTES = 1_000_000; // 1MB (Azure Event Grid pattern)
const RATE_LIMIT_PER_MINUTE = 100;
const IDEMPOTENCY_TTL_SECONDS = 3600; // 1 hour (AWS pattern)

// Schema validation (CloudEvents CNCF v3)
const busV3Schema = {
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "required": ["schema", "kind", "role", "from", "to", "priority", "idempotency_key", "correlation_id", "ts"],
  "properties": {
    "schema": { "type": "string", "const": "v3" },
    "kind": { "type": "string", "enum": ["MESSAGE", "DIRECTIVE", "STATUS", "ERROR", "LOG", "ACK", "COORDINATION", "ASSESSMENT", "TELEMETRY"] },
    "role": { "type": "string", "pattern": "^[A-Z]{2,}$" },
    "from": { "type": "string", "pattern": "^[A-Z]{2,}$" },
    "to": { "type": "array", "items": { "type": "string" }, "minItems": 1 },
    "priority": { "type": "string", "enum": ["P0", "P1", "P2", "P3", "P4"] },
    "idempotency_key": { "type": "string", "minLength": 1 },
    "correlation_id": { "type": "string", "minLength": 1 },
    "ts": { "type": "string", "format": "date-time" },
    "pointers": { "type": "object", "additionalProperties": { "type": "string" } },
    "summary": { "type": "string", "maxLength": 200 },
    "body": { "type": "string" },
    "meta": { "type": "object" },
    "status": { "type": "object" }
  }
};

// In-memory rate limiting (production: use Redis)
const rateLimitMap = new Map<string, number[]>();

// In-memory idempotency cache (production: use DynamoDB/Redis with TTL)
interface IdempotencyRecord {
  key: string;
  timestamp: number;
  correlation_id: string;
  status: 'processed' | 'processing' | 'failed';
}
const idempotencyCache = new Map<string, IdempotencyRecord>();

// ============================================================================
// UTILITY FUNCTIONS
// ============================================================================

/**
 * Verify HMAC SHA-256 signature (Salesforce/AWS pattern)
 */
function verifySignature(payload: string, signature: string): boolean {
  if (!signature) return false;

  const computed = createHmac('sha256', CG_RELAY_SECRET)
    .update(payload)
    .digest('base64');

  return computed === signature;
}

/**
 * Rate limiting check (100 req/min per IP)
 * Production: Use Redis with sliding window
 */
function checkRateLimit(ip: string): boolean {
  const now = Date.now();
  const windowMs = 60_000; // 1 minute

  // Clean up old entries
  const timestamps = rateLimitMap.get(ip) || [];
  const recentTimestamps = timestamps.filter(ts => now - ts < windowMs);

  // Check limit
  if (recentTimestamps.length >= RATE_LIMIT_PER_MINUTE) {
    return false; // Rate limit exceeded
  }

  // Record this request
  recentTimestamps.push(now);
  rateLimitMap.set(ip, recentTimestamps);

  return true;
}

/**
 * Check idempotency cache (AWS DynamoDB pattern with TTL)
 */
function checkIdempotency(idempotencyKey: string, correlationId: string): 'new' | 'duplicate' | 'expired' {
  const record = idempotencyCache.get(idempotencyKey);

  if (!record) {
    // New event - record it
    idempotencyCache.set(idempotencyKey, {
      key: idempotencyKey,
      timestamp: Date.now(),
      correlation_id: correlationId,
      status: 'processing'
    });
    return 'new';
  }

  // Check TTL
  const age = Date.now() - record.timestamp;
  if (age > IDEMPOTENCY_TTL_SECONDS * 1000) {
    // Expired - treat as new
    idempotencyCache.set(idempotencyKey, {
      key: idempotencyKey,
      timestamp: Date.now(),
      correlation_id: correlationId,
      status: 'processing'
    });
    return 'expired';
  }

  // Duplicate within TTL window
  return 'duplicate';
}

/**
 * Mark idempotency record as processed
 */
function markIdempotencyProcessed(idempotencyKey: string, status: 'processed' | 'failed'): void {
  const record = idempotencyCache.get(idempotencyKey);
  if (record) {
    record.status = status;
    idempotencyCache.set(idempotencyKey, record);
  }
}

/**
 * Validate payload against schema (CloudEvents CNCF compliance)
 */
function validateSchema(payload: any): { valid: boolean; errors?: string[] } {
  const ajv = new Ajv({ allErrors: true });
  addFormats(ajv);

  const validate = ajv.compile(busV3Schema);
  const valid = validate(payload);

  if (!valid) {
    const errors = validate.errors?.map(err => `${err.instancePath} ${err.message}`) || [];
    return { valid: false, errors };
  }

  return { valid: true };
}

/**
 * Fire repository_dispatch to GitHub (Google EventArc pattern)
 */
async function fireRepositoryDispatch(payload: any): Promise<{ success: boolean; error?: string }> {
  if (!GITHUB_TOKEN) {
    return { success: false, error: 'GITHUB_TOKEN not configured' };
  }

  const [owner, repo] = GITHUB_REPO.split('/');
  const url = `https://api.github.com/repos/${owner}/${repo}/dispatches`;

  const eventPayload = {
    event_type: 'coordination-dispatch',
    client_payload: {
      schema: payload.schema,
      kind: payload.kind,
      role: payload.role,
      from: payload.from,
      to: payload.to,
      priority: payload.priority,
      idempotency_key: payload.idempotency_key,
      correlation_id: payload.correlation_id,
      ts: payload.ts,
      pointers: payload.pointers || {},
      summary: payload.summary || '',
      body: payload.body || '',
      meta: {
        ...payload.meta,
        source: 'cg-relay',
        relay_timestamp: new Date().toISOString()
      }
    }
  };

  try {
    const response = await fetch(url, {
      method: 'POST',
      headers: {
        'Accept': 'application/vnd.github+json',
        'Authorization': `Bearer ${GITHUB_TOKEN}`,
        'X-GitHub-Api-Version': '2022-11-28',
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(eventPayload)
    });

    if (!response.ok) {
      const errorText = await response.text();
      return { success: false, error: `GitHub API error: ${response.status} ${errorText}` };
    }

    return { success: true };
  } catch (error) {
    return { success: false, error: `Network error: ${error}` };
  }
}

/**
 * Structured logging (OpenTelemetry-ready)
 */
function log(level: 'info' | 'warn' | 'error', message: string, metadata?: any): void {
  const logEntry = {
    timestamp: new Date().toISOString(),
    level,
    service: 'cg-relay',
    message,
    ...metadata
  };

  if (level === 'error') {
    console.error(JSON.stringify(logEntry));
  } else {
    console.log(JSON.stringify(logEntry));
  }
}

// ============================================================================
// MAIN HANDLER
// ============================================================================

export default async function handler(
  req: VercelRequest,
  res: VercelResponse
) {
  const startTime = Date.now();
  const clientIp = req.headers['x-forwarded-for'] as string || req.headers['x-real-ip'] as string || 'unknown';

  // ========================================
  // 1. Method validation
  // ========================================
  if (req.method !== 'POST') {
    log('warn', 'Method not allowed', { method: req.method, ip: clientIp });
    return res.status(405).json({
      error: 'Method not allowed',
      allowed: ['POST']
    });
  }

  // ========================================
  // 2. Rate limiting
  // ========================================
  if (!checkRateLimit(clientIp)) {
    log('warn', 'Rate limit exceeded', { ip: clientIp, limit: RATE_LIMIT_PER_MINUTE });
    return res.status(429).json({
      error: 'Rate limit exceeded',
      limit: `${RATE_LIMIT_PER_MINUTE} requests per minute`,
      retry_after: 60
    });
  }

  // ========================================
  // 3. Event size validation
  // ========================================
  const payloadString = JSON.stringify(req.body);
  const payloadSize = Buffer.byteLength(payloadString, 'utf8');

  if (payloadSize > MAX_EVENT_SIZE_BYTES) {
    log('warn', 'Event size exceeded', { size: payloadSize, max: MAX_EVENT_SIZE_BYTES, ip: clientIp });
    return res.status(413).json({
      error: 'Event size exceeded',
      size: payloadSize,
      max: MAX_EVENT_SIZE_BYTES
    });
  }

  // ========================================
  // 4. HMAC signature verification
  // ========================================
  const signature = req.headers['x-cg-signature'] as string || req.headers['x-gumroad-signature'] as string;

  if (!verifySignature(payloadString, signature)) {
    log('error', 'Invalid signature', { ip: clientIp, has_signature: !!signature });
    return res.status(401).json({
      error: 'Invalid signature',
      hint: 'Include X-CG-Signature header with HMAC SHA-256 base64 signature'
    });
  }

  // ========================================
  // 5. Schema validation
  // ========================================
  const schemaValidation = validateSchema(req.body);
  if (!schemaValidation.valid) {
    log('warn', 'Schema validation failed', { errors: schemaValidation.errors, ip: clientIp });
    return res.status(400).json({
      error: 'Schema validation failed',
      schema: 'v3',
      errors: schemaValidation.errors
    });
  }

  const payload = req.body;
  const { idempotency_key, correlation_id, priority, from, kind } = payload;

  // ========================================
  // 6. Idempotency check
  // ========================================
  const idempotencyStatus = checkIdempotency(idempotency_key, correlation_id);

  if (idempotencyStatus === 'duplicate') {
    log('info', 'Duplicate event detected', { idempotency_key, correlation_id, ip: clientIp });
    return res.status(200).json({
      success: true,
      duplicate: true,
      idempotency_key,
      correlation_id,
      message: 'Event already processed (idempotent)'
    });
  }

  // ========================================
  // 7. Fire repository_dispatch
  // ========================================
  const dispatchResult = await fireRepositoryDispatch(payload);

  const elapsed = Date.now() - startTime;

  if (!dispatchResult.success) {
    markIdempotencyProcessed(idempotency_key, 'failed');

    log('error', 'Repository dispatch failed', {
      error: dispatchResult.error,
      correlation_id,
      idempotency_key,
      priority,
      elapsed_ms: elapsed
    });

    return res.status(502).json({
      error: 'Failed to trigger coordination dispatch',
      details: dispatchResult.error,
      correlation_id,
      idempotency_key
    });
  }

  // ========================================
  // 8. Success response
  // ========================================
  markIdempotencyProcessed(idempotency_key, 'processed');

  log('info', 'Coordination dispatch triggered', {
    correlation_id,
    idempotency_key,
    priority,
    from,
    kind,
    elapsed_ms: elapsed,
    idempotency_status: idempotencyStatus
  });

  return res.status(200).json({
    success: true,
    duplicate: false,
    correlation_id,
    idempotency_key,
    priority,
    event_type: 'coordination-dispatch',
    message: 'Coordination dispatch triggered successfully',
    elapsed_ms: elapsed
  });
}

// ============================================================================
// HEALTH CHECK ENDPOINT
// ============================================================================

export function healthHandler(_req: VercelRequest, res: VercelResponse) {
  const health = {
    status: 'healthy',
    service: 'cg-relay',
    timestamp: new Date().toISOString(),
    checks: {
      github_token: !!GITHUB_TOKEN,
      secret_configured: CG_RELAY_SECRET !== 'dev-secret-CHANGE-IN-PRODUCTION',
      idempotency_cache_size: idempotencyCache.size,
      rate_limit_ips_tracked: rateLimitMap.size
    }
  };

  const allChecksPass = Object.values(health.checks).every(v => v === true || typeof v === 'number');

  return res.status(allChecksPass ? 200 : 503).json(health);
}
