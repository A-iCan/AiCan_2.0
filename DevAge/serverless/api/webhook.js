/**
 * Gumroad Webhook Handler with Idempotency
 * Implements CG monetization plan: Track B revenue validation
 * 
 * SOP: v11.1
 * Correlation ID: monetize-exp-b-001
 * Agent: CU
 * Date: 2025-10-22
 * 
 * Citations:
 * - Gumroad Webhooks: https://help.gumroad.com/article/156-what-is-a-ping
 * - Stripe Idempotency: https://docs.stripe.com/idempotency
 * - Golden Signals: https://sre.google/sre-book/monitoring-distributed-systems/
 */

import crypto from 'crypto';
import fs from 'fs/promises';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
const path = { join };

// Performance monitoring constant (Golden Signals: Latency)
const PERFORMANCE_MARKER = 'gumroad_webhook_latency_ms';

// Configuration (use /tmp for serverless environment)
const IDEMPOTENCY_STORE = path.join('/tmp', 'idempotency_keys.json');
const LICENSE_STORE = path.join('/tmp', 'licenses.json');
const TELEMETRY_BUS = path.join('/tmp', 'telemetry_bus.jsonl');

// Product guard: only accept events for this specific product (per Gumroad license docs)
// Gumroad requires product_id for license verification on products created on/after 2023-01-09.
const EXPECTED_PRODUCT_ID = process.env.GUMROAD_PRODUCT_ID || '5cOaR7OpL8uFMBppKCW-YA==';

// In-memory cache for performance (TTL: 24 hours)
const idempotencyCache = new Map();
const CACHE_TTL_MS = 24 * 60 * 60 * 1000;

/**
 * Main webhook handler
 * Handles Gumroad "ping" webhook events with idempotency
 * 
 * Expected payload from Gumroad:
 * {
 *   "seller_id": "...",
 *   "product_id": "...",
 *   "product_name": "...",
 *   "permalink": "...",
 *   "product_permalink": "...",
 *   "email": "customer@example.com",
 *   "price": 2900,
 *   "gumroad_fee": 290,
 *   "currency": "usd",
 *   "quantity": 1,
 *   "discover_fee_charged": false,
 *   "can_contact": true,
 *   "referrer": "...",
 *   "card": { ... },
 *   "order_number": 12345,
 *   "sale_id": "abc123xyz",
 *   "sale_timestamp": "2025-10-22T12:00:00Z",
 *   "license_key": "ABC123-DEF456-GHI789-JKL012",
 *   "ip_country": "US",
 *   "recurrence": "monthly",
 *   "is_gift_receiver_purchase": false,
 *   "refunded": false,
 *   "disputed": false,
 *   "dispute_won": false,
 *   "chargebacked": false
 * }
 */
