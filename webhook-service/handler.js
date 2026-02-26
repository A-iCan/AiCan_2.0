const express = require('express');
const crypto = require('crypto');
const app = express();

const GUMROAD_SECRET = process.env.GUMROAD_SECRET || 'test-secret';
const PORT = process.env.PORT || 3001;

app.use(express.json());
const eventLog = [];

function verifySignature(payload, signature) {
  const computed = crypto.createHmac('sha256', GUMROAD_SECRET).update(payload).digest('base64');
  return computed === signature;
}

app.get('/health', (req, res) => res.json({ status: 'healthy' }));

app.post('/webhooks/gumroad', (req, res) => {
  const sig = req.headers['x-gumroad-signature'];
  const payload = JSON.stringify(req.body);
  
  if (!verifySignature(payload, sig)) {
    return res.status(401).json({ error: 'Invalid signature' });
  }
  
  const event = {
    timestamp: new Date().toISOString(),
    type: req.body.type,
    sale_id: req.body.id,
    price: req.body.price,
    currency: req.body.currency
  };
  
  eventLog.push(event);
  console.log(`✅ WEBHOOK: ${event.type} - ${event.price} ${event.currency}`);
  res.json({ success: true, signature: 'verified' });
});

app.get('/debug/events', (req, res) => res.json({ total: eventLog.length, events: eventLog }));

app.listen(PORT, () => console.log(`🚀 Webhook service on port ${PORT}`));
