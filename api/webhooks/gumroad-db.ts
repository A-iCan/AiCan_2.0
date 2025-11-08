import { createHmac } from 'crypto';
import type { VercelRequest, VercelResponse } from '@vercel/node';
import { query } from '@/lib/db/client';

const GUMROAD_SECRET = process.env.GUMROAD_SECRET || 'dev-secret';

function verifySignature(payload: string, signature: string): boolean {
  const computed = createHmac('sha256', GUMROAD_SECRET)
    .update(payload)
    .digest('base64');
  return computed === signature;
}

export default async function handler(
  req: VercelRequest,
  res: VercelResponse
) {
  if (req.method !== 'POST') {
    return res.status(405).json({ error: 'Method not allowed' });
  }

  const signature = req.headers['x-gumroad-signature'] as string;
  const payload = JSON.stringify(req.body);

  if (!verifySignature(payload, signature)) {
    console.error('❌ WEBHOOK: Invalid signature');
    return res.status(401).json({ error: 'Invalid signature' });
  }

  try {
    // Insert into database
    const result = await query(
      `INSERT INTO gumroad_events
       (sale_id, event_type, price, currency, email, product_id, raw_payload)
       VALUES ($1, $2, $3, $4, $5, $6, $7)
       ON CONFLICT (sale_id) DO NOTHING
       RETURNING id, timestamp, price`,
      [
        req.body.id,
        req.body.type || 'sale',
        req.body.price,
        req.body.currency,
        req.body.email,
        req.body.product_id,
        req.body,
      ]
    );

    console.log(`✅ WEBHOOK: Sale recorded - ${req.body.price} ${req.body.currency}`);

    return res.status(200).json({
      success: true,
      signature_verified: true,
      event_id: result.rows[0]?.id,
      revenue: req.body.price,
    });
  } catch (error) {
    console.error('❌ DATABASE ERROR:', error);
    return res.status(500).json({ error: 'Database error' });
  }
}
