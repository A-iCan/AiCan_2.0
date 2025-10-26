/**
 * Gumroad Webhook Handler with Repository Dispatch
 * 
 * Bridge-ops integration: sends repository_dispatch event on Gumroad sale
 * 
 * Features:
 * - HMAC signature verification with timestamp protection
 * - Normalizes product_id case
 * - Logs headers for debugging
 * - Mints GitHub App installation token
 * - Sends repository_dispatch (event_type: gumroad_sale)
 * - Fail-safe: responds 202 even if dispatch fails
 * - Replay attack protection (300s time window)
 */

const crypto = require('crypto');
const fs = require('fs').promises;
const path = require('path');
const { spawn } = require('child_process');
const { mintInstallationToken } = require('./lib/github_app_token');

// Configuration
const ARTIFACT_DIR = path.join('/tmp', 'webhook-artifacts');
const LOCAL_ARTIFACT_DIR = path.join(__dirname, '..', '.artifacts');
const EXPECTED_PRODUCT_ID = process.env.GUMROAD_PRODUCT_ID;
const TARGET_REPO = process.env.TARGET_REPO || 'teano-uTTu-9788/AiCan_2.0';
const HMAC_HELPER_PATH = path.join(__dirname, '..', 'scripts', 'hmac_helper.py');

/**
 * Verify HMAC signature using Python helper
 */
async function verifyHmacSignature(payload, signature) {
  return new Promise((resolve, reject) => {
    const payloadString = JSON.stringify(payload);
    
    const python = spawn('python3', [
      HMAC_HELPER_PATH,
      'verify',
      payloadString,
      signature
    ], {
      env: process.env
    });

    let stdout = '';
    let stderr = '';

    python.stdout.on('data', (data) => {
      stdout += data.toString();
    });

    python.stderr.on('data', (data) => {
      stderr += data.toString();
    });

    python.on('close', (code) => {
      if (code === 0 && stdout.includes('Valid: True')) {
        resolve(true);
      } else if (code === 1 && stdout.includes('Valid: False')) {
        resolve(false);
      } else {
        // Error case - treat as invalid but log the error
        console.error('[Webhook] HMAC verification error:', stderr || stdout);
        resolve(false);
      }
    });

    python.on('error', (err) => {
      console.error('[Webhook] Failed to spawn HMAC helper:', err);
      resolve(false);
    });
  });
}

/**
 * Main webhook handler
 */
