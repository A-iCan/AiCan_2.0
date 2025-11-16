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

  // Forward to N8n workflow if configured
  const n8nWebhookUrl = process.env.N8N_WEBHOOK_URL;
  if (n8nWebhookUrl) {
    try {
      const n8nResponse = await fetch(n8nWebhookUrl, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Gumroad-Event': event.type
        },
        body: JSON.stringify(req.body)
      });

      if (n8nResponse.ok) {
        console.log(`✅ Forwarded to N8n: ${n8nWebhookUrl}`);
      } else {
        console.error(`❌ N8n forward failed: ${n8nResponse.status}`);
      }
    } catch (error) {
      console.error(`❌ N8n forward error:`, error);
      // Don't fail the webhook if N8n is down - just log it
    }
  }

  return res.status(200).json({
    success: true,
    signature_verified: true,
    event_type: event.type,
    revenue: event.price,
    n8n_forwarded: !!n8nWebhookUrl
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