async function handler(req, res) {
  const startTime = Date.now();
  
  try {
    // Extract idempotency key from headers
    const idempotencyKey = req.headers['idempotency-key'] || 
                          req.headers['x-idempotency-key'] ||
                          req.body?.sale_id || // Fallback to sale_id
                          null;
    
    if (!idempotencyKey) {
      return res.status(400).json({
        error: 'Missing idempotency key',
        received: false,
        timestamp: new Date().toISOString()
      });
    }
    
    // Check idempotency (prevent duplicate processing)
    const isDuplicate = await checkIdempotency(idempotencyKey);
    if (isDuplicate) {
      console.log(`[Webhook] Duplicate request detected: ${idempotencyKey}`);
      return res.status(200).json({
        received: true,
        duplicate: true,
        idempotency_key: idempotencyKey,
        timestamp: new Date().toISOString()
      });
    }
    
    // Parse webhook payload
    const event = req.body || {};
    
    // DEBUG: Log product ID comparison for Red Team audit
    console.log('[RED_TEAM_DEBUG] Product ID Comparison:', {
      expected: EXPECTED_PRODUCT_ID,
      received: event.product_id,
      match: event.product_id === EXPECTED_PRODUCT_ID,
      expected_length: EXPECTED_PRODUCT_ID?.length,
      received_length: event.product_id?.length
    });
    
    // Guard: reject events for unexpected product_id
    if (event.product_id && event.product_id !== EXPECTED_PRODUCT_ID) {
      console.error('[RED_TEAM_DEBUG] Product ID mismatch - returning 403');
      return res.status(403).json({
        error: 'Product ID mismatch',
        received: false,
        expected_product_id: EXPECTED_PRODUCT_ID,
        received_product_id: event.product_id
      });
    }
    
    // Validate required fields
    if (!event.sale_id || !event.email) {
      return res.status(400).json({
        error: 'Invalid webhook payload - missing sale_id or email',
        received: false
      });
    }
    
    // Process sale event
    const saleData = {
      sale_id: event.sale_id,
      email: event.email,
      license_key: event.license_key,
      product_id: event.product_id,
      product_name: event.product_name,
      price: event.price,
      currency: event.currency,
      timestamp: event.sale_timestamp || new Date().toISOString(),
      refunded: event.refunded || false,
      disputed: event.disputed || false,
      order_number: event.order_number
    };
    
    // Store license key activation
    await activateLicense(saleData);
    
    // Store idempotency key
    await storeIdempotency(idempotencyKey, saleData);
    
    // Emit telemetry to bus (Golden Signals)
    const processingTime = Date.now() - startTime;
    await emitTelemetry({
      event: 'GUMROAD_SALE',
      sale_id: event.sale_id,
      revenue: event.price / 100, // Convert cents to dollars
      processing_time_ms: processingTime,
      license_activated: !!event.license_key
    });
    
    // Success response
    console.log(`[Webhook] Processed sale: ${event.sale_id} - $${event.price/100}`);
    
    return res.status(200).json({
      received: true,
      sale_id: event.sale_id,
      license_activated: !!event.license_key,
      processing_time_ms: processingTime,
      timestamp: new Date().toISOString()
    });
    
  } catch (error) {
    console.error('[Webhook] Processing error:', error);
    
    // Emit error telemetry
    await emitTelemetry({
      event: 'WEBHOOK_ERROR',
      error: error.message,
      processing_time_ms: Date.now() - startTime
    });
    
    return res.status(500).json({
      error: 'Internal processing error',
      received: false,
      timestamp: new Date().toISOString()
    });
  }
}

/**
 * Check if idempotency key has been seen before
 */
async function checkIdempotency(key) {
  // Check in-memory cache first
  if (idempotencyCache.has(key)) {
    const cached = idempotencyCache.get(key);
    if (Date.now() - cached.timestamp < CACHE_TTL_MS) {
      return true; // Duplicate
    }
    // Expired, remove from cache
    idempotencyCache.delete(key);
  }
  
  // Check persistent store
  try {
    const data = await fs.readFile(IDEMPOTENCY_STORE, 'utf-8');
    const store = JSON.parse(data);
    
    if (store[key]) {
      const timestamp = new Date(store[key].timestamp).getTime();
      if (Date.now() - timestamp < CACHE_TTL_MS) {
        // Update cache
        idempotencyCache.set(key, store[key]);
        return true; // Duplicate
      }
    }
  } catch (error) {
    if (error.code !== 'ENOENT') {
      console.error('[Idempotency] Read error:', error);
    }
  }
  
  return false; // Not seen before
}

/**
 * Store idempotency key (atomic write with POSIX rename)
 */
async function storeIdempotency(key, data) {
  const record = {
    timestamp: new Date().toISOString(),
    data: data
  };
  
  // Update in-memory cache
  idempotencyCache.set(key, record);
  
  // Persist to disk (atomic write)
  try {
    let store = {};
    try {
      const existing = await fs.readFile(IDEMPOTENCY_STORE, 'utf-8');
      store = JSON.parse(existing);
    } catch (error) {
      // File doesn't exist yet, start fresh
    }
    
    store[key] = record;
    
    // Atomic write: temp file → rename
    const tempFile = `${IDEMPOTENCY_STORE}.tmp.${Date.now()}`;
    await fs.writeFile(tempFile, JSON.stringify(store, null, 2));
    await fs.rename(tempFile, IDEMPOTENCY_STORE);
    
  } catch (error) {
    console.error('[Idempotency] Store error:', error);
  }
}

/**
 * Activate license key for customer
 */
async function activateLicense(saleData) {
  if (!saleData.license_key) {
    return; // No license key in sale
  }
  
  try {
    let licenses = {};
    try {
      const existing = await fs.readFile(LICENSE_STORE, 'utf-8');
      licenses = JSON.parse(existing);
    } catch (error) {
      // Start fresh
    }
    
    licenses[saleData.license_key] = {
      email: saleData.email,
      product_id: saleData.product_id,
      activated_at: new Date().toISOString(),
      status: 'active',
      uses: 0,
      max_uses: 1, // Single-device license
      sale_id: saleData.sale_id,
      refunded: false
    };
    
    // Atomic write
    const tempFile = `${LICENSE_STORE}.tmp.${Date.now()}`;
    await fs.writeFile(tempFile, JSON.stringify(licenses, null, 2));
    await fs.rename(tempFile, LICENSE_STORE);
    
    console.log(`[License] Activated: ${saleData.license_key} for ${saleData.email}`);
    
  } catch (error) {
    console.error('[License] Activation error:', error);
    throw error;
  }
}

