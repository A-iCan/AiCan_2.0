export default function handler(req, res) {
  if (req.method && req.method !== 'GET') {
    res.status(405).json({ error: 'Method not allowed' });
    return;
  }

  res.status(200).json({
    status: 'healthy',
    service: 'bsx-api',
    version: '1.0.0',
    timestamp: new Date().toISOString()
  });
}