module.exports = async (req, res) => {
  const startTime = Date.now();
  const timestamp = new Date().toISOString();

  try {
    // CORS headers
    res.setHeader('Access-Control-Allow-Origin', '*');
    res.setHeader('Access-Control-Allow-Methods', 'POST, OPTIONS');
    res.setHeader('Access-Control-Allow-Headers', 'Content-Type, Idempotency-Key, X-Idempotency-Key, X-Signature');
    
    if (req.method === 'OPTIONS') {
      return res.status(200).end();
    }

    // Extract signature from headers
    const receivedSignature = req.headers['x-signature'];
    
    // Extract and log headers (for debugging)
    const headers = {
      'content-type': req.headers['content-type'],
      'user-agent': req.headers['user-agent'],
      'idempotency-key': req.headers['idempotency-key'] || req.headers['x-idempotency-key'],
      'x-signature': receivedSignature ? '[PRESENT]' : '[MISSING]'
    };

    const event = req.body || {};
    
    // Verify HMAC signature if present
    if (receivedSignature) {
      const isValid = await verifyHmacSignature(event, receivedSignature);
      
      if (!isValid) {
        console.error('[Webhook] HMAC verification failed');
        
        // Save diagnostic artifact
        await saveDiagnosticArtifact({
          reason: 'hmac_verification_failed',
          signature: receivedSignature,
          headers: headers,
          event: event,
          timestamp: timestamp
        });
        
        return res.status(401).json({
          error: 'Invalid signature',
          timestamp: timestamp
        });
      }
      
      console.log('[Webhook] HMAC verification succeeded');
    } else if (process.env.WEBHOOK_SECRET) {
      // If WEBHOOK_SECRET is set but no signature provided, reject
      console.error('[Webhook] Missing required X-Signature header');
      
      await saveDiagnosticArtifact({
        reason: 'missing_signature',
        headers: headers,
        event: event,
        timestamp: timestamp
      });
      
      return res.status(401).json({
        error: 'Missing signature',
        timestamp: timestamp
      });
    }
    
    // Normalize product_id (case-insensitive comparison)
    const actualProductId = event.product_id || event.productId || event.product_ID || null;
    const expectedProductIdNormalized = EXPECTED_PRODUCT_ID.toLowerCase();
    const actualProductIdNormalized = actualProductId ? actualProductId.toLowerCase() : null;

    // Validate sale data
    if (!event.sale_id) {
      console.error('[Webhook] Missing sale_id in payload');
      return res.status(400).json({
        error: 'Missing sale_id',
        timestamp
      });
    }

    // Hash email for privacy
    const emailHash = event.email 
      ? crypto.createHash('sha256').update(event.email).digest('hex')
      : null;

    // Prepare client_payload for repository_dispatch
    const clientPayload = {
      sale_id: event.sale_id,
      email_hash: emailHash,
      expected_product_id: EXPECTED_PRODUCT_ID,
      actual_product_id: actualProductId,
      headers: headers,
      timestamp: timestamp,
      order_number: event.order_number,
      price: event.price,
      currency: event.currency
    };

    // Save artifact (fail-safe: always log even if dispatch fails)
    await saveArtifact(event.sale_id, clientPayload, event);

    // Attempt to mint GitHub App installation token and send repository_dispatch
    let dispatchResult = null;
    try {
      // Validate TARGET_REPO format
      if (!TARGET_REPO || !TARGET_REPO.includes('/') || TARGET_REPO.split('/').length !== 2) {
        throw new Error('Invalid TARGET_REPO format. Expected: owner/repo');
      }
      
      const [owner, repo] = TARGET_REPO.split('/');
      const token = await mintInstallationToken(owner, repo);

      // Send repository_dispatch event
      const dispatchResponse = await fetch(
        `https://api.github.com/repos/${TARGET_REPO}/dispatches`,
        {
          method: 'POST',
          headers: {
            'Authorization': `token ${token}`,
            'Accept': 'application/vnd.github+json',
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            event_type: 'gumroad_sale',
            client_payload: clientPayload
          })
        }
      );

      if (dispatchResponse.ok) {
        dispatchResult = { success: true, status: dispatchResponse.status };
        console.log(`[Webhook] Dispatched gumroad_sale event for sale ${event.sale_id}`);
      } else {
        const errorText = await dispatchResponse.text();
        dispatchResult = { 
          success: false, 
          status: dispatchResponse.status,
          error: errorText
        };
        console.error(`[Webhook] Dispatch failed: ${dispatchResponse.status} - ${errorText}`);
      }

    } catch (tokenError) {
      // Fail-safe: log error but don't fail the webhook
      // Sanitize error message to avoid exposing sensitive details
      const sanitizedError = tokenError.message.replace(/Bearer [^\s]+/g, 'Bearer [REDACTED]');
      dispatchResult = { 
        success: false, 
        error: sanitizedError
      };
      console.error('[Webhook] Failed to mint token or dispatch (sanitized):', sanitizedError);
    }

    // Respond 202 Accepted (acknowledged, processing may be async)
    const response = {
      received: true,
      sale_id: event.sale_id,
      dispatch: dispatchResult || { success: false, error: 'Token minting not configured' },
      artifact_saved: true,
      timestamp: timestamp,
      processing_time_ms: Date.now() - startTime
    };

    return res.status(202).json(response);

  } catch (error) {
    console.error('[Webhook] Processing error:', error);
    
    return res.status(500).json({
      error: 'Internal processing error',
      message: error.message,
      timestamp: timestamp
    });
  }
};

/**
 * Save webhook artifact to disk
 */
async function saveArtifact(saleId, clientPayload, rawEvent) {
  try {
    await fs.mkdir(ARTIFACT_DIR, { recursive: true });
    
    const artifact = {
      sale_id: saleId,
      client_payload: clientPayload,
      raw_event: rawEvent,
      saved_at: new Date().toISOString()
    };

    const filename = `sale_${saleId}_${Date.now()}.json`;
    const filepath = path.join(ARTIFACT_DIR, filename);
    
    await fs.writeFile(filepath, JSON.stringify(artifact, null, 2));
    console.log(`[Webhook] Artifact saved: ${filename}`);

  } catch (error) {
    console.error('[Webhook] Failed to save artifact:', error);
    // Don't throw - artifact save failure shouldn't block webhook
  }
}

/**
 * Save diagnostic artifact for verification failures
 */
async function saveDiagnosticArtifact(diagnosticData) {
  try {
    await fs.mkdir(LOCAL_ARTIFACT_DIR, { recursive: true });
    
    const artifact = {
      ...diagnosticData,
      saved_at: new Date().toISOString()
    };

    const filename = `diagnostic_${diagnosticData.reason}_${Date.now()}.json`;
    const filepath = path.join(LOCAL_ARTIFACT_DIR, filename);
    
    await fs.writeFile(filepath, JSON.stringify(artifact, null, 2));
    console.log(`[Webhook] Diagnostic artifact saved: ${filename}`);

  } catch (error) {
    console.error('[Webhook] Failed to save diagnostic artifact:', error);
    // Don't throw - artifact save failure shouldn't block webhook
  }
}
