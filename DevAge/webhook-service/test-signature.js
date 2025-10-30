const crypto = require('crypto');
const SECRET = process.env.GUMROAD_SECRET || 'test-secret';

const payload = JSON.stringify({
  id: 'test-123',
  type: 'sale',
  product_id: 'abc',
  price: '29.99',
  currency: 'USD'
});

const sig = crypto.createHmac('sha256', SECRET).update(payload).digest('base64');

console.log('Test Payload:', payload);
console.log('Signature:', sig);
console.log('');
console.log('curl -X POST http://localhost:3001/webhooks/gumroad -H "X-Gumroad-Signature: ' + sig + '" -H "Content-Type: application/json" -d \'' + payload + '\'');
