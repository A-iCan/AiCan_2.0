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

const crypto = require('crypto');
const fs = require('fs').promises;
const path = require('path');

// Performance monitoring constant (Golden Signals: Latency)
const PERFORMANCE_MARKER = 'gumroad_webhook_latency_ms';

// Configuration (use /tmp for serverless environment)
const IDEMPOTENCY_STORE = path.join('/tmp', 'idempotency_keys.json');
const LICENSE_STORE = path.join('/tmp', 'licenses.json');

const TELEMETRY_BUS = path.join('/tmp', 'telemetry_bus.jsonl');

// --- Public Privacy Policy HTML (served at /privacy and /api/privacy) ---
const PRIVACY_POLICY_HTML = `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Privacy Policy — AiCan Storybook Recorder (Chrome Extension)</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
  body { font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; line-height: 1.6; padding: 24px; max-width: 900px; margin: auto; }
  h1, h2, h3 { line-height: 1.25; }
  code, pre { background: #f6f8fa; padding: 2px 6px; border-radius: 4px; }
  .meta { color: #555; font-size: 0.95em; }
  ul { margin-left: 1.2em; }
</style>
</head>
<body>
  <h1>Privacy Policy</h1>
  <p class="meta"><strong>Product:</strong> AiCan Storybook Recorder (Chrome Extension)<br>
  <strong>Last updated:</strong> 2025-10-24<br>
  <strong>Contact:</strong> <a href="mailto:theanhbach@gmail.com">theanhbach@gmail.com</a></p>

  <p>This Policy describes how the extension collects, uses, and shares information. It is posted to comply with the Chrome Web Store <em>Privacy</em> and <em>User Data</em> policies.</p>

  <h2>What the extension does</h2>
  <p>It allows you to capture a browser tab (screen recording) and save it locally. Optionally, you can send capture metadata to our service to integrate with AiCan Read.</p>

  <h2>Data we collect</h2>
  <ul>
    <li><strong>Locally on your device:</strong> a license key and minimal telemetry (e.g., recent capture events) stored via <code>chrome.storage</code>. You can clear this at any time.</li>
    <li><strong>When you use licensing:</strong> the extension sends your license key (and product id) to <code>https://devage-api.vercel.app/api/verify-license</code> to validate your purchase.</li>
    <li><strong>Optional integration:</strong> if you choose to use AiCan Read, we send capture metadata (e.g., a generated capture id, duration, size, and the page URL) to <code>https://ai-can-read.vercel.app/api/capture</code>.</li>
    <li><strong>Telemetry:</strong> non-personal operational metrics (e.g., event type, timestamps) to monitor reliability. We do <em>not</em> collect your passwords, forms, or page contents unless you explicitly capture them in your recording.</li>
  </ul>

  <h2>Permissions usage</h2>
  <ul>
    <li><code>tabCapture</code>/<code>getDisplayMedia</code>: capture the active tab when you request it.</li>
    <li><code>activeTab</code>, <code>tabs</code>, <code>scripting</code>, <code>offscreen</code>, <code>downloads</code>, <code>storage</code>: enable recording controls, inject the content script when you ask, save to disk, and store settings.</li>
  </ul>

  <h2>How we use data</h2>
  <ul>
    <li>To validate licenses and prevent abuse.</li>
    <li>To operate and improve core functionality and reliability (Golden Signals).</li>
    <li>To provide optional AiCan Read processing when you choose to enable it.</li>
  </ul>

  <h2>Sharing</h2>
  <ul>
    <li><strong>Gumroad</strong> (payments &amp; licenses) — if you purchase via Gumroad, they process your payment and issue a license.</li>
    <li><strong>Vercel</strong> (hosting) — our API and this policy page are hosted on Vercel.</li>
    <li>We do not sell personal information.</li>
  </ul>

  <h2>Retention</h2>
  <ul>
    <li>Screen recordings are saved locally unless you choose to upload or share them. We do not automatically upload your recordings.</li>
    <li>License records and minimal telemetry are retained as needed to operate the service and comply with law.</li>
  </ul>

  <h2>Security</h2>
  <p>Data in transit is protected with HTTPS. We apply standard safeguards, but no method is 100% secure.</p>

  <h2>Your controls</h2>
  <ul>
    <li>You can uninstall the extension at any time.</li>
    <li>You can delete local extension data via Chrome (“Clear browsing data” → hosted app data) or by removing and reinstalling the extension.</li>
    <li>For license or data requests, contact us at <a href="mailto:theanhbach@gmail.com">theanhbach@gmail.com</a>.</li>
  </ul>

  <h2>Children</h2>
  <p>Not intended for children under 13. We do not knowingly collect information from children.</p>

  <h2>Changes</h2>
  <p>We may update this Policy. Material changes will be reflected by updating the date above.</p>

  <p class="meta">© 2025 DevAge</p>
</body>
</html>`;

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
    
    // Guard: reject events for unexpected product_id
    if (event.product_id && event.product_id !== EXPECTED_PRODUCT_ID) {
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
 * Serve Privacy Policy as HTML
 */
async function servePrivacy(req, res) {
  try {
    res.setHeader('Content-Type', 'text/html; charset=utf-8');
    res.status(200).send(PRIVACY_POLICY_HTML);
  } catch (e) {
    console.error('[Privacy] Serve error:', e);
    res.status(500).send('<h1>Privacy Policy</h1><p>Temporary error. Please try again.</p>');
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

// Route handler for Vercel (handles /api/webhook, /api/verify-license, and /privacy)
async function routeHandler(req, res) {
  const url = req.url || '';

  if (url.includes('/privacy')) {
    return await servePrivacy(req, res);
  } else if (url.includes('/verify-license')) {
    return await verifyLicense(req, res);
  } else {
    return await handler(req, res);
  }
}

// For serverless platforms (Vercel, Netlify, etc.) - Default export required
module.exports = routeHandler;

// Also export named handlers for testing
module.exports.webhookHandler = handler;
module.exports.verifyLicense = verifyLicense;