/**
 * Emit telemetry to bus (Golden Signals)
 * Append JSONL format (one object per line)
 */
async function emitTelemetry(metrics) {
  try {
    const message = {
      from: "GUMROAD_WEBHOOK",
      to: "ALL",
      priority: "P2",
      sop: "v11.1",
      type: "TELEMETRY",
      ts: new Date().toISOString(),
      correlation_id: "monetize-exp-b-001",
      stream: "revenue",
      payload: {
        ...metrics,
        golden_signals: {
          latency_ms: metrics.processing_time_ms,
          error: metrics.event === 'WEBHOOK_ERROR',
          timestamp: new Date().toISOString()
        }
      }
    };
    
    // Append to bus (JSONL format - one object per line)
    const jsonLine = JSON.stringify(message) + '\n';
    await fs.appendFile(TELEMETRY_BUS, jsonLine);
    
  } catch (error) {
    console.error('[Telemetry] Emit error:', error);
    // Don't throw - telemetry failure shouldn't block webhook
  }
}

/**
 * Verify license key (for extension to call)
 * POST /api/verify-license
 * Body: { license_key: string }
 */
async function verifyLicense(req, res) {
  const startTime = Date.now();
  
  try {
    const { license_key, product_id, increment_uses_count } = (req.body || {});
    
    // Guard: product_id is mandatory and must match EXPECTED_PRODUCT_ID
    if (!product_id || product_id !== EXPECTED_PRODUCT_ID) {
      return res.status(400).json({
        valid: false,
        error: 'Missing or invalid product_id',
        expected: EXPECTED_PRODUCT_ID,
        received: product_id || null
      });
    }
    
    if (!license_key) {
      return res.status(400).json({
        valid: false,
        error: 'Missing license_key'
      });
    }
    
    // Load licenses
    const data = await fs.readFile(LICENSE_STORE, 'utf-8');
    const licenses = JSON.parse(data);
    
    const license = licenses[license_key];
    
    if (!license) {
      return res.status(404).json({
        valid: false,
        error: 'License key not found'
      });
    }
    
    // Check status
    if (license.refunded) {
      return res.status(403).json({
        valid: false,
        error: 'License refunded'
      });
    }
    
    // Check usage limit
    if (license.uses >= license.max_uses) {
      return res.status(403).json({
        valid: false,
        error: 'License usage limit exceeded'
      });
    }
    
    // Increment usage count (optional - set increment_uses_count param)
    if (increment_uses_count) {
      license.uses++;
      license.last_used = new Date().toISOString();
      
      // Atomic update
      const tempFile = `${LICENSE_STORE}.tmp.${Date.now()}`;
      await fs.writeFile(tempFile, JSON.stringify(licenses, null, 2));
      await fs.rename(tempFile, LICENSE_STORE);
    }
    
    // Emit telemetry
    await emitTelemetry({
      event: 'LICENSE_VERIFIED',
      license_key: license_key.substring(0, 8) + '...', // Partial for privacy
      processing_time_ms: Date.now() - startTime
    });
    
    return res.status(200).json({
      valid: true,
      email: license.email,
      product_id: license.product_id,
      status: license.status,
      uses: license.uses,
      max_uses: license.max_uses
    });
    
  } catch (error) {
    console.error('[License Verify] Error:', error);
    
    await emitTelemetry({
      event: 'LICENSE_VERIFY_ERROR',
      error: error.message,
      processing_time_ms: Date.now() - startTime
    });
    
    return res.status(500).json({
      valid: false,
      error: 'Internal server error'
    });
  }
}

// Route handler for Vercel (handles both /api/webhook and /api/verify-license)
async function routeHandler(req, res) {
  const url = req.url || '';
  
  if (url.includes('/verify-license')) {
    return await verifyLicense(req, res);
  } else {
    return await handler(req, res);
  }
}

// ES module export for Vercel
export default routeHandler;

// Also export named handlers for testing
export { handler as webhookHandler, verifyLicense };

