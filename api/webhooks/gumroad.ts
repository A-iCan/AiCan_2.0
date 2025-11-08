import { createHmac } from 'crypto';
import type { VercelRequest, VercelResponse } from '@vercel/node';

const GUMROAD_SECRET = process.env.GUMROAD_SECRET || 'dev-secret';
const eventLog: any[] = [];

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

  // Log the event
  const event = {
    timestamp: new Date().toISOString(),
    type: req.body.type || 'sale',
    sale_id: req.body.id,
    price: req.body.price,
    currency: req.body.currency,
    email: req.body.email,
    product_id: req.body.product_id,
  };

  eventLog.push(event);
  
  console.log(`✅ WEBHOOK: ${event.type} - ${event.price} ${event.currency}`);

  return res.status(200).json({
    success: true,
    signature_verified: true,
    event_type: event.type,
    revenue: event.price,
  });
}

// Debug endpoint (for development only)
export function debugHandler(req: VercelRequest, res: VercelResponse) {
  if (req.method !== 'GET') {
    return res.status(405).json({ error: 'Method not allowed' });
  }
  return res.status(200).json({
    total_events: eventLog.length,
    events: eventLog.slice(-10),
  });
}
