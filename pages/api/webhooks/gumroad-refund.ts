// api/webhooks/gumroad-refund.ts
// Refund event handler - processes license revocation and revenue updates
// Listens for Gumroad refund webhook events

import { NextApiRequest, NextApiResponse } from 'next';
import crypto from 'crypto';
import { Pool } from 'pg';

const pool = new Pool({
  connectionString: process.env.DATABASE_URL,
  max: 20,
});

// Verify Gumroad webhook signature (HMAC-SHA256)
function verifyGumroadSignature(
  payload: string,
  signature: string,
  secret: string
): boolean {
  const hash = crypto
    .createHmac('sha256', secret)
    .update(payload)
    .digest('hex');

  return hash === signature;
}

interface GumroadRefundEvent {
  id: string;
  type: 'refund';
  data: {
    sale_id: string;
    email: string;
    refund_reason?: string;
    timestamp: number;
  };
}

interface RevocationResult {
  success: boolean;
  license_id?: number;
  license_key?: string;
  message: string;
  timestamp: string;
}

// Main handler
export default async function handler(
  req: NextApiRequest,
  res: NextApiResponse<RevocationResult | { error: string }>
) {
  if (req.method !== 'POST') {
    return res.status(405).json({ error: 'Method not allowed' });
  }

  const client = await pool.connect();

  try {
    // Verify webhook signature
    const signature = req.headers['x-gumroad-signature'] as string;
    const payload = JSON.stringify(req.body);
    const secret = process.env.GUMROAD_WEBHOOK_SECRET || '';

    if (!verifyGumroadSignature(payload, signature, secret)) {
      console.warn('Invalid Gumroad webhook signature');
      return res.status(401).json({ error: 'Invalid signature' });
    }

    const event: GumroadRefundEvent = req.body;

    // Verify this is a refund event
    if (event.type !== 'refund') {
      return res.status(200).json({
        success: false,
        message: `Event type '${event.type}' is not a refund event`,
        timestamp: new Date().toISOString(),
      });
    }

    const { sale_id, refund_reason } = event.data;

    // Start transaction
    await client.query('BEGIN');

    try {
      // Step 1: Find the sale and get license information
      const saleQuery = `
        SELECT id, sale_id, license_key, amount
        FROM sales
        WHERE sale_id = $1
        LIMIT 1;
      `;
      const saleResult = await client.query(saleQuery, [sale_id]);

      if (saleResult.rows.length === 0) {
        await client.query('ROLLBACK');
        console.warn(`Sale not found for refund: ${sale_id}`);
        return res.status(404).json({
          success: false,
          message: `Sale ${sale_id} not found`,
          timestamp: new Date().toISOString(),
        });
      }

      const { id: saleId, license_key, amount } = saleResult.rows[0];

      // Step 2: Update sales table - mark as refunded
      const updateSalesQuery = `
        UPDATE sales
        SET
          status = 'refunded',
          refunded_at = NOW(),
          refund_note = $1,
          updated_at = NOW()
        WHERE id = $2
        RETURNING id;
      `;
      await client.query(updateSalesQuery, [refund_reason || 'Refund processed', saleId]);

      // Step 3: Update licenses table - revoke license
      const updateLicenseQuery = `
        UPDATE licenses
        SET
          status = 'revoked',
          revoked_at = NOW(),
          revoke_reason = 'Refund processed',
          updated_at = NOW()
        WHERE license_key = $1
        RETURNING id, license_key;
      `;
      const licenseResult = await client.query(updateLicenseQuery, [license_key]);

      // Step 4: Update revenue tracking - remove refunded amount
      const updateRevenueQuery = `
        INSERT INTO revenue_log (
          event_type,
          sale_id,
          license_key,
          amount,
          reason
        ) VALUES (
          'refund',
          $1,
          $2,
          $3,
          'Refund: ' || $4
        );
      `;
      await client.query(updateRevenueQuery, [sale_id, license_key, -amount, refund_reason]);

      // Commit transaction
      await client.query('COMMIT');

      // Log successful revocation
      console.log(`✅ License revoked for refund ${sale_id}:`, {
        license_key,
        amount,
        refund_reason,
      });

      const licenseRow = licenseResult.rows[0];
      return res.status(200).json({
        success: true,
        license_id: licenseRow?.id,
        license_key: licenseRow?.license_key,
        message: `License ${license_key} revoked due to refund`,
        timestamp: new Date().toISOString(),
      });

    } catch (transactionError) {
      await client.query('ROLLBACK');
      throw transactionError;
    }

  } catch (error) {
    console.error('Refund webhook error:', error);
    return res.status(500).json({
      error: 'Failed to process refund',
    });
  } finally {
    client.release();
  }
}
